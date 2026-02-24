# API Spec

Base URL: `http://localhost:8000`

## Endpoints
- `GET /health`
- `GET /config/meeting-types`
- `POST /meetings`
- `GET /meetings`
- `GET /meetings/{meeting_id}`
- `POST /meetings/{meeting_id}/audio`
- `POST /meetings/{meeting_id}/jobs/transcribe`
- `POST /meetings/{meeting_id}/jobs/summarize`
- `POST /meetings/{meeting_id}/jobs/full-pipeline`
- `GET /jobs/{job_id}`
- `GET /meetings/{meeting_id}/transcript`
- `GET /meetings/{meeting_id}/summary`

## Job Status
`PENDING | RUNNING | SUCCEEDED | FAILED | RETRYING`

## Meeting Types
- `GET /config/meeting-types`
  - response:
    - `default_type: string`
    - `items: { id: string, label: string }[]`

## Create Meeting
- `POST /meetings`
  - request fields:
    - `title: string` (required)
    - `meeting_type: string` (optional, default `general`)
    - `participants: string[]` (optional)
