"""
Index every approved version. Run from the backend folder:
    python -m scripts.index_all
Safe to repeat: each version's old chunks are replaced.
"""
from sqlalchemy import select

from app.db.models import DocumentVersion
from app.db.session import SessionLocal
from app.ingestion.indexing import index_version


def main():
    db = SessionLocal()
    try:
        versions = db.scalars(
            select(DocumentVersion).where(DocumentVersion.status == "approved")
        ).all()
        for version in versions:
            count = index_version(db, version)
            print(f"version {version.id}: {count} chunks stored")
    finally:
        db.close()


if __name__ == "__main__":
    main()







