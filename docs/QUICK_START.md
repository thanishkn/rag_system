# Quick Start Guide - Containerized RAG System

## What You Just Got

A fully containerized RAG (Retrieval-Augmented Generation) pipeline with:
- **4 microservices** running in separate Docker containers
- **3 persistent volumes** for caching data
- **REST APIs** for communication between services
- **Health checks** and automatic restarts

## Architecture Overview

```
Your Computer
    ↓ Query
┌─────────────────────────────────────────────┐
│  Orchestrator (Port 5000)                   │ ← Main Entry Point
│  - Coordinates everything                   │
└────┬────────────────┬───────────────────────┘
     │                │                │
     ↓                ↓                ↓
┌─────────┐    ┌─────────┐    ┌──────────┐
│   K8s   │    │ GitHub  │    │   LLM    │
│ Docs    │    │  Docs   │    │ Flan-T5  │
│ BM25    │    │  BM25   │    │ Answer   │
└─────────┘    └─────────┘    └──────────┘
     │              │              │
[K8s Cache]  [GitHub Cache]  [Model Cache]
```

## Step-by-Step Setup

### 1. Prerequisites Check

```powershell
# Check Docker is installed
docker --version
docker-compose --version

# Verify Docker is running
docker ps
```

If Docker is not installed:
- Download from: https://www.docker.com/products/docker-desktop

### 2. Build and Start Everything

```powershell
# Option A: Using docker-compose
docker-compose up --build

# Option B: Using Make (if you have it)
make build
make up
```

**What's happening:**
- Building 4 Docker images (~5 minutes)
- Downloading Flan-T5 model (~300MB, first time only)
- Building BM25 indices
- Starting all services

**Expected output:**
```
✓ Building kubernetes-retriever
✓ Building github-retriever  
✓ Building llm-service
✓ Building orchestrator
✓ Starting services...
```

### 3. Wait for Services to Be Ready

First startup takes **5-10 minutes** because:
- Downloading AI model from Hugging Face
- Building BM25 search indices
- Initializing all services

Check status:
```powershell
# Check health
curl http://localhost:5000/health

# Or view logs
docker-compose logs -f
```

When you see "✓ All services healthy", you're ready!

### 4. Test the System

#### Quick Test

```powershell
# Query Kubernetes docs
curl -X POST http://localhost:5000/answer -H "Content-Type: application/json" -d "{\"query\": \"What is a Pod?\", \"knowledge_base\": \"kubernetes\", \"top_k\": 3}"

# Query GitHub docs  
curl -X POST http://localhost:5000/answer -H "Content-Type: application/json" -d "{\"query\": \"What is a pull request?\", \"knowledge_base\": \"github\", \"top_k\": 3}"
```

#### Interactive Test

```powershell
python test_client.py
```

This will:
- Check all services are healthy
- Run example queries
- Start interactive mode

## Using the System

### REST API Examples

#### Full RAG Pipeline (Retrieve + Generate Answer)

```bash
POST http://localhost:5000/answer
Content-Type: application/json

{
  "query": "What is a Pod in Kubernetes?",
  "knowledge_base": "kubernetes",  # or "github"
  "top_k": 5,
  "generate_answer": true
}
```

**Response:**
```json
{
  "knowledge_base": "kubernetes",
  "query": "What is a Pod in Kubernetes?",
  "expanded_query": "What is a Pod pods containers cluster...",
  "relevant_docs": [
    {
      "text": "A Pod is the smallest deployable unit...",
      "score": 3.456
    }
  ],
  "answer": "A Pod is a group of one or more containers..."
}
```

#### Retrieve Documents Only (No LLM)

```bash
POST http://localhost:5000/retrieve
Content-Type: application/json

{
  "query": "What is a Pod?",
  "knowledge_base": "kubernetes",
  "top_k": 5
}
```

### Python Examples

```python
import requests

# Query the system
response = requests.post(
    "http://localhost:5000/answer",
    json={
        "query": "What is a Pod?",
        "knowledge_base": "kubernetes",
        "top_k": 3
    }
)

result = response.json()
print(result["answer"])
```

### Individual Services

You can also query services directly:

```bash
# Kubernetes Retriever
POST http://localhost:5001/retrieve

# GitHub Retriever  
POST http://localhost:5002/retrieve

# LLM Service
POST http://localhost:5003/generate
```

## Common Tasks

### View Logs

```powershell
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f orchestrator
docker-compose logs -f kubernetes-retriever
docker-compose logs -f github-retriever
docker-compose logs -f llm-service
```

### Stop Services

```powershell
# Stop (keeps volumes)
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

### Restart Services

```powershell
# Restart all
docker-compose restart

# Restart one service
docker-compose restart orchestrator
```

### Rebuild After Code Changes

```powershell
# Rebuild all
docker-compose up -d --build

# Rebuild one service
docker-compose up -d --build orchestrator
```

## Understanding Volumes

Your system uses 3 persistent volumes:

### 1. `kubernetes-cache`
- Stores BM25 index for Kubernetes docs
- Rebuilt automatically if you update kubernetes_docs.txt
- Delete to force rebuild: `docker volume rm rag-system_kubernetes-cache`

### 2. `github-cache`
- Stores BM25 index for GitHub docs
- Rebuilt automatically if you update github_docs.txt
- Delete to force rebuild: `docker volume rm rag-system_github-cache`

### 3. `llm-models`
- Stores downloaded Flan-T5 model (~300MB)
- Persists across restarts
- Delete to re-download: `docker volume rm rag-system_llm-models`

## Troubleshooting

### "Connection refused" errors

Services not started yet. Wait 1-2 minutes and try again.

```powershell
docker-compose ps  # Check status
```

### "Out of memory" errors

Increase Docker memory:
- Docker Desktop → Settings → Resources → Memory
- Recommended: 4GB minimum, 8GB for best performance

### Slow first query

Normal! LLM loads into memory on first use (~10-30 seconds).
Subsequent queries are much faster (2-5 seconds).

### Port already in use

Change ports in `docker-compose.yml`:
```yaml
orchestrator:
  ports:
    - "8000:5000"  # Use 8000 instead of 5000
```

### Services keep restarting

Check logs:
```powershell
docker-compose logs <service-name>
```

Common issues:
- Not enough memory
- Documents file not found
- Model download failed (check internet)

## Performance

**First Start:**
- Time: 5-10 minutes
- Downloads: ~300MB model
- One-time setup

**Subsequent Starts:**
- Time: 30-60 seconds
- Uses cached data

**Query Performance:**
- Document retrieval: 50-200ms
- Answer generation: 2-10 seconds
- Total: 2-10 seconds per query

## Next Steps

### Add More Documents

1. Edit `kubernetes_docs.txt` or `github_docs.txt`
2. Remove the cache volume:
   ```powershell
   docker volume rm rag-system_kubernetes-cache
   ```
3. Restart the service:
   ```powershell
   docker-compose restart kubernetes-retriever
   ```

### Use a Bigger Model

Edit `services/llm_service/llm_service.py`:
```python
# Change this line:
model_name = "google/flan-t5-base"  # Better quality, ~850MB
```

Then rebuild:
```powershell
docker-compose up -d --build llm-service
```

### Add GPU Support

Requires NVIDIA GPU and nvidia-docker.

Uncomment in `docker-compose.yml`:
```yaml
llm-service:
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

### Deploy to Production

For production deployment:
1. Use environment variables for URLs
2. Add authentication
3. Use reverse proxy (nginx/traefik)
4. Set up monitoring (Prometheus/Grafana)
5. Configure resource limits

## Getting Help

### Check Service Health
```powershell
curl http://localhost:5000/health
```

### View All Container Status
```powershell
docker-compose ps
```

### Inspect a Container
```powershell
docker-compose exec orchestrator sh
```

### Clean Everything and Start Fresh
```powershell
# WARNING: Deletes all cached data!
docker-compose down -v
docker-compose up --build
```

## Summary

✅ **To Start:** `docker-compose up -d`  
✅ **To Stop:** `docker-compose down`  
✅ **To Test:** `python test_client.py`  
✅ **To Query:** `POST http://localhost:5000/answer`  
✅ **To View Logs:** `docker-compose logs -f`

Enjoy your containerized RAG system! 🚀
