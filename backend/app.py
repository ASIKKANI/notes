# backend/app.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from sqlalchemy import create_engine, Column, Integer, String, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware

# DB
engine = create_engine("sqlite:///./notes.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class NoteDB(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text)
    sentiment = Column(String(20))
    score = Column(Float)
    created_at = Column(String(50))

Base.metadata.create_all(bind=engine)

# App
app = FastAPI()

# Allow all origins for dev (change in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

analyzer = SentimentIntensityAnalyzer()

class NoteIn(BaseModel):
    text: str

class NoteOut(BaseModel):
    id: int
    text: str
    sentiment: str
    score: float
    created_at: str

@app.get("/notes", response_model=List[NoteOut])
def get_notes():
    db = SessionLocal()
    notes = db.query(NoteDB).order_by(NoteDB.id.desc()).all()
    db.close()
    return [NoteOut(id=n.id, text=n.text, sentiment=n.sentiment, score=n.score, created_at=n.created_at) for n in notes]

@app.post("/notes", response_model=NoteOut)
def create_note(note: NoteIn):
    s = analyzer.polarity_scores(note.text)
    score = s["compound"]
    sentiment = "positive" if score >= 0.05 else "negative" if score <= -0.05 else "neutral"
    db = SessionLocal()
    db_note = NoteDB(text=note.text, sentiment=sentiment, score=score, created_at=str(datetime.utcnow()))
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    db.close()
    return NoteOut(id=db_note.id, text=db_note.text, sentiment=db_note.sentiment, score=db_note.score, created_at=db_note.created_at)

# alias for older frontend code that used "/add"
@app.post("/add", response_model=NoteOut)
def add_alias(note: NoteIn):
    return create_note(note)
