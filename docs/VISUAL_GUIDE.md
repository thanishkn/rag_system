# Visual System Overview

## Container Architecture

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                        Docker Host Machine                        ┃
┃                                                                    ┃
┃  ┌────────────────────────────────────────────────────────────┐  ┃
┃  │              Bridge Network: rag-network                   │  ┃
┃  │                                                            │  ┃
┃  │  ┌────────────────────────────────────────────────────┐   │  ┃
┃  │  │  Container: orchestrator                           │   │  ┃
┃  │  │  ┌──────────────────────────────────────────────┐  │   │  ┃
┃  │  │  │  Flask App (Port 5000)                      │  │   │  ┃
┃  │  │  │  - Routes requests                           │  │   │  ┃
┃  │  │  │  - Monitors health                           │  │   │  ┃
┃  │  │  │  - Coordinates services                      │  │   │  ┃
┃  │  │  └──────────────────────────────────────────────┘  │   │  ┃
┃  │  └─────────────────┬──────────────┬───────────────────┘   │  ┃
┃  │                    │              │                        │  ┃
┃  │         ┌──────────┴──────┐  ┌───┴──────────┐            │  ┃
┃  │         │                 │  │              │             │  ┃
┃  │  ┌──────▼────────┐  ┌────▼──────┐  ┌───────▼────────┐   │  ┃
┃  │  │   Container:  │  │ Container:│  │   Container:   │   │  ┃
┃  │  │ k8s-retriever │  │ gh-retr.  │  │   llm-service  │   │  ┃
┃  │  │               │  │           │  │                │   │  ┃
┃  │  │ ┌───────────┐ │  │┌─────────┐│  │ ┌────────────┐ │   │  ┃
┃  │  │ │Flask:5001 │ │  ││Flask:   ││  │ │Flask:5003  │ │   │  ┃
┃  │  │ │BM25 Index │ │  ││5002     ││  │ │Flan-T5     │ │   │  ┃
┃  │  │ │K8s Docs   │ │  ││BM25 Idx ││  │ │LLM Model   │ │   │  ┃
┃  │  │ │           │ │  ││GH Docs  ││  │ │            │ │   │  ┃
┃  │  │ └─────┬─────┘ │  │└────┬────┘│  │ └─────┬──────┘ │   │  ┃
┃  │  └───────┼───────┘  └─────┼─────┘  └───────┼────────┘   │  ┃
┃  │          │                 │                │            │  ┃
┃  └──────────┼─────────────────┼────────────────┼────────────┘  ┃
┃             │                 │                │               ┃
┃  ┌──────────▼─────────────────▼────────────────▼───────────┐  ┃
┃  │               Named Volumes (Persistent)                 │  ┃
┃  │  ┌────────────────┐ ┌────────────┐ ┌──────────────────┐ │  ┃
┃  │  │kubernetes-cache│ │github-cache│ │  llm-models      │ │  ┃
┃  │  │  (BM25 Index)  │ │(BM25 Index)│ │  (Flan-T5 ~300MB)│ │  ┃
┃  │  └────────────────┘ └────────────┘ └──────────────────┘ │  ┃
┃  └──────────────────────────────────────────────────────────┘  ┃
┃                                                                 ┃
┃  ┌──────────────────────────────────────────────────────────┐  ┃
┃  │              Read-Only File Mounts                        │  ┃
┃  │  ./kubernetes_docs.txt → /data/kubernetes_docs.txt:ro    │  ┃
┃  │  ./github_docs.txt → /data/github_docs.txt:ro            │  ┃
┃  └──────────────────────────────────────────────────────────┘  ┃
┃                                                                 ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

                          ▲                ▲
                          │                │
                    ┌─────┴────────────────┴─────┐
                    │   Exposed Ports (Host)     │
                    │   5000, 5001, 5002, 5003   │
                    └────────────┬───────────────┘
                                 │
                          ┌──────▼────────┐
                          │    Clients    │
                          │ curl/Python/  │
                          │  Browser/etc  │
                          └───────────────┘
```

## Request Flow Diagram

```
┌──────────┐
│  Client  │
│  (User)  │
└─────┬────┘
      │ 1. POST /answer
      │    {"query": "What is a Pod?", "knowledge_base": "kubernetes"}
      ▼
┌─────────────────┐
│  Orchestrator   │
│   Port 5000     │
└────┬──────┬─────┘
     │      │
     │ 2.   │ 3.
     │      │
     ▼      ▼
┌────────┐ ┌────────┐
│  K8s   │ │  LLM   │
│Retriev.│ │Service │
│  5001  │ │  5003  │
└───┬────┘ └───┬────┘
    │          │
    │ Returns: │ Returns:
    │ Top-K    │ Generated
    │ Docs +   │ Answer
    │ Scores   │
    │          │
    └────┬─────┘
         │
         ▼
    ┌─────────────────┐
    │  Orchestrator   │
    │  Combines       │
    │  Results        │
    └────────┬────────┘
             │
             │ 4. Response
             │    {
             │      "relevant_docs": [...],
             │      "answer": "A Pod is..."
             │    }
             ▼
        ┌──────────┐
        │  Client  │
        └──────────┘
```

## Detailed Request Timeline

```
Time  │ Component          │ Action
──────┼────────────────────┼──────────────────────────────────────
0ms   │ Client             │ Send POST /answer request
      │                    │
10ms  │ Orchestrator       │ Receive request
      │                    │ Parse JSON
      │                    │ Validate parameters
      │                    │
15ms  │ Orchestrator       │ Route to Kubernetes Retriever
      │ → K8s Retriever    │ POST /retrieve
      │                    │
20ms  │ K8s Retriever      │ Expand query with synonyms
      │                    │ "Pod" → "Pod pods containers cluster"
      │                    │
25ms  │ K8s Retriever      │ Load BM25 index from cache
      │                    │
30ms  │ K8s Retriever      │ Calculate BM25 scores
      │                    │ Rank documents
      │                    │
150ms │ K8s Retriever      │ Return top-3 documents
      │ → Orchestrator     │ {"documents": [...]}
      │                    │
160ms │ Orchestrator       │ Extract document texts
      │                    │ Prepare context
      │                    │
170ms │ Orchestrator       │ Route to LLM Service
      │ → LLM Service      │ POST /generate
      │                    │
200ms │ LLM Service        │ Build prompt
      │                    │ "Based on docs: ... Question: ..."
      │                    │
250ms │ LLM Service        │ Load Flan-T5 model (if not in memory)
      │                    │
500ms │ LLM Service        │ Tokenize prompt
      │                    │
550ms │ LLM Service        │ Run inference (generate tokens)
      │                    │ ████████████████ (2-5 seconds)
      │                    │
5s    │ LLM Service        │ Decode generated tokens
      │                    │ "A Pod is the smallest..."
      │                    │
5.1s  │ LLM Service        │ Return answer
      │ → Orchestrator     │ {"answer": "..."}
      │                    │
5.12s │ Orchestrator       │ Combine results
      │                    │ Build final response
      │                    │
5.15s │ Orchestrator       │ Return to client
      │ → Client           │ {"relevant_docs": [...], "answer": "..."}
      │                    │
5.15s │ Client             │ Display results
```

## Service Dependencies

```
orchestrator (depends_on)
    │
    ├─→ kubernetes-retriever (condition: service_healthy)
    │       │
    │       └─→ kubernetes_docs.txt (read-only mount)
    │       └─→ kubernetes-cache volume
    │
    ├─→ github-retriever (condition: service_healthy)
    │       │
    │       └─→ github_docs.txt (read-only mount)
    │       └─→ github-cache volume
    │
    └─→ llm-service (condition: service_healthy)
            │
            └─→ llm-models volume
```

## Health Check Flow

```
Every 30 seconds:

┌─────────────────┐
│  Docker Daemon  │
└────────┬────────┘
         │
         ├─→ curl kubernetes-retriever:5001/health
         │   ✓ 200 OK → HEALTHY
         │
         ├─→ curl github-retriever:5002/health
         │   ✓ 200 OK → HEALTHY
         │
         ├─→ curl llm-service:5003/health
         │   ✓ 200 OK → HEALTHY (slower, model loading)
         │
         └─→ curl orchestrator:5000/health
             ✓ 200 OK → HEALTHY (checks all downstream)

If 3 consecutive failures → UNHEALTHY → RESTART container
```

## Data Persistence Flow

```
First Run:
─────────
1. Container starts
2. Checks for cached data in volume
3. Not found → Build from scratch
4. Save to volume

kubernetes-retriever:
  Load kubernetes_docs.txt → Tokenize → Build BM25 → Save to /cache

github-retriever:
  Load github_docs.txt → Tokenize → Build BM25 → Save to /cache

llm-service:
  Download Flan-T5 from Hugging Face → Save to /models


Subsequent Runs:
────────────────
1. Container starts
2. Checks for cached data in volume
3. Found! → Load from cache
4. Ready in seconds

kubernetes-retriever:
  Load BM25 index from /cache → READY

github-retriever:
  Load BM25 index from /cache → READY

llm-service:
  Load Flan-T5 from /models → READY
```

## Scaling Visualization

### Single Instance (Default)
```
Client → Orchestrator → Kubernetes Retriever (1x)
                     → GitHub Retriever (1x)
                     → LLM Service (1x)
```

### Scaled Retrievers
```
Client → Orchestrator → ┌─ Kubernetes Retriever #1
                        ├─ Kubernetes Retriever #2
                        └─ Kubernetes Retriever #3
                        
                        ┌─ GitHub Retriever #1
                        ├─ GitHub Retriever #2
                        └─ GitHub Retriever #3
                        
                        → LLM Service (1x) [bottleneck]
```

### With Load Balancer
```
                    ┌─→ Kubernetes Retriever #1
                    │
Client → nginx LB ──┼─→ Kubernetes Retriever #2
                    │
                    └─→ Kubernetes Retriever #3
```

## Resource Distribution

```
┌─────────────────────────────────────────────────────────┐
│                    Total: 2.5GB RAM                     │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │   K8s    │  │  GitHub  │  │    LLM Service       │  │
│  │ Retr.    │  │  Retr.   │  │                      │  │
│  │ 100MB    │  │  100MB   │  │      2GB             │  │
│  │          │  │          │  │   (Model weights)    │  │
│  └──────────┘  └──────────┘  └──────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │          Orchestrator - 50MB                     │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │          Docker Overhead - 250MB                 │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Development Workflow

```
1. Code Change
   └─→ Edit service file (e.g., orchestrator_service.py)

2. Rebuild
   └─→ docker-compose up -d --build orchestrator

3. Test
   └─→ curl http://localhost:5000/health
   └─→ python test_client.py

4. View Logs
   └─→ docker-compose logs -f orchestrator

5. Iterate
   └─→ Repeat steps 1-4

6. Commit
   └─→ git add . && git commit -m "Update orchestrator"
```

## Deployment Stages

```
Development          Production
─────────────        ─────────────
docker-compose  →    Kubernetes
  ↓                    ↓
Single Machine       Multi-Node Cluster
  ↓                    ↓
Manual Start         Auto-Scaling
  ↓                    ↓
Local Storage        Cloud Storage (EBS/PD)
  ↓                    ↓
No Load Balancer     Ingress/Load Balancer
  ↓                    ↓
No Monitoring        Prometheus/Grafana
```

This visual guide helps understand how all components interact! 🎨
