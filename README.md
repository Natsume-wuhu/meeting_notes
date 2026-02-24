# Meeting Notes Agent

Monorepo for an automated meeting minute agent.

## Stack
- Frontend: React + Vite + Ant Design
- Backend: FastAPI (Python)
- Agent Orchestration: LangChain + LangGraph
- Storage (v1): local files under `data/`
- Model providers: remote API + local-compatible adapters

## LangChain / LangGraph Version
- `langchain==1.2.0`
- `langgraph==1.0.8`
- LangChain docs: https://docs.langchain.com/oss/python/langchain/overview

## Structure
- `apps/web`: frontend
- `apps/api`: backend
- `packages/shared-schemas`: shared JSON schemas
- `packages/prompt-templates`: summary prompt templates
- `docs`: architecture and API docs
- `ops/env/.env.example`: runtime env template

## Quick Start

### 1) API
```bash
cd apps/api
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
copy ..\\..\\ops\\env\\.env.example .env
uvicorn app.main:app --reload --port 8000
```

### 2) Web
```bash
cd apps/web
npm install
npm run dev
```

Open `http://localhost:5173`.

## Notes
- If remote provider URLs are empty, backend returns placeholder ASR/summary output for integration testing.
- Full local ASR implementation for Whisper/FunASR can be plugged into `LocalWhisperASRProvider`.
- Project planning document: `docs/project-plan.md`.