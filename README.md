# OpsPilot AI — Multi-Agent ITSM Operations Platform

A local-first, cost-effective enterprise IT Service Management (ITSM) platform built with **LangGraph**, **Ollama (`qwen2.5:7b`)**, **FastAPI**, **ChromaDB**, **MCP Python SDK**, and **React + Vite**.

## Key Capabilities

* **Intelligent Ticket Triage:** 3-agent LangGraph pipeline (`Classifier` → `Knowledge RAG` → `Synthesizer`) over ChromaDB policy documents returning structured routing, SLA targets, and actionable resolution steps.
* **Change Management & RFC Approval (HITL):** Evaluates CMDB dependencies, drafts a complete RFC with testing and rollback plans, and pauses at a LangGraph `MemorySaver` checkpoint for human-in-the-loop (CAB) approval/rejection.
* **Deterministic Incident Analytics (MCP Server):** Computes exact SLA violation rates, average/median resolution times, and bottleneck assignment groups using Pandas over **24,918 unique incidents** (no LLM hallucination), exposed via both FastAPI and an **MCP Server**.

## Benchmark: Multi-Agent vs. Single-Agent Baseline

Evaluated on **30 real Zenodo IT support tickets** running locally on `qwen2.5:7b`:

| Metric | Single-Agent Baseline | Multi-Agent LangGraph | Delta |
| :--- | :---: | :---: | :---: |
| **Accuracy** | 33.33% | **46.67%** | **+13.34%** |
| **Macro Precision** | 45.71% | **45.92%** | +0.21% |
| **Macro Recall** | 46.67% | **51.22%** | **+4.55%** |
| **Macro F1** | 35.58% | **40.91%** | **+5.33%** |
| **RAG SLA Grounded Rate** | N/A | **100.0%** | — |
| **Avg Latency (CPU)** | **2.89s** | 47.97s | +45.08s |

## Tech Stack

* **Orchestration:** LangGraph (stateful graphs, conditional routing, HITL checkpointing)
* **LLM (Local):** Ollama (`qwen2.5:7b`)
* **RAG / Vector Store:** ChromaDB + HuggingFace Embeddings
* **Backend & Protocol:** FastAPI + MCP Python SDK (`backend/app/mcp/server.py`)
* **Analytics:** Pandas (deterministic KPIs over UCI Incident Event Log)
* **Frontend:** React + Vite + Lucide Icons

## Quickstart

### 1. Start Ollama

Ensure Ollama is running locally with `qwen2.5:7b` pulled:

```bash
ollama pull qwen2.5:7b
ollama serve
```

### 2. Start Backend API (FastAPI)

From the project root (with `.venv` activated):

Bash

```shell
uvicorn backend.app.main:app --port 8000
```

Interactive API docs: `http://127.0.0.1:8000/docs`

### 3. Start Frontend Dashboard (React + Vite)

Bash

```shell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.