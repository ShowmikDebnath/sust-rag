import groq
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.generation.answer import answer_question
from app.schemas.ask import AskRequest, AskResponse

router = APIRouter(tags=["ask"])


@router.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, db: Session = Depends(get_db)):
    """Answer a question from the approved notices, with sources."""
    try:
        return answer_question(db, body.question)
    except groq.APIError as error:
        # Rate limit, bad key, model unavailable, and so on.
        raise HTTPException(502, f"The language model service failed: {error}")
