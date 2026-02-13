# API Examples and Testing

## Health Check

### Check All Services
```bash
curl http://localhost:5000/health | python -m json.tool
```

**Response:**
```json
{
  "status": "healthy",
  "services": {
    "orchestrator": "healthy",
    "kubernetes-retriever": true,
    "github-retriever": true,
    "llm-service": true
  }
}
```

### Check Individual Services
```bash
curl http://localhost:5001/health  # Kubernetes Retriever
curl http://localhost:5002/health  # GitHub Retriever
curl http://localhost:5003/health  # LLM Service
```

## Main Orchestrator API (Port 5000)

### 1. Full RAG Pipeline (Retrieve + Generate)

#### Kubernetes Query
```bash
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is a Pod in Kubernetes?",
    "knowledge_base": "kubernetes",
    "top_k": 3,
    "generate_answer": true
  }' | python -m json.tool
```

#### GitHub Query
```bash
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is a pull request?",
    "knowledge_base": "github",
    "top_k": 3,
    "generate_answer": true
  }' | python -m json.tool
```

#### More Examples
```bash
# Kubernetes: Services
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How do Services work in Kubernetes?",
    "knowledge_base": "kubernetes",
    "top_k": 5
  }'

# Kubernetes: Deployments
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Explain Kubernetes Deployments",
    "knowledge_base": "kubernetes",
    "top_k": 3
  }'

# GitHub: Branches
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How do I create a branch?",
    "knowledge_base": "github",
    "top_k": 3
  }'

# GitHub: Actions
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are GitHub Actions?",
    "knowledge_base": "github",
    "top_k": 5
  }'
```

### 2. Retrieve Documents Only (No LLM)

```bash
curl -X POST http://localhost:5000/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is a Pod?",
    "knowledge_base": "kubernetes",
    "top_k": 5
  }' | python -m json.tool
```

## Kubernetes Retriever API (Port 5001)

### Direct Document Retrieval
```bash
curl -X POST http://localhost:5001/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Pod",
    "top_k": 3,
    "min_score": 0.0
  }' | python -m json.tool
```

**Response:**
```json
{
  "query": "Pod",
  "expanded_query": "Pod pods containers cluster",
  "documents": [
    {
      "text": "A Pod is the smallest deployable unit...",
      "score": 3.456
    },
    {
      "text": "Pods are the basic building blocks...",
      "score": 2.891
    }
  ]
}
```

## GitHub Retriever API (Port 5002)

### Direct Document Retrieval
```bash
curl -X POST http://localhost:5002/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "pull request",
    "top_k": 3,
    "min_score": 0.0
  }' | python -m json.tool
```

## LLM Service API (Port 5003)

### Direct Answer Generation
```bash
curl -X POST http://localhost:5003/generate \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is a Pod?",
    "context_docs": [
      "A Pod is the smallest deployable unit in Kubernetes.",
      "Pods contain one or more containers.",
      "Kubernetes manages Pods as a group."
    ],
    "knowledge_base": "kubernetes",
    "max_tokens": 256,
    "temperature": 0.3
  }' | python -m json.tool
```

**Response:**
```json
{
  "answer": "A Pod is the smallest deployable unit in Kubernetes that contains one or more containers which are managed as a group."
}
```

## PowerShell Examples (Windows)

### Health Check
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/health" -Method Get | ConvertTo-Json
```

### Full Query
```powershell
$body = @{
    query = "What is a Pod in Kubernetes?"
    knowledge_base = "kubernetes"
    top_k = 3
    generate_answer = $true
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:5000/answer" -Method Post -Body $body -ContentType "application/json" | ConvertTo-Json
```

## Python Examples

### Using requests library
```python
import requests
import json

# Health check
response = requests.get("http://localhost:5000/health")
print(json.dumps(response.json(), indent=2))

# Full RAG query
response = requests.post(
    "http://localhost:5000/answer",
    json={
        "query": "What is a Pod in Kubernetes?",
        "knowledge_base": "kubernetes",
        "top_k": 3,
        "generate_answer": True
    }
)

result = response.json()
print(f"\nQuery: {result['query']}")
print(f"Expanded: {result['expanded_query']}")
print(f"\nRelevant Documents: {len(result['relevant_docs'])}")
for i, doc in enumerate(result['relevant_docs'], 1):
    print(f"\n{i}. [Score: {doc['score']:.3f}]")
    print(f"   {doc['text'][:100]}...")
print(f"\nAnswer:\n{result['answer']}")
```

### Async with aiohttp
```python
import aiohttp
import asyncio
import json

async def query_rag(query, knowledge_base="kubernetes"):
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "http://localhost:5000/answer",
            json={
                "query": query,
                "knowledge_base": knowledge_base,
                "top_k": 3
            }
        ) as response:
            return await response.json()

# Run multiple queries in parallel
async def main():
    queries = [
        ("What is a Pod?", "kubernetes"),
        ("What is a Service?", "kubernetes"),
        ("What is a pull request?", "github"),
    ]
    
    tasks = [query_rag(q, kb) for q, kb in queries]
    results = await asyncio.gather(*tasks)
    
    for result in results:
        print(f"\nQ: {result['query']}")
        print(f"A: {result['answer']}")

asyncio.run(main())
```

## JavaScript/Node.js Examples

### Using fetch
```javascript
// Health check
fetch('http://localhost:5000/health')
  .then(res => res.json())
  .then(data => console.log(data));

// Full query
fetch('http://localhost:5000/answer', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    query: 'What is a Pod in Kubernetes?',
    knowledge_base: 'kubernetes',
    top_k: 3,
    generate_answer: true
  })
})
  .then(res => res.json())
  .then(data => {
    console.log('Query:', data.query);
    console.log('Answer:', data.answer);
    console.log('Documents:', data.relevant_docs.length);
  });
```

### Using axios
```javascript
const axios = require('axios');

async function queryRAG(query, knowledgeBase = 'kubernetes') {
  try {
    const response = await axios.post('http://localhost:5000/answer', {
      query: query,
      knowledge_base: knowledgeBase,
      top_k: 3,
      generate_answer: true
    });
    
    return response.data;
  } catch (error) {
    console.error('Error:', error.message);
  }
}

// Usage
(async () => {
  const result = await queryRAG('What is a Pod?', 'kubernetes');
  console.log('Answer:', result.answer);
})();
```

## Load Testing

### Using Apache Bench
```bash
# Create request file
echo '{"query":"What is a Pod?","knowledge_base":"kubernetes","top_k":3}' > request.json

# Run load test (100 requests, 10 concurrent)
ab -n 100 -c 10 -p request.json -T application/json \
  http://localhost:5000/answer
```

### Using wrk
```bash
# Install wrk first
# Ubuntu: sudo apt-get install wrk

wrk -t4 -c10 -d30s --latency \
  -s post.lua \
  http://localhost:5000/answer
```

**post.lua:**
```lua
wrk.method = "POST"
wrk.body = '{"query":"What is a Pod?","knowledge_base":"kubernetes","top_k":3}'
wrk.headers["Content-Type"] = "application/json"
```

## Performance Testing Script

### Python Performance Test
```python
import requests
import time
import statistics

def test_performance(num_requests=10):
    url = "http://localhost:5000/answer"
    query = {
        "query": "What is a Pod?",
        "knowledge_base": "kubernetes",
        "top_k": 3
    }
    
    latencies = []
    errors = 0
    
    print(f"Testing {num_requests} requests...")
    
    for i in range(num_requests):
        try:
            start = time.time()
            response = requests.post(url, json=query, timeout=60)
            latency = time.time() - start
            
            if response.status_code == 200:
                latencies.append(latency)
                print(f"Request {i+1}: {latency:.2f}s ✓")
            else:
                errors += 1
                print(f"Request {i+1}: Error {response.status_code} ✗")
        except Exception as e:
            errors += 1
            print(f"Request {i+1}: {e} ✗")
    
    if latencies:
        print(f"\nResults:")
        print(f"  Successful: {len(latencies)}/{num_requests}")
        print(f"  Errors: {errors}")
        print(f"  Min: {min(latencies):.2f}s")
        print(f"  Max: {max(latencies):.2f}s")
        print(f"  Mean: {statistics.mean(latencies):.2f}s")
        print(f"  Median: {statistics.median(latencies):.2f}s")

if __name__ == "__main__":
    test_performance(10)
```

## Batch Processing

### Process Multiple Queries
```python
import requests
import json

queries = [
    ("What is a Pod?", "kubernetes"),
    ("What is a Service?", "kubernetes"),
    ("What is a Deployment?", "kubernetes"),
    ("What is a pull request?", "github"),
    ("How do I fork a repository?", "github"),
]

results = []

for query, kb in queries:
    response = requests.post(
        "http://localhost:5000/answer",
        json={
            "query": query,
            "knowledge_base": kb,
            "top_k": 3
        }
    )
    results.append(response.json())

# Save to file
with open('batch_results.json', 'w') as f:
    json.dump(results, f, indent=2)

print(f"Processed {len(results)} queries")
```

## Error Handling Examples

### Python with retry
```python
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

def get_session_with_retry():
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    return session

def query_with_retry(query, knowledge_base="kubernetes"):
    session = get_session_with_retry()
    try:
        response = session.post(
            "http://localhost:5000/answer",
            json={
                "query": query,
                "knowledge_base": knowledge_base,
                "top_k": 3
            },
            timeout=60
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error: {e}")
        return None
```

## Monitoring Script

```bash
#!/bin/bash

echo "RAG System Monitoring"
echo "===================="

while true; do
    echo ""
    echo "$(date)"
    echo "---"
    
    # Check health
    health=$(curl -s http://localhost:5000/health)
    echo "Health: $(echo $health | jq -r .status)"
    
    # Check containers
    echo "Containers:"
    docker-compose ps --format "table {{.Service}}\t{{.Status}}"
    
    # Check resource usage
    echo ""
    echo "Resource Usage:"
    docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"
    
    sleep 30
done
```

## Complete Test Suite

Save as `test_all.sh`:
```bash
#!/bin/bash

echo "Testing RAG System"
echo "=================="

# Test 1: Health check
echo ""
echo "Test 1: Health Check"
curl -s http://localhost:5000/health | jq .

# Test 2: Kubernetes query
echo ""
echo "Test 2: Kubernetes Query"
curl -s -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query":"What is a Pod?","knowledge_base":"kubernetes","top_k":3}' \
  | jq '.answer'

# Test 3: GitHub query
echo ""
echo "Test 3: GitHub Query"
curl -s -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query":"What is a pull request?","knowledge_base":"github","top_k":3}' \
  | jq '.answer'

# Test 4: Retrieve only
echo ""
echo "Test 4: Retrieve Only (No LLM)"
curl -s -X POST http://localhost:5000/retrieve \
  -H "Content-Type: application/json" \
  -d '{"query":"Service","knowledge_base":"kubernetes","top_k":2}' \
  | jq '.documents | length'

echo ""
echo "All tests completed!"
```

Make executable: `chmod +x test_all.sh`
Run: `./test_all.sh`
