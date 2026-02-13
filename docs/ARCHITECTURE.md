# Container Architecture Summary

## Directory Structure

```
RAG System/
├── docker-compose.yml              # Main orchestration file
├── kubernetes_docs.txt             # K8s documentation (mounted as volume)
├── github_docs.txt                 # GitHub documentation (mounted as volume)
├── test_client.py                  # Python test client
├── rag_system_smart.py            # Original monolithic version (for reference)
├── README_DOCKER.md               # Detailed documentation
├── QUICK_START.md                 # Quick setup guide
├── Makefile                        # Convenience commands
│
└── services/
    ├── kubernetes_retriever/
    │   ├── Dockerfile
    │   ├── requirements.txt
    │   └── retriever_service.py    # BM25 retriever for K8s docs
    │
    ├── github_retriever/
    │   ├── Dockerfile
    │   ├── requirements.txt
    │   └── retriever_service.py    # BM25 retriever for GitHub docs
    │
    ├── llm_service/
    │   ├── Dockerfile
    │   ├── requirements.txt
    │   └── llm_service.py           # Flan-T5 answer generation
    │
    └── orchestrator/
        ├── Dockerfile
        ├── requirements.txt
        └── orchestrator_service.py  # Main coordinator
```

## Container Communication Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                          Client                                  │
│                   (curl, Python, Browser)                        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓ HTTP POST /answer
                    ┌────────────────────┐
                    │   Orchestrator     │
                    │   Container        │
                    │   Port: 5000       │
                    │   Network: rag     │
                    └────────┬───────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ↓                   ↓                   ↓
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   K8s Retriever │ │ GitHub Retriever│ │   LLM Service   │
│   Container     │ │   Container     │ │   Container     │
│   Port: 5001    │ │   Port: 5002    │ │   Port: 5003    │
│   Network: rag  │ │   Network: rag  │ │   Network: rag  │
└────────┬────────┘ └────────┬────────┘ └────────┬────────┘
         │                   │                   │
         ↓                   ↓                   ↓
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  Volume:        │ │  Volume:        │ │  Volume:        │
│  k8s-cache      │ │  github-cache   │ │  llm-models     │
│  (BM25 Index)   │ │  (BM25 Index)   │ │  (Flan-T5)      │
└─────────────────┘ └─────────────────┘ └─────────────────┘
         ↑                   ↑                   ↑
         │                   │                   │
┌─────────────────┐ ┌─────────────────┐         │
│  kubernetes_    │ │  github_docs.   │         │
│  docs.txt       │ │  txt            │         │
│  (Read-Only)    │ │  (Read-Only)    │         │
└─────────────────┘ └─────────────────┘         │
                                                 │
                                    (Downloads from Hugging Face
                                     on first run)
```

## Request Flow Example

### Query: "What is a Pod in Kubernetes?"

1. **Client → Orchestrator**
   ```
   POST http://localhost:5000/answer
   {
     "query": "What is a Pod?",
     "knowledge_base": "kubernetes",
     "top_k": 3
   }
   ```

2. **Orchestrator → Kubernetes Retriever**
   ```
   POST http://kubernetes-retriever:5001/retrieve
   {
     "query": "What is a Pod?",
     "top_k": 3
   }
   ```

3. **Kubernetes Retriever Response**
   ```json
   {
     "expanded_query": "What is a Pod pods containers cluster",
     "documents": [
       {"text": "A Pod is...", "score": 3.45},
       {"text": "Pods contain...", "score": 2.89},
       {"text": "Kubernetes Pod...", "score": 2.12}
     ]
   }
   ```

4. **Orchestrator → LLM Service**
   ```
   POST http://llm-service:5003/generate
   {
     "query": "What is a Pod?",
     "context_docs": ["A Pod is...", "Pods contain...", ...],
     "knowledge_base": "kubernetes"
   }
   ```

5. **LLM Service Response**
   ```json
   {
     "answer": "A Pod is the smallest deployable unit in Kubernetes..."
   }
   ```

6. **Orchestrator → Client**
   ```json
   {
     "knowledge_base": "kubernetes",
     "query": "What is a Pod?",
     "expanded_query": "What is a Pod pods containers cluster",
     "relevant_docs": [...],
     "answer": "A Pod is the smallest deployable unit..."
   }
   ```

## Network Configuration

### Bridge Network: `rag-network`
- All containers communicate through this internal network
- Containers can reach each other by service name
- External access only through exposed ports

### Service Names (Internal DNS)
- `kubernetes-retriever` → kubernetes-retriever:5001
- `github-retriever` → github-retriever:5002
- `llm-service` → llm-service:5003
- `orchestrator` → orchestrator:5000

### Exposed Ports (Host → Container)
- `5000:5000` → Orchestrator (Main API)
- `5001:5001` → Kubernetes Retriever (Optional direct access)
- `5002:5002` → GitHub Retriever (Optional direct access)
- `5003:5003` → LLM Service (Optional direct access)

## Volume Mappings

### Read-Only Document Mounts
```yaml
./kubernetes_docs.txt → /data/kubernetes_docs.txt:ro
./github_docs.txt → /data/github_docs.txt:ro
```

### Persistent Data Volumes
```yaml
kubernetes-cache → /cache (in kubernetes-retriever)
github-cache → /cache (in github-retriever)
llm-models → /models (in llm-service)
```

## Health Checks

Each service implements health checks:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:<port>/health"]
  interval: 30s
  timeout: 10s
  retries: 3
```

### Dependency Chain
```
orchestrator depends_on:
  - kubernetes-retriever (healthy)
  - github-retriever (healthy)
  - llm-service (healthy)
```

This ensures services start in correct order.

## Resource Requirements

### Minimum
- **CPU**: 2 cores
- **RAM**: 4GB
- **Disk**: 2GB (including models)

### Recommended
- **CPU**: 4 cores
- **RAM**: 8GB
- **Disk**: 5GB
- **Network**: Stable internet (first run)

### Per-Service Breakdown
| Service               | RAM    | CPU  | Disk    |
|-----------------------|--------|------|---------|
| Kubernetes Retriever  | 100MB  | 0.1  | 10MB    |
| GitHub Retriever      | 100MB  | 0.1  | 10MB    |
| LLM Service           | 2GB    | 1.0  | 500MB   |
| Orchestrator          | 50MB   | 0.1  | 10MB    |
| **Total**             | **2.5GB** | **1.3** | **530MB** |

## Security Considerations

### Current Setup (Development)
- ✅ Services isolated in containers
- ✅ Internal network communication
- ✅ Read-only document mounts
- ⚠️ No authentication
- ⚠️ No HTTPS
- ⚠️ All ports exposed

### Production Recommendations
1. **Add API Authentication**
   - JWT tokens
   - API keys
   
2. **Use HTTPS**
   - Reverse proxy (nginx)
   - SSL certificates
   
3. **Limit Port Exposure**
   - Only expose orchestrator (5000)
   - Keep other services internal
   
4. **Resource Limits**
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '1.0'
         memory: 2G
   ```

5. **Secrets Management**
   - Use Docker secrets
   - Environment variables
   
6. **Monitoring**
   - Prometheus metrics
   - Grafana dashboards
   - Log aggregation (ELK/Loki)

## Scaling Options

### Horizontal Scaling
```bash
# Scale retriever services
docker-compose up -d --scale kubernetes-retriever=3
docker-compose up -d --scale github-retriever=3
```

Then add load balancer (nginx/traefik).

### Vertical Scaling
```yaml
# In docker-compose.yml
llm-service:
  deploy:
    resources:
      limits:
        memory: 4G  # Increase memory
```

### GPU Acceleration (for LLM)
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

## Maintenance

### Update Documents
1. Edit `kubernetes_docs.txt` or `github_docs.txt`
2. Remove cache: `docker volume rm rag-system_kubernetes-cache`
3. Restart service: `docker-compose restart kubernetes-retriever`

### Update Code
1. Edit service code in `services/*/`
2. Rebuild: `docker-compose up -d --build <service-name>`

### Clear All Data
```bash
docker-compose down -v  # Removes containers, networks, and volumes
```

### Backup Volumes
```bash
# Backup model volume
docker run --rm -v rag-system_llm-models:/data -v $(pwd):/backup \
  alpine tar czf /backup/llm-models-backup.tar.gz -C /data .

# Restore
docker run --rm -v rag-system_llm-models:/data -v $(pwd):/backup \
  alpine tar xzf /backup/llm-models-backup.tar.gz -C /data
```

## Deployment Options

### Local Development
```bash
docker-compose up
```

### Production (Single Server)
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Kubernetes Deployment
Convert to Kubernetes manifests:
```bash
kompose convert -f docker-compose.yml
```

### Cloud Deployment
- **AWS**: ECS/Fargate
- **Azure**: Container Instances
- **GCP**: Cloud Run
- **Any**: Kubernetes (EKS/AKS/GKE)

## Monitoring Endpoints

All services expose:
- `GET /health` - Health check
- Returns service status and metadata

Example monitoring script:
```bash
#!/bin/bash
while true; do
  curl -s http://localhost:5000/health | jq .
  sleep 30
done
```
