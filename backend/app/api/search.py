from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document, DocumentVersion
from app.db.session import get_db
from app.ingestion.embedder import embed_query

router = APIRouter(tags=["search"])


class SearchHit(BaseModel):
    score: float          # similarity, higher is better (1.0 = identical)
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
    """Find the k chunks closest in meaning to the question.
    Only APPROVED versions are searched: drafts and superseded
    versions never appear."""
    query_vector = embed_query(q)
    # cosine distance: 0 = same meaning, larger = less related.
    distance = Chunk.embedding.cosine_distance(query_vector)
    rows = db.execute(
        select(Chunk, DocumentVersion, Document, distance.label("distance"))
        .join(DocumentVersion, Chunk.version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .where(DocumentVersion.status == "approved")
        .order_by(distance)
        .limit(k)
    ).all()
    return [
        SearchHit(
            score=round(1 - row.distance, 3),
            document_id=row.Document.id,
            version_id=row.DocumentVersion.id,
            title=row.Document.title,
            text=row.Chunk.content,
        )
        for row in rows
    ]




