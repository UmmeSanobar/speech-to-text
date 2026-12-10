import os, tempfile
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# ---------- Database (PostgreSQL in prod, SQLite fallback locally) ----------
DB_URL = os.getenv("DATABASE_URL", "sqlite:///./transcripts.db").replace("postgres://", "postgresql://", 1)
engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {})
Session = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()

class Transcript(Base):
    __tablename__ = "transcripts"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), default="Untitled")
    text = Column(Text, nullable=False)
    language = Column(String(20), default="auto")
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()

class TranscriptIn(BaseModel):
    title: str = "Untitled"
    text: str
    language: str = "auto"

def to_dict(t):
    return {"id": t.id, "title": t.title, "text": t.text, "language": t.language,
            "created_at": t.created_at.isoformat()}

# ---------- Speech to text: open-source Whisper (faster-whisper) ----------
_model = None

def get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(os.getenv("WHISPER_MODEL", "base"), device="cpu",
                              compute_type="int8", cpu_threads=os.cpu_count() or 4)
    return _model

def transcribe(path: str, lang: str) -> str:
    segs, _ = get_model().transcribe(
        path, language=None if lang == "auto" else lang,
        vad_filter=True, beam_size=1, best_of=1, temperature=0,
        without_timestamps=True, condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs).strip()

# ---------- App ----------
app = FastAPI(title="Speech to Text")

@app.on_event("startup")
def preload():
    get_model()  # load the model once at startup so the first chunk is fast

@app.websocket("/ws/transcribe")
async def ws_transcribe(ws: WebSocket, lang: str = "auto"):
    await ws.accept()
    try:
        while True:
            audio = await ws.receive_bytes()  # one self-contained webm/ogg chunk
            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as f:
                f.write(audio)
            try:
                text = await run_in_threadpool(transcribe, f.name, lang)
                await ws.send_json({"text": text})
            except Exception as e:
                print("transcribe error:", repr(e), flush=True)
                await ws.send_json({"text": ""})
            finally:
                os.unlink(f.name)
    except WebSocketDisconnect:
        pass

@app.get("/api/transcripts")
def list_all(db=Depends(get_db)):
    return [to_dict(t) for t in db.query(Transcript).order_by(Transcript.created_at.desc())]

@app.post("/api/transcripts", status_code=201)
def create(body: TranscriptIn, db=Depends(get_db)):
    t = Transcript(**body.model_dump())
    db.add(t); db.commit(); db.refresh(t)
    return to_dict(t)

@app.put("/api/transcripts/{tid}")
def update(tid: int, body: TranscriptIn, db=Depends(get_db)):
    t = db.get(Transcript, tid)
    if not t: raise HTTPException(404, "Not found")
    t.title, t.text, t.language = body.title, body.text, body.language
    db.commit(); db.refresh(t)
    return to_dict(t)

@app.delete("/api/transcripts/{tid}", status_code=204)
def delete(tid: int, db=Depends(get_db)):
    t = db.get(Transcript, tid)
    if not t: raise HTTPException(404, "Not found")
    db.delete(t); db.commit()

@app.get("/")
def index():
    return FileResponse("static/index.html")

@app.get("/health")
def health():
    return {"status": "ok"}
app.mount("/static", StaticFiles(directory="static"), name="static")
