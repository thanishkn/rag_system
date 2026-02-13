"""
LLM Service - Flan-T5 Answer Generation
Provides answer generation via REST API
"""

from flask import Flask, request, jsonify
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
import torch

app = Flask(__name__)

print("Loading Flan-T5 model...")
print("Loading from local model files...")

# Load Flan-T5 model from local directory
model_path = "/models/flan-t5-small"
model_name = "google/flan-t5-small"

try:
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, trust_remote_code=False)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_path, local_files_only=True, trust_remote_code=False)
except Exception as e:
    print(f"Error loading from {model_path}: {e}")
    print("Trying alternative loading method...")
    import os
    os.environ['HF_HUB_OFFLINE'] = '1'
    tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir="/models", local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name, cache_dir="/models", local_files_only=True)

# Check if GPU is available
device = 0 if torch.cuda.is_available() else -1
print(f"Using device: {'GPU' if device == 0 else 'CPU'}")

# Create pipeline
answer_generator = pipeline(
    "text2text-generation",
    model=model,
    tokenizer=tokenizer,
    device=device
)

print("Flan-T5 LLM service ready!")


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "llm-service",
        "model": model_name,
        "device": "GPU" if device == 0 else "CPU"
    })


@app.route('/generate', methods=['POST'])
def generate():
    """
    Generate answer based on query and context documents.
    
    Request body:
    {
        "query": "What is a Pod?",
        "context_docs": ["doc1", "doc2", ...],
        "knowledge_base": "kubernetes",
        "max_tokens": 256,
        "temperature": 0.3
    }
    
    Response:
    {
        "answer": "generated answer text"
    }
    """
    try:
        data = request.get_json()
        query = data.get('query', '')
        context_docs = data.get('context_docs', [])
        knowledge_base = data.get('knowledge_base', 'kubernetes')
        max_tokens = data.get('max_tokens', 256)
        temperature = data.get('temperature', 0.3)
        
        if not query:
            return jsonify({"error": "Query is required"}), 400
        
        if not context_docs:
            return jsonify({"error": "Context documents are required"}), 400
        
        # Create context from retrieved documents
        context = "\n\n".join(context_docs)
        
        # Customize prompt based on knowledge base
        kb_name = "Kubernetes" if knowledge_base == 'kubernetes' else "GitHub"
        
        # Prompt for answer generation
        prompt = f"""Based on the {kb_name} documentation below, answer the question in your own words. You can rephrase it without changing it's meaning.

Documentation:
{context}

Question: {query}
Answer:"""
        
        # Generate answer
        result = answer_generator(
            prompt,
            max_new_tokens=max_tokens,
            min_length=20,
            num_return_sequences=1,
            do_sample=True,
            temperature=temperature,
            top_p=0.9,
        )
        
        # Extract answer
        answer = result[0]['generated_text'].strip()
        
        return jsonify({"answer": answer})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003)
