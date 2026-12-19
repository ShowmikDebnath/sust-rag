from datetime import date, datetime

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey,
    String, Text, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from pgvector.sqlalchemy import Vector


class Document(Base):
    """One logical notice/regulation/syllabus, e.g.
    'MIT 1st Year 2nd Semester Final Exam Routine, session 2024-2025'.
    Its revisions are stored as versions below."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Title as read from the document text, NOT from the file name.
    title: Mapped[str] = mapped_column(String(300))
    # notice, routine, fee_notice, syllabus, regulation, other
    doc_type: Mapped[str] = mapped_column(String(50), index=True)
    program: Mapped[str | None] = mapped_column(String(100))   # e.g. MIT
    session: Mapped[str | None] = mapped_column(String(20))    # e.g. 2024-2025
    semester: Mapped[str | None] = mapped_column(String(20))   # e.g. M2
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # One document has many versions. Deleting a document deletes them.
    versions: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class DocumentVersion(Base):
    """One uploaded copy of a document. A revised notice becomes a new
    version of the SAME document; older versions are kept as history."""

    __tablename__ = "document_versions"
    __table_args__ = (
        # A document cannot have two versions with the same number.
        UniqueConstraint("document_id", "version_number"),
        # Status can only be one of these three values.
        CheckConstraint(
            "status IN ('draft', 'approved', 'superseded')",
            name="ck_version_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(default=1)

    # draft = uploaded, not yet reviewed (not searchable)
    # approved = reviewed by admin (searchable)
    # superseded = replaced by a newer approved version (kept as history)
    status: Mapped[str] = mapped_column(String(20), default="draft")

    # The original file. The name is for display only, never for identity.
    original_filename: Mapped[str | None] = mapped_column(String(300))
    file_path: Mapped[str | None] = mapped_column(String(500))
    # SHA-256 fingerprint of the file bytes; detects exact duplicates.
    file_hash: Mapped[str | None] = mapped_column(String(64), index=True)

    # Raw OCR output is kept as evidence, but only the admin-approved text
    # is ever chunked, embedded and searched.
    raw_text: Mapped[str | None] = mapped_column(Text)
    approved_text: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(10))  # bn, en, mixed

    # Metadata extracted from the text and confirmed by the admin.
    notice_date: Mapped[date | None] = mapped_column(Date)
    memo_number: Mapped[str | None] = mapped_column(String(100))
    # True if the text says "Revised", "Updated", etc.
    marked_revised: Mapped[bool] = mapped_column(Boolean, default=False)

    # Which earlier version this one replaces (empty for a first version).
    supersedes_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_versions.id")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    document: Mapped["Document"] = relationship(back_populates="versions")


# Size of the vectors produced by bge-m3. Changing the model means
# changing this number and re-creating the chunks table.
EMBED_DIM = 1024


class Chunk(Base):
    """A searchable piece of an approved version's text, with its vector."""

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE"), index=True
    )
    chunk_index: Mapped[int]            # position inside the version (0, 1, 2...)
    content: Mapped[str] = mapped_column(Text)   # includes the title header
    # The meaning of the text, as a list of 1024 numbers.
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBED_DIM))
