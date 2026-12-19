"""Chunk and embed an approved version, then store its chunks."""
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db.models import Chunk, DocumentVersion
from app.ingestion.chunking import chunk_text
from app.ingestion.embedder import embed_passages


def index_version(db: Session, version: DocumentVersion) -> int:
    """(Re)build the chunks of one version. Returns how many were stored."""
    doc = version.document
    # Every chunk starts with the title and session, so it carries context.
    header = f"{doc.title} (session {doc.session})" if doc.session else doc.title
    texts = chunk_text(version.approved_text or "", header)
    vectors = embed_passages(texts)

    # Remove old chunks first, so re-indexing never creates duplicates.
    db.execute(delete(Chunk).where(Chunk.version_id == version.id))
    for index, (text, vector) in enumerate(zip(texts, vectors)):
        db.add(Chunk(
            version_id=version.id, chunk_index=index,
            content=text, embedding=vector,
        ))
    db.commit()
    return len(texts)





