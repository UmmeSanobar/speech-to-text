# Real-time Speech to Text (Hindi + English)

FastAPI + faster-whisper (open-source Whisper) + PostgreSQL/SQLite + vanilla JS.

## Run locally
    pip install -r requirements.txt
    uvicorn main:app --reload      # http://localhost:8000
Uses SQLite by default; set `DATABASE_URL=postgresql://user:pass@host/db` for PostgreSQL.
`WHISPER_MODEL` = tiny | base | small (default) | medium.

## How it works
Browser records 4-second audio slices -> WebSocket `/ws/transcribe` -> Whisper -> text streamed back live.
"Save" stores the transcript in the DB; the dashboard supports full CRUD via `/api/transcripts`.

## Deploy (Render / Railway / Fly)
Deploy the Dockerfile, add a managed PostgreSQL, set `DATABASE_URL`. Use >=2GB RAM for `small` (or `WHISPER_MODEL=base` on free tiers).
