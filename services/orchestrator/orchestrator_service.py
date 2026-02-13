"""
Main Orchestrator Service
Coordinates retriever and LLM services to provide RAG pipeline
"""

from flask import Flask, request, jsonify
import requests
from typing import Dict, List

app = Flask(__name__)

# Service URLs
KUBERNETES_RETRIEVER_URL = "http://kubernetes-retriever:5001"
GITHUB_RETRIEVER_URL = "http://github-retriever:5002"
LLM_SERVICE_URL = "http://llm-service:5003"


def check_service_health(service_name: str, url: str) -> bool:
    """Check if a service is healthy."""
    try:
        response = requests.get(f"{url}/health", timeout=5)
        return response.status_code == 200
    except Exception as e:
        print(f"Service {service_name} is not healthy: {e}")
        return False


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint that also checks downstream services."""
    services_status = {
        "orchestrator": "healthy",
        "kubernetes-retriever": check_service_health("kubernetes-retriever", KUBERNETES_RETRIEVER_URL),
        "github-retriever": check_service_health("github-retriever", GITHUB_RETRIEVER_URL),
        "llm-service": check_service_health("llm-service", LLM_SERVICE_URL)
    }
    
    all_healthy = all(services_status.values())
    
    return jsonify({
        "status": "healthy" if all_healthy else "degraded",
        "services": services_status
    }), 200 if all_healthy else 503


@app.route('/answer', methods=['POST'])
def answer():
    """
    Answer a query using the RAG pipeline.
    
    Request body:
    {
        "query": "What is a Pod?",
        "knowledge_base": "kubernetes",  # or "github"
        "top_k": 5,
        "generate_answer": true
    }
    
    Response:
    {
        "knowledge_base": "kubernetes",
        "query": "original query",
        "expanded_query": "expanded query",
        "relevant_docs": [
            {"text": "doc1", "score": 1.23},
            ...
        ],
        "answer": "generated answer"
    }
    """
    try:
        data = request.get_json()
        query = data.get('query', '')
        knowledge_base = data.get('knowledge_base', 'kubernetes')
        top_k = data.get('top_k', 5)
        generate_answer = data.get('generate_answer', True)
        
        if not query:
            return jsonify({"error": "Query is required"}), 400
        
        if knowledge_base not in ['kubernetes', 'github']:
            return jsonify({"error": "Invalid knowledge base. Must be 'kubernetes' or 'github'"}), 400
        
        # Step 1: Retrieve relevant documents
        retriever_url = KUBERNETES_RETRIEVER_URL if knowledge_base == 'kubernetes' else GITHUB_RETRIEVER_URL
        
        print(f"\n{'='*70}")
        print(f"Processing query: {query}")
        print(f"Knowledge base: {knowledge_base}")
        print(f"{'='*70}")
        
        print(f"\nStep 1: Retrieving documents from {knowledge_base} retriever...")
        retriever_response = requests.post(
            f"{retriever_url}/retrieve",
            json={
                "query": query,
                "top_k": top_k,
                "min_score": 0.0
            },
            timeout=30
        )
        
        if retriever_response.status_code != 200:
            return jsonify({"error": "Failed to retrieve documents"}), 500
        
        retriever_data = retriever_response.json()
        expanded_query = retriever_data.get('expanded_query', query)
        relevant_docs = retriever_data.get('documents', [])
        
        print(f"Retrieved {len(relevant_docs)} documents")
        print(f"Expanded query: {expanded_query}")
        
        # If no answer generation requested, return just the documents
        if not generate_answer or not relevant_docs:
            return jsonify({
                "knowledge_base": knowledge_base,
                "query": query,
                "expanded_query": expanded_query,
                "relevant_docs": relevant_docs,
                "answer": None
            })
        
        # Step 2: Generate answer using LLM
        print(f"\nStep 2: Generating answer using LLM...")
        context_docs = [doc['text'] for doc in relevant_docs]
        
        llm_response = requests.post(
            f"{LLM_SERVICE_URL}/generate",
            json={
                "query": query,
                "context_docs": context_docs,
                "knowledge_base": knowledge_base,
                "max_tokens": 256,
                "temperature": 0.3
            },
            timeout=60
        )
        
        if llm_response.status_code != 200:
            return jsonify({"error": "Failed to generate answer"}), 500
        
        llm_data = llm_response.json()
        answer = llm_data.get('answer', '')
        
        print(f"\nGenerated answer: {answer}")
        print(f"{'='*70}\n")
        
        return jsonify({
            "knowledge_base": knowledge_base,
            "query": query,
            "expanded_query": expanded_query,
            "relevant_docs": relevant_docs,
            "answer": answer
        })
    
    except requests.exceptions.Timeout:
        return jsonify({"error": "Request timeout. Service may be overloaded."}), 504
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Could not connect to downstream service"}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/retrieve', methods=['POST'])
def retrieve_only():
    """
    Retrieve documents without generating an answer.
    
    Request body:
    {
        "query": "What is a Pod?",
        "knowledge_base": "kubernetes",
        "top_k": 5
    }
    """
    data = request.get_json()
    data['generate_answer'] = False
    
    # Forward to answer endpoint
    with app.test_client() as client:
        response = client.post('/answer', json=data)
        return response.get_json(), response.status_code


if __name__ == '__main__':
    print("Main orchestrator service starting...")
    print(f"Kubernetes Retriever URL: {KUBERNETES_RETRIEVER_URL}")
    print(f"GitHub Retriever URL: {GITHUB_RETRIEVER_URL}")
    print(f"LLM Service URL: {LLM_SERVICE_URL}")
    print("\nOrchestrator ready!")
    
    app.run(host='0.0.0.0', port=5000)
