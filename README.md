# 🚀 Containerized RAG System

A production-ready, microservices-based RAG (Retrieval-Augmented Generation) pipeline with separate Docker containers for document retrieval (BM25) and LLM-based answer generation (Flan-T5).

## ✨ Features

- 🐳 **Fully Containerized** - 4 microservices in Docker containers
- 🔍 **BM25 Document Retrieval** - Fast, efficient keyword-based search
- 🤖 **AI-Powered Answers** - Flan-T5 language model for natural responses
- 📚 **Dual Knowledge Bases** - Separate indices for Kubernetes & GitHub docs
- 💾 **Persistent Caching** - BM25 indices and models cached in volumes
- 🔄 **Auto-Scaling Ready** - Scale services independently
- ❤️ **Health Monitoring** - Built-in health checks and auto-restart
- 🛡️ **Fault Isolation** - One service failure doesn't crash others

## 📋 Quick Start

### Prerequisites
- Docker Desktop installed and running
- 4GB+ RAM available
- Internet connection (first run only)

### 1. Clone or navigate to the project
```bash
cd "RAG System"
```

### 2. Start all services
```bash
docker-compose up --build
```

**First run takes 5-10 minutes** (downloading Flan-T5 model ~300MB). Subsequent starts: 30-60 seconds.

### 3. Check health
```bash
curl http://localhost:5000/health
```

### 4. Query the system
```bash
# Kubernetes query
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query": "What is a Pod?", "knowledge_base": "kubernetes", "top_k": 3}'

# GitHub query
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query": "What is a pull request?", "knowledge_base": "github", "top_k": 3}'
```

### 5. Run interactive test
```bash
python test_client.py
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────┐
│        Orchestrator (Main API)              │
│            Port 5000                        │
└────┬───────────────────┬────────────────────┘
     │                   │                │
     ↓                   ↓                ↓
┌─────────┐      ┌──────────┐     ┌──────────┐
│   K8s   │      │  GitHub  │     │   LLM    │
│Retriever│      │ Retriever│     │ Service  │
│  :5001  │      │   :5002  │     │  :5003   │
│  BM25   │      │   BM25   │     │ Flan-T5  │
└─────────┘      └──────────┘     └──────────┘
     │                │                 │
[K8s Cache]    [GitHub Cache]    [Model Cache]
```

**4 Microservices:**
1. **Orchestrator** - Coordinates all services, main API endpoint
2. **Kubernetes Retriever** - BM25 search for K8s docs
3. **GitHub Retriever** - BM25 search for GitHub docs  
4. **LLM Service** - Flan-T5 answer generation

**3 Persistent Volumes:**
- `kubernetes-cache` - BM25 index for K8s docs
- `github-cache` - BM25 index for GitHub docs
- `llm-models` - Flan-T5 model weights (~300MB)

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [QUICK_START.md](docs/QUICK_START.md) | Step-by-step setup guide |
| [README_DOCKER.md](docs/README_DOCKER.md) | Comprehensive Docker documentation |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Detailed architecture and design |
| [API_EXAMPLES.md](docs/API_EXAMPLES.md) | API usage examples (curl, Python, JS) |
| [PROJECT_SUMMARY.md](docs/PROJECT_SUMMARY.md) | Complete project overview |
| [VISUAL_GUIDE.md](docs/VISUAL_GUIDE.md) | Visual diagrams and flows |

## 🔌 API Endpoints

### Main API (Port 5000)

#### POST /answer
Complete RAG pipeline - retrieve documents and generate answer

```bash
POST http://localhost:5000/answer
Content-Type: application/json

{
  "query": "What is a Pod?",
  "knowledge_base": "kubernetes",  // or "github"
  "top_k": 5,
  "generate_answer": true
}
```

**Response:**
```json
{
  "knowledge_base": "kubernetes",
  "query": "What is a Pod?",
  "expanded_query": "What is a Pod pods containers cluster",
  "relevant_docs": [
    {"text": "...", "score": 3.45},
    ...
  ],
  "answer": "A Pod is the smallest deployable unit..."
}
```

#### POST /retrieve  
Retrieve documents only (no LLM generation)

#### GET /health
Check system health

### Individual Services

- **Kubernetes Retriever**: `http://localhost:5001`
- **GitHub Retriever**: `http://localhost:5002`
- **LLM Service**: `http://localhost:5003`

Each exposes `/retrieve` or `/generate` and `/health` endpoints.

## 🛠️ Common Commands

```bash
# Start services (detached)
docker-compose up -d

# View logs
docker-compose logs -f

# Check status
docker-compose ps

# Stop services
docker-compose down

# Restart a service
docker-compose restart orchestrator

# Rebuild after code changes
docker-compose up -d --build orchestrator

# Clean everything (including volumes)
docker-compose down -v
```

Or use the Makefile:
```bash
make up      # Start services
make down    # Stop services
make logs    # View logs
make health  # Check health
make test    # Run test client
```

## 🧪 Testing

### Python Test Client
```bash
python test_client.py
```

### Manual Testing
```bash
# Health check
curl http://localhost:5000/health

# Kubernetes query
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query":"What is a DaemonSet?","knowledge_base":"kubernetes","top_k":3}'

# GitHub query  
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query":"How to fork a repo?","knowledge_base":"github","top_k":3}'
```

## 📊 Performance

| Metric | Value |
|--------|-------|
| First startup | 5-10 minutes |
| Subsequent startups | 30-60 seconds |
| Document retrieval | 50-200ms |
| LLM generation | 2-10 seconds |
| End-to-end latency | 2-10 seconds |
| RAM usage | ~2.5GB total |
| CPU usage | ~1-2 cores |
| Disk usage | ~500MB |

## 🔧 Customization

### Add More Documents
1. Edit `kubernetes_docs.txt` or `github_docs.txt`
2. Remove cache: `docker volume rm rag-system_kubernetes-cache`
3. Restart: `docker-compose restart kubernetes-retriever`

### Use a Larger Model
Edit `services/llm_service/llm_service.py`:
```python
model_name = "google/flan-t5-base"  # ~850MB, better quality
```
Then: `docker-compose up -d --build llm-service`

### Scale Services
```bash
docker-compose up -d --scale kubernetes-retriever=3
```

### Enable GPU (for faster LLM)
Uncomment GPU section in `docker-compose.yml` (requires nvidia-docker)

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Services won't start | `docker-compose logs -f` to check errors |
| Out of memory | Increase Docker memory limit (Settings → Resources) |
| Port already in use | Change ports in `docker-compose.yml` |
| Slow first query | Normal! LLM loads into memory (10-30s) |
| Connection refused | Wait 1-2 minutes for services to fully start |

## 📦 Project Structure

```
RAG System/
├── docker-compose.yml          # Main orchestration file
├── kubernetes_docs.txt         # K8s documentation
├── github_docs.txt             # GitHub documentation
├── test_client.py              # Python test client
├── Makefile                    # Convenience commands
│
├── Documentation/
│   ├── QUICK_START.md
│   ├── README_DOCKER.md
│   ├── ARCHITECTURE.md
│   └── API_EXAMPLES.md
│
└── services/
    ├── kubernetes_retriever/   # BM25 retriever for K8s
    ├── github_retriever/       # BM25 retriever for GitHub
    ├── llm_service/            # Flan-T5 answer generator
    └── orchestrator/           # Main coordinator
```

## 🚀 Deployment

### Local Development
```bash
docker-compose up
```

### Production
- Use environment variables for configuration
- Add authentication and HTTPS
- Set resource limits
- Add monitoring (Prometheus/Grafana)
- Use reverse proxy (nginx/traefik)

See [ARCHITECTURE.md](ARCHITECTURE.md) for production deployment guide.

## 🤝 Contributing

1. Make changes to service code
2. Rebuild: `docker-compose up -d --build <service>`
3. Test: `python test_client.py`
4. Check logs: `docker-compose logs -f <service>`

## 📝 License

MIT

## 🙏 Acknowledgments

- **BM25 Algorithm** - For efficient document retrieval
- **Flan-T5** (Google) - For answer generation
- **Docker** - For containerization
- **Flask** - For REST APIs

## 📞 Support

- Check [docs/QUICK_START.md](docs/QUICK_START.md) for setup help
- See [docs/API_EXAMPLES.md](docs/API_EXAMPLES.md) for usage examples
- Review [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for technical details
- View logs: `docker-compose logs -f`

---

**Built with ❤️ for production-ready RAG systems**

