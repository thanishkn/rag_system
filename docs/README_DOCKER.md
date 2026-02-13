# Containerized RAG System

A microservices-based RAG (Retrieval-Augmented Generation) pipeline with separate containers for document retrieval and LLM-based answer generation.

## Architecture

The system consists of 4 microservices:

```
┌─────────────────────────────────────────────────────────────┐
│                      Orchestrator Service                    │
│                       (Port 5000)                            │
│          Main API - Coordinates all other services           │
└───────────────┬──────────────────┬──────────────────────────┘
                │                  │                  
        ┌───────┴─────┐    ┌──────┴───────┐    ┌──────────────┐
        │   K8s       │    │   GitHub     │    │  LLM Service │
        │  Retriever  │    │  Retriever   │    │  (Flan-T5)   │
        │ (Port 5001) │    │ (Port 5002)  │    │ (Port 5003)  │
        │ BM25 Index  │    │ BM25 Index   │    │   Answer     │
        │             │    │              │    │  Generation  │
        └─────────────┘    └──────────────┘    └──────────────┘
             │                    │                    │
         [Volume]            [Volume]              [Volume]
        K8s Cache           GitHub Cache          LLM Models
```

### Services

1. **Kubernetes Retriever** (Port 5001)
   - BM25-based document retrieval for Kubernetes docs
   - Returns top-k relevant documents
   - Uses persistent cache for BM25 index

2. **GitHub Retriever** (Port 5002)
   - BM25-based document retrieval for GitHub docs
   - Returns top-k relevant documents
   - Uses persistent cache for BM25 index

3. **LLM Service** (Port 5003)
   - Flan-T5 model for answer generation
   - Takes query + context documents
   - Returns generated answers
   - Model weights cached in volume

4. **Orchestrator** (Port 5000)
   - Main API endpoint
   - Coordinates retriever and LLM services
   - Health monitoring for all services

## Volumes

- `kubernetes-cache`: BM25 index cache for Kubernetes docs
- `github-cache`: BM25 index cache for GitHub docs
- `llm-models`: Hugging Face model weights (Flan-T5)

## Quick Start

### Prerequisites

- Docker
- Docker Compose
- At least 4GB RAM (8GB recommended)
- Internet connection (first run to download models)

### 1. Build and Start All Services

```bash
docker-compose up --build
```

This will:
- Build all 4 Docker images
- Download Flan-T5 model (~300MB) on first run
- Build BM25 indices (cached in volumes)
- Start all services

**First run takes 5-10 minutes** due to model downloads. Subsequent starts are much faster!

### 2. Check Service Health

```bash
curl http://localhost:5000/health
```

Expected response:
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

### 3. Test the System

#### Query Kubernetes Documentation

```bash
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is a Pod in Kubernetes?",
    "knowledge_base": "kubernetes",
    "top_k": 3
  }'
```

#### Query GitHub Documentation

```bash
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is a pull request?",
    "knowledge_base": "github",
    "top_k": 3
  }'
```

## API Endpoints

### Orchestrator Service (Main API)

#### POST /answer
Complete RAG pipeline - retrieve documents and generate answer

**Request:**
```json
{
  "query": "Your question here",
  "knowledge_base": "kubernetes",  // or "github"
  "top_k": 5,
  "generate_answer": true
}
```

**Response:**
```json
{
  "knowledge_base": "kubernetes",
  "query": "original query",
  "expanded_query": "expanded query with synonyms",
  "relevant_docs": [
    {"text": "document text", "score": 1.23},
    ...
  ],
  "answer": "Generated answer from LLM"
}
```

#### POST /retrieve
Retrieve documents only (no LLM generation)

**Request:**
```json
{
  "query": "Your question here",
  "knowledge_base": "kubernetes",
  "top_k": 5
}
```

### Individual Services

#### Kubernetes Retriever (Port 5001)
- POST /retrieve - Get relevant Kubernetes documents
- GET /health - Service health check

#### GitHub Retriever (Port 5002)
- POST /retrieve - Get relevant GitHub documents
- GET /health - Service health check

#### LLM Service (Port 5003)
- POST /generate - Generate answer from context
- GET /health - Service health check

## Using the Python Client

```bash
python test_client.py
```

## Managing the System

### Start Services (Background)
```bash
docker-compose up -d
```

### Stop Services
```bash
docker-compose down
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f orchestrator
docker-compose logs -f llm-service
```

### Restart a Single Service
```bash
docker-compose restart orchestrator
```

### Remove Everything (Including Volumes)
```bash
docker-compose down -v
```

⚠️ **Warning:** This will delete cached BM25 indices and downloaded models!

## Troubleshooting

### Service Not Starting

Check logs:
```bash
docker-compose logs <service-name>
```

### Out of Memory

Reduce services or increase Docker memory limit:
- Docker Desktop: Settings → Resources → Memory

### Slow Responses

First query to LLM service is slow (~10-30s) as model loads into memory. Subsequent queries are faster.

### Port Already in Use

Change ports in `docker-compose.yml`:
```yaml
ports:
  - "8000:5000"  # Use 8000 instead of 5000
```

## Scaling

### Scale Retriever Services

```bash
docker-compose up -d --scale kubernetes-retriever=3
```

Then add a load balancer (nginx/traefik) in front.

### GPU Support (for faster LLM)

Uncomment the GPU section in `docker-compose.yml`:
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

Requires:
- NVIDIA GPU
- nvidia-docker runtime

## Development

### Update a Service

1. Modify service code
2. Rebuild specific service:
```bash
docker-compose up -d --build orchestrator
```

### Add New Documents

1. Update `kubernetes_docs.txt` or `github_docs.txt`
2. Remove cache volume:
```bash
docker volume rm rag-system_kubernetes-cache
```
3. Restart service

## Performance

- **Cold Start**: 5-10 minutes (first time)
- **Warm Start**: 30-60 seconds
- **Query Latency**: 
  - Document Retrieval: 50-200ms
  - LLM Generation: 2-10 seconds
  - End-to-end: 2-10 seconds

## Resource Usage

- Kubernetes Retriever: ~100MB RAM
- GitHub Retriever: ~100MB RAM
- LLM Service: ~2GB RAM
- Orchestrator: ~50MB RAM
- **Total**: ~2.5GB RAM

## License

MIT
