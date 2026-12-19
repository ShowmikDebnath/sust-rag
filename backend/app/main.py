from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.api import documents

from app.core.config import settings
from app.db.session import get_db
from app.api import search
from app.api import ask

app = FastAPI(title="SUST-RAG")

app.include_router(documents.router)
app.include_router(search.router)
app.include_router(ask.router)

app.add_middleware(
    CORSMiddleware,
    # localhost and 127.0.0.1 count as different origins for browsers.
    allow_origins=[
        settings.frontend_origin,
        settings.frontend_origin.replace("localhost", "127.0.0.1"),
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    has_vector = (
        db.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        ).first()
        is not None
    )
    return {"database": "ok", "pgvector": has_vector}

