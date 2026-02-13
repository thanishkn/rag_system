"""
Test Client for Containerized RAG System
"""

import requests
import json
import time


ORCHESTRATOR_URL = "http://localhost:5000"


def check_health():
    """Check if all services are healthy."""
    print("Checking service health...")
    try:
        response = requests.get(f"{ORCHESTRATOR_URL}/health", timeout=10)
        health_data = response.json()
        
        print(f"\nStatus: {health_data['status']}")
        print("\nServices:")
        for service, status in health_data['services'].items():
            status_emoji = "✓" if status in ["healthy", True] else "✗"
            print(f"  {status_emoji} {service}: {status}")
        
        return health_data['status'] == 'healthy'
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to orchestrator service.")
        print("Make sure Docker containers are running: docker-compose up")
        return False
    except Exception as e:
        print(f"❌ Error checking health: {e}")
        return False


def query_rag(query: str, knowledge_base: str = "kubernetes", top_k: int = 3):
    """Query the RAG system."""
    print(f"\n{'='*70}")
    print(f"Query: {query}")
    print(f"Knowledge Base: {knowledge_base.upper()}")
    print(f"{'='*70}\n")
    
    try:
        start_time = time.time()
        
        response = requests.post(
            f"{ORCHESTRATOR_URL}/answer",
            json={
                "query": query,
                "knowledge_base": knowledge_base,
                "top_k": top_k,
                "generate_answer": True
            },
            timeout=60
        )
        
        elapsed_time = time.time() - start_time
        
        if response.status_code != 200:
            print(f"❌ Error: {response.json().get('error', 'Unknown error')}")
            return None
        
        result = response.json()
        
        # Display results
        print(f"Expanded Query: {result['expanded_query']}\n")
        
        print(f"Retrieved Documents ({len(result['relevant_docs'])}):")
        print("-" * 70)
        for i, doc in enumerate(result['relevant_docs'], 1):
            print(f"\n{i}. [Score: {doc['score']:.3f}]")
            print(f"   {doc['text'][:200]}..." if len(doc['text']) > 200 else f"   {doc['text']}")
        
        print(f"\n{'='*70}")
        print("Generated Answer:")
        print("-" * 70)
        print(result['answer'])
        print(f"\n{'='*70}")
        print(f"⏱️  Query completed in {elapsed_time:.2f} seconds")
        print(f"{'='*70}\n")
        
        return result
        
    except requests.exceptions.Timeout:
        print("❌ Request timed out. Service may be overloaded.")
        return None
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to service. Is it running?")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def main():
    """Run test queries."""
    print("=" * 70)
    print("Containerized RAG System - Test Client")
    print("=" * 70)
    
    # Check health first
    if not check_health():
        print("\n⚠️  Some services are not healthy. Please check docker-compose logs.")
        return
    
    print("\n✓ All services are healthy!\n")
    time.sleep(1)
    
    # Test queries
    print("\n" + "=" * 70)
    print("Running Test Queries")
    print("=" * 70)
    
    # Kubernetes queries
    print("\n--- Testing Kubernetes Knowledge Base ---\n")
    
    queries_k8s = [
        "What is a Pod in Kubernetes?",
        "Explain DaemonSet",
    ]
    
    for query in queries_k8s:
        query_rag(query, knowledge_base="kubernetes", top_k=3)
        time.sleep(1)
    
    # GitHub queries
    print("\n--- Testing GitHub Knowledge Base ---\n")
    
    queries_github = [
        "What is a pull request?",
        "How do I fork a repository?",
    ]
    
    for query in queries_github:
        query_rag(query, knowledge_base="github", top_k=3)
        time.sleep(1)
    
    # Interactive mode
    print("\n" + "=" * 70)
    print("Interactive Mode")
    print("=" * 70)
    print("\nType your questions (or 'quit' to exit)")
    
    while True:
        try:
            print("\n1. Kubernetes")
            print("2. GitHub")
            kb_choice = input("Select knowledge base [1/2] or 'quit': ").strip()
            
            if kb_choice.lower() in ['quit', 'exit', 'q']:
                break
            
            kb = 'kubernetes' if kb_choice == '1' else 'github'
            
            query = input("Your question: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['quit', 'exit', 'q']:
                break
            
            query_rag(query, knowledge_base=kb, top_k=3)
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except EOFError:
            break
    
    print("\nThank you for testing the RAG system!")


if __name__ == "__main__":
    main()
