"""
Kubernetes Document Retriever Service
Provides BM25-based document retrieval via REST API
"""

from flask import Flask, request, jsonify
import numpy as np
from typing import List, Tuple, Dict
import re
from collections import Counter
import math
import pickle
import os
import hashlib

app = Flask(__name__)

# Load documents from text files
def load_docs(filepath: str) -> List[str]:
    """Load documentation from text file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        docs = [line.strip() for line in f if line.strip()]
    return docs


class BM25:
    """BM25 algorithm for better relevance ranking than TF-IDF."""
    
    def __init__(self, documents: List[str], k1: float = 1.5, b: float = 0.75, cache_dir: str = ".bm25_cache"):
        """Initialize BM25 with documents."""
        self.documents = documents
        self.k1 = k1
        self.b = b
        self.cache_dir = cache_dir
        
        # Try to load from cache first
        if self._load_from_cache():
            print("Loaded BM25 index from cache!")
        else:
            print("Building BM25 index...")
            self.tokenized_docs = [self._tokenize(doc) for doc in documents]
            self.doc_freqs = self._calculate_doc_frequencies()
            self.avgdl = sum(len(doc) for doc in self.tokenized_docs) / len(documents)
            self.idf = self._calculate_idf()
            self._save_to_cache()
            print("BM25 index built and cached!")
    
    def _get_cache_key(self) -> str:
        """Generate a unique cache key based on documents content."""
        docs_string = "||".join(self.documents)
        return hashlib.md5(docs_string.encode()).hexdigest()
    
    def _get_cache_path(self) -> str:
        """Get the cache file path."""
        os.makedirs(self.cache_dir, exist_ok=True)
        cache_key = self._get_cache_key()
        return os.path.join(self.cache_dir, f"bm25_{cache_key}.pkl")
    
    def _save_to_cache(self):
        """Save BM25 index to cache."""
        try:
            cache_data = {
                'tokenized_docs': self.tokenized_docs,
                'doc_freqs': self.doc_freqs,
                'avgdl': self.avgdl,
                'idf': self.idf,
                'k1': self.k1,
                'b': self.b,
                'num_docs': len(self.documents)
            }
            cache_path = self._get_cache_path()
            with open(cache_path, 'wb') as f:
                pickle.dump(cache_data, f)
            print(f"Saved BM25 index to {cache_path}")
        except Exception as e:
            print(f"Warning: Could not save cache: {e}")
    
    def _load_from_cache(self) -> bool:
        """Load BM25 index from cache if available."""
        try:
            cache_path = self._get_cache_path()
            if not os.path.exists(cache_path):
                return False
            
            with open(cache_path, 'rb') as f:
                cache_data = pickle.load(f)
            
            if cache_data['num_docs'] != len(self.documents):
                print("Cache invalid (document count mismatch)")
                return False
            
            self.tokenized_docs = cache_data['tokenized_docs']
            self.doc_freqs = cache_data['doc_freqs']
            self.avgdl = cache_data['avgdl']
            self.idf = cache_data['idf']
            self.k1 = cache_data['k1']
            self.b = cache_data['b']
            
            return True
        except Exception as e:
            print(f"Could not load cache: {e}")
            return False
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into words."""
        tokens = re.findall(r'\w+', text.lower())
        return tokens
    
    def _calculate_doc_frequencies(self) -> Dict[str, int]:
        """Calculate how many documents each term appears in."""
        doc_freqs = {}
        for doc in self.tokenized_docs:
            unique_terms = set(doc)
            for term in unique_terms:
                doc_freqs[term] = doc_freqs.get(term, 0) + 1
        return doc_freqs
    
    def _calculate_idf(self) -> Dict[str, float]:
        """Calculate IDF (Inverse Document Frequency) for each term."""
        idf = {}
        num_docs = len(self.documents)
        
        for term, freq in self.doc_freqs.items():
            idf[term] = math.log((num_docs - freq + 0.5) / (freq + 0.5) + 1.0)
        
        return idf
    
    def score(self, query: str, doc_index: int) -> float:
        """Calculate BM25 score for a query against a specific document."""
        query_tokens = self._tokenize(query)
        doc_tokens = self.tokenized_docs[doc_index]
        doc_len = len(doc_tokens)
        
        term_freqs = Counter(doc_tokens)
        
        score = 0.0
        for term in query_tokens:
            if term not in self.idf:
                continue
            
            tf = term_freqs.get(term, 0)
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avgdl))
            
            score += self.idf[term] * (numerator / denominator)
        
        return score
    
    def get_scores(self, query: str) -> List[float]:
        """Get BM25 scores for query against all documents."""
        return [self.score(query, i) for i in range(len(self.documents))]


def expand_query_kubernetes(query: str) -> str:
    """Expand query using Kubernetes-specific terms."""
    query_lower = query.lower()
    expansions = []
    
    k8s_expansions = {
        'pod': ['pods', 'containers', 'cluster'],
        'service': ['services', 'expose', 'network', 'traffic'],
        'node': ['nodes', 'worker', 'machine'],
        'deployment': ['deployments', 'replicated', 'application'],
        'namespace': ['namespaces', 'isolation', 'resources'],
        'volume': ['volumes', 'storage', 'data', 'directory'],
        'controller': ['controllers', 'control', 'loops', 'state'],
        'api': ['api', 'interface', 'server', 'restful'],
        'cluster': ['clusters', 'nodes', 'worker'],
        'container': ['containers', 'image', 'runtime'],
        'label': ['labels', 'tags', 'selector'],
        'replica': ['replicas', 'replicaset', 'copies', 'duplicate'],
        'kubectl': ['command', 'tool', 'cli'],
        'kubelet': ['agent', 'node'],
        'daemonset': ['daemon', 'copy', 'nodes'],
        'statefulset': ['stateful', 'ordering', 'unique'],
    }
    
    for term, related in k8s_expansions.items():
        if term in query_lower:
            expansions.extend(related)
    
    if expansions:
        return f"{query} {' '.join(set(expansions))}"
    return query


# Load documents and initialize BM25
print("Loading Kubernetes documentation...")
kubernetes_docs = load_docs("/data/kubernetes_docs.txt")
print(f"Loaded {len(kubernetes_docs)} Kubernetes documents")

print("Initializing BM25 index...")
bm25_index = BM25(kubernetes_docs, cache_dir="/cache/.bm25_cache_kubernetes")
print("Kubernetes retriever service ready!")


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "kubernetes-retriever"})


@app.route('/retrieve', methods=['POST'])
def retrieve():
    """
    Retrieve top-k documents for a query.
    
    Request body:
    {
        "query": "What is a Pod?",
        "top_k": 5,
        "min_score": 0.0
    }
    
    Response:
    {
        "query": "original query",
        "expanded_query": "expanded query",
        "documents": [
            {"text": "doc text", "score": 1.234},
            ...
        ]
    }
    """
    try:
        data = request.get_json()
        query = data.get('query', '')
        top_k = data.get('top_k', 5)
        min_score = data.get('min_score', 0.0)
        
        if not query:
            return jsonify({"error": "Query is required"}), 400
        
        # Expand query
        expanded_query = expand_query_kubernetes(query)
        
        # Get BM25 scores
        scores = bm25_index.get_scores(expanded_query)
        
        # Get top-k documents
        doc_scores = list(zip(kubernetes_docs, scores))
        doc_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Filter by minimum score and limit to top_k
        results = [
            {"text": doc, "score": float(score)}
            for doc, score in doc_scores[:top_k]
            if score > min_score
        ]
        
        return jsonify({
            "query": query,
            "expanded_query": expanded_query,
            "documents": results
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
