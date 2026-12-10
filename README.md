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
## Features
- Real-time speech-to-text for Hindi, English and mixed (Hinglish) speech
- Open-source Whisper model (faster-whisper), no paid API
- Live transcription over WebSocket
- Transcript history with create, read, update and delete (CRUD)
- PostgreSQL storage in production, SQLite for local development

## Limitations
- Transcription is chunk-based (about 2.5 seconds per chunk), so text appears with a short delay
- Words at chunk boundaries can occasionally be cut
- Accuracy depends on the Whisper model size (tiny / base / small)

- ## Deployment on Render
1. Create a PostgreSQL database on Render and copy its Internal Database URL.
2. Create a new Web Service from this repository and select Docker as the runtime.
3. Add the environment variables `DATABASE_URL` and `WHISPER_MODEL` (see `.env.example`).
4. Deploy. The app is served over HTTPS, which the browser needs for microphone access.

## Architecture
Browser microphone -> 2.5s audio chunks -> WebSocket (/ws/transcribe) -> faster-whisper -> text sent back live -> Save -> REST API (/api/transcripts) -> PostgreSQL

## How to use
1. Choose a language (Auto-detect, Hindi/Hinglish or English).
2. Click Start and allow microphone access.
3. Speak; the text appears live on the screen.
4. Click Stop, then Save transcript to store it in the history.
5. Edit or delete saved transcripts from the History section.

