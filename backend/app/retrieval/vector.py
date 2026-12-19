"""Vector search over approved chunks. Shared by /search and /ask."""
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document, DocumentVersion
from app.ingestion.embedder import embed_query


@dataclass
class Hit:
    """One search result: a chunk plus where it came from."""
    score: float            # cosine similarity, higher is better
    document_id: int
    version_id: int
    version_number: int
    title: str
    notice_date: date | None
    text: str


def search_chunks(db: Session, question: str, k: int = 5) -> list[Hit]:
    """Return the k chunks closest in meaning to the question.
    Only APPROVED versions are searched."""
    query_vector = embed_query(question)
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
        Hit(
            score=round(1 - row.distance, 3),
            document_id=row.Document.id,
            version_id=row.DocumentVersion.id,
            version_number=row.DocumentVersion.version_number,
            title=row.Document.title,
            notice_date=row.DocumentVersion.notice_date,
            text=row.Chunk.content,
        )
        for row in rows
    ]
