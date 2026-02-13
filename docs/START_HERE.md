# 🎯 START HERE - Your 5-Minute Setup Guide

## What You Have Now

Your RAG system has been containerized into **4 microservices**:

```
📦 Kubernetes Retriever  → Returns top-k K8s documents
📦 GitHub Retriever      → Returns top-k GitHub documents  
📦 LLM Service          → Generates natural language answers
📦 Orchestrator         → Coordinates everything (main API)
```

All stored in persistent volumes so they start fast after the first run!

---

## 🚀 Step 1: Start the System (2 minutes)

Open PowerShell in this directory and run:

```powershell
docker-compose up --build
```

**What's happening:**
- ✅ Building 4 Docker images
- ✅ Downloading Flan-T5 model (~300MB, first time only)
- ✅ Building BM25 search indices
- ✅ Starting all services

**Wait for this message:**
```
orchestrator_1           | Orchestrator ready!
llm-service_1           | Flan-T5 LLM service ready!
kubernetes-retriever_1  | Kubernetes retriever service ready!
github-retriever_1      | GitHub retriever service ready!
```

⏱️ **First run**: 5-10 minutes  
⏱️ **Next runs**: 30-60 seconds (uses cached data!)

---

## ✅ Step 2: Verify It's Working (30 seconds)

### Quick Health Check

```powershell
curl http://localhost:5000/health
```

✅ Should see: `"status": "healthy"`

---

## 🎮 Step 3: Test It! (1 minute)

### Option A: Use the Test Client (Recommended)

```powershell
python test_client.py
```

This will:
- ✅ Check all services are healthy
- ✅ Run example queries
- ✅ Let you ask your own questions interactively

### Option B: Quick curl Test

```powershell
# Test Kubernetes docs
curl -X POST http://localhost:5000/answer -H "Content-Type: application/json" -d '{\"query\":\"What is a Pod?\",\"knowledge_base\":\"kubernetes\",\"top_k\":3}'

# Test GitHub docs
curl -X POST http://localhost:5000/answer -H "Content-Type: application/json" -d '{\"query\":\"What is a pull request?\",\"knowledge_base\":\"github\",\"top_k\":3}'
```

✅ You should get:
- Relevant documents with scores
- A generated answer from the LLM

---

## 🎓 Step 4: Understand What Just Happened

When you made a query:

1. **Your query** → Orchestrator (Port 5000)
2. **Orchestrator** → Kubernetes/GitHub Retriever (5001/5002)
   - Returns top-k most relevant documents using BM25
3. **Orchestrator** → LLM Service (5003)
   - Generates natural language answer from documents
4. **Result** back to you!

All in **2-10 seconds**! 🚀

---

## 📚 What to Do Next

### Want to Learn More?
1. **[QUICK_START.md](QUICK_START.md)** - Detailed setup guide
2. **[README.md](README.md)** - Main documentation
3. **[API_EXAMPLES.md](API_EXAMPLES.md)** - More API examples

### Want to Customize?
- **Add more documents**: Edit `kubernetes_docs.txt` or `github_docs.txt`
- **Use bigger model**: Edit `services/llm_service/llm_service.py`
- **Scale services**: `docker-compose up -d --scale kubernetes-retriever=3`

### Want to Use It?

**Python:**
```python
import requests

response = requests.post(
    "http://localhost:5000/answer",
    json={
        "query": "What is a Pod?",
        "knowledge_base": "kubernetes",
        "top_k": 3
    }
)
print(response.json()["answer"])
```

**curl:**
```bash
curl -X POST http://localhost:5000/answer \
  -H "Content-Type: application/json" \
  -d '{"query":"Your question","knowledge_base":"kubernetes","top_k":3}'
```

---

## 🛠️ Useful Commands

```powershell
# Start services (background)
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Restart after code changes
docker-compose up -d --build orchestrator

# Check what's running
docker-compose ps
```

---

## ❓ Common Questions

### "Why is it slow the first time?"
The LLM model is loading into memory. First query takes 10-30s, then it's cached and fast (2-5s).

### "Can I stop and restart without re-downloading?"
Yes! Everything is cached in Docker volumes. Stop with `docker-compose down`, start with `docker-compose up`.

### "How do I add my own documents?"
1. Edit `kubernetes_docs.txt` (one document per line)
2. Delete cache: `docker volume rm rag-system_kubernetes-cache`
3. Restart: `docker-compose restart kubernetes-retriever`

### "How much does this cost to run?"
Nothing! It runs locally on your machine. No API calls, no cloud costs.

### "Can I deploy this to production?"
Yes! See [ARCHITECTURE.md](ARCHITECTURE.md) for production deployment guide.

---

## 🎉 You're Done!

Your containerized RAG system is running! Here's what you achieved:

✅ Microservices architecture  
✅ BM25 document retrieval  
✅ AI-powered answer generation  
✅ Persistent caching  
✅ Health monitoring  
✅ Auto-restart on failure  
✅ Scalable and production-ready  

**Now go ask it some questions!** 🚀

```powershell
python test_client.py
```

---

## 🆘 Need Help?

**Services won't start?**
```powershell
docker-compose logs -f
```

**Out of memory?**
- Docker Desktop → Settings → Resources → Memory (increase to 8GB)

**Port already in use?**
- Edit `docker-compose.yml` and change port numbers

**Still stuck?**
- Check [QUICK_START.md](QUICK_START.md) for detailed troubleshooting

---

**Happy querying! 🎊**
