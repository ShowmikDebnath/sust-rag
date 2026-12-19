from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.retrieval.vector import search_chunks

router = APIRouter(tags=["search"])


class SearchHit(BaseModel):
    score: float
    document_id: int
    version_id: int
    title: str
    text: str


@router.get("/search", response_model=list[SearchHit])
def search(
    q: str = Query(min_length=2),
    k: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Debug endpoint: show the raw closest chunks for a question."""
    return [
        SearchHit(score=h.score, document_id=h.document_id,
                  version_id=h.version_id, title=h.title, text=h.text)
        for h in search_chunks(db, q, k)
    ]


