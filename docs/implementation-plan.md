# Implementation Plan (Approved and Executed)

## Product Goal
Build an agent application that manages meeting recordings, transcribes audio with configurable ASR providers, and generates standardized meeting summaries with configurable LLM providers.

## Finalized Decisions
- Monorepo structure.
- Frontend: React + Ant Design.
- Backend: Python + FastAPI.
- Agent orchestration: LangGraph/LangChain.
- Provider strategy: unified abstraction for remote and local models.
- Storage v1: local file-first.
- Auth v1: single-user, no login.
- Summary mode v1: fixed standard template.
- ASR features v1: timestamps + speaker fields.
- Job execution v1: asynchronous background jobs.
- Local compatibility target: Whisper/FunASR + Ollama.

## Architecture
- `apps/web`: meeting management UI.
- `apps/api`: API, providers, workflow, storage, and jobs.
- `packages/shared-schemas`: JSON schema for summary output.
- `packages/prompt-templates`: standard summary prompt.
- `data`: local persisted meeting artifacts.

## Delivery Scope (Implemented)
1. Meeting CRUD basics and list/detail pages.
2. Audio upload API and UI.
3. ASR provider abstraction with remote/local adapter slots.
4. LLM provider abstraction with remote/Ollama adapters.
5. LangGraph pipeline for full flow: transcribe -> summarize.
6. Async job endpoints and status polling.
7. Transcript + summary retrieval and rendering.
8. Environment template and project docs.

## Next Iteration Suggestions
- Replace in-process job runner with Redis + RQ/Celery.
- Add real Whisper/FunASR inference implementation.
- Add model output strict validation + retry policies.
- Migrate metadata to PostgreSQL and binary to object storage.
- Introduce auth and multi-tenant isolation.