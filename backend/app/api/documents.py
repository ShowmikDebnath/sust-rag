from datetime import datetime, timezone
from pathlib import Path
from app.ingestion.indexing import index_version

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fastapi.responses import FileResponse

from app.db.models import Document, DocumentVersion
from app.db.session import get_db
from app.ingestion import text_utils
from app.ingestion.ocr import ALLOWED_SUFFIXES, extract_text
from app.schemas.document import (
    ApproveRequest, UploadResult, VersionDetail, VersionSummary, VersionUpdate,
)

router = APIRouter(prefix="/documents", tags=["documents"])

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB

# Uploaded originals are kept in sust-rag/data/uploads (ignored by Git).
# Temporary: on a hosted server this will move to cloud storage.
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "data" / "uploads"

# Document types an admin may choose.
DOC_TYPES = {"notice", "routine", "fee_notice", "syllabus", "regulation", "other"}

# Fields of VersionUpdate that live on the Document, not on the version.
DOCUMENT_FIELDS = {"title", "doc_type", "program", "session", "semester"}


# ---------- helpers ----------

def _summary_fields(v: DocumentVersion) -> dict:
    """Values shared by the summary and detail views."""
    d = v.document
    return dict(
        id=v.id, document_id=v.document_id, version_number=v.version_number,
        status=v.status, title=d.title, doc_type=d.doc_type, session=d.session,
        notice_date=v.notice_date, marked_revised=v.marked_revised,
        original_filename=v.original_filename,
    )


def _detail(v: DocumentVersion) -> VersionDetail:
    d = v.document
    return VersionDetail(
        **_summary_fields(v),
        program=d.program, semester=d.semester, language=v.language,
        memo_number=v.memo_number, supersedes_id=v.supersedes_id,
        raw_text=v.raw_text, approved_text=v.approved_text,
    )


def _get_version(db: Session, version_id: int) -> DocumentVersion:
    """Load a version or answer 404."""
    version = db.get(DocumentVersion, version_id)
    if version is None:
        raise HTTPException(404, "Version not found")
    return version


def _get_draft(db: Session, version_id: int) -> DocumentVersion:
    """Load a version that must still be a draft, else answer 409."""
    version = _get_version(db, version_id)
    if version.status != "draft":
        raise HTTPException(
            409, f"Only drafts can be changed; this version is {version.status}"
        )
    return version


# ---------- upload ----------

@router.post("/upload", response_model=UploadResult)
def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a notice, run OCR, and save it as a DRAFT version."""
    original_name = file.filename or "upload"
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(400, f"Unsupported file type: {suffix or 'none'}")

    data = file.file.read()
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(413, "File is larger than 10 MB")

    # Exact duplicate check: same bytes means same file, whatever its name.
    fingerprint = text_utils.file_fingerprint(data)
    existing = db.scalar(
        select(DocumentVersion).where(DocumentVersion.file_hash == fingerprint)
    )
    if existing:
        raise HTTPException(
            409,
            f"This exact file was already uploaded (version {existing.id}, "
            f"document {existing.document_id}).",
        )

    # Read the text, then pull metadata out of it.
    raw_text = extract_text(data, original_name)
    if not raw_text.strip():
        raise HTTPException(422, "No text could be extracted from this file")

    # Save the original under its hash. We never trust the uploaded name
    # for storage: it may be reused, misleading, or unsafe.
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{fingerprint}{suffix}"
    (UPLOAD_DIR / stored_name).write_bytes(data)

    # Create a new logical document and its first version (a draft).
    # At approval, the admin can attach it to an existing document instead.
    document = Document(
        title=text_utils.guess_title(raw_text),
        doc_type="notice",
        session=text_utils.extract_session(raw_text),
    )
    version = DocumentVersion(
        document=document,
        version_number=1,
        status="draft",
        original_filename=original_name,
        file_path=f"data/uploads/{stored_name}",
        file_hash=fingerprint,
        raw_text=raw_text,
        language=text_utils.detect_language(raw_text),
        notice_date=text_utils.extract_notice_date(raw_text),
        memo_number=text_utils.extract_memo_number(raw_text),
        marked_revised=text_utils.detect_revised(raw_text),
    )
    db.add(version)  # the document is saved along with it
    db.commit()
    db.refresh(version)

    return UploadResult(
        document_id=document.id,
        version_id=version.id,
        status=version.status,
        title=document.title,
        language=version.language,
        notice_date=version.notice_date,
        memo_number=version.memo_number,
        session=document.session,
        marked_revised=version.marked_revised,
        raw_text=raw_text,
    )


# ---------- review ----------

@router.get("/versions", response_model=list[VersionSummary])
def list_versions(status: str | None = None, db: Session = Depends(get_db)):
    """List versions, newest first. Optional filter: ?status=draft"""
    query = select(DocumentVersion).order_by(DocumentVersion.id.desc())
    if status:
        query = query.where(DocumentVersion.status == status)
    return [VersionSummary(**_summary_fields(v)) for v in db.scalars(query)]


@router.get("/versions/{version_id}", response_model=VersionDetail)
def get_version(version_id: int, db: Session = Depends(get_db)):
    """One version in full, with raw and approved text."""
    return _detail(_get_version(db, version_id))

@router.get("/versions/{version_id}/file")
def get_original_file(version_id: int, db: Session = Depends(get_db)):
    """Return the original uploaded file (image or PDF) of a version."""
    version = _get_version(db, version_id)
    # Use only the file name part, never a path from the database as-is.
    path = UPLOAD_DIR / Path(version.file_path or "").name
    if not version.file_path or not path.exists():
        raise HTTPException(404, "Original file not found")
    return FileResponse(path)

@router.patch("/versions/{version_id}", response_model=VersionDetail)
def update_version(
    version_id: int, body: VersionUpdate, db: Session = Depends(get_db)
):
    """Edit a draft. Only the fields you send are changed."""
    version = _get_draft(db, version_id)

    # exclude_unset: only fields actually present in the request body.
    for field, value in body.model_dump(exclude_unset=True).items():
        if field == "doc_type" and value not in DOC_TYPES:
            raise HTTPException(422, f"doc_type must be one of {sorted(DOC_TYPES)}")
        if field == "title" and not (value and value.strip()):
            raise HTTPException(422, "title cannot be empty")
        # Some fields belong to the Document, the rest to the version.
        target = version.document if field in DOCUMENT_FIELDS else version
        setattr(target, field, value)

    db.commit()
    db.refresh(version)
    return _detail(version)


@router.post("/versions/{version_id}/approve", response_model=VersionDetail)
def approve_version(
    version_id: int, body: ApproveRequest, db: Session = Depends(get_db)
):
    """Approve a draft so it becomes searchable.
    Give supersedes_version_id if it is a revision of an older version."""
    version = _get_draft(db, version_id)

    # The admin must have saved a reviewed text first.
    if not (version.approved_text and version.approved_text.strip()):
        raise HTTPException(
            422, "Review the text first: save approved_text before approving"
        )

    if body.supersedes_version_id is not None:
        old = db.get(DocumentVersion, body.supersedes_version_id)
        if old is None or old.id == version.id:
            raise HTTPException(400, "supersedes_version_id is not valid")
        if old.status != "approved":
            raise HTTPException(400, "Only an approved version can be superseded")

        # Move this version into the old version's document.
        placeholder = version.document  # the empty document made at upload
        next_number = db.scalar(
            select(func.max(DocumentVersion.version_number)).where(
                DocumentVersion.document_id == old.document_id
            )
        ) + 1
        version.document = old.document
        version.version_number = next_number
        version.supersedes_id = old.id
        old.status = "superseded"  # kept as history, no longer the latest

        # The placeholder document is now empty, so remove it.
        if not placeholder.versions:
            db.delete(placeholder)

    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(version)
    index_version(db, version)  # make the approved text searchable
    return _detail(version)


@router.delete("/versions/{version_id}", status_code=204)
def delete_draft(version_id: int, db: Session = Depends(get_db)):
    """Delete a draft (and its document if it was the only version)."""
    version = _get_draft(db, version_id)
    document = version.document
    stored_file = UPLOAD_DIR / Path(version.file_path or "").name

    if len(document.versions) == 1:
        db.delete(document)   # cascades to the version
    else:
        db.delete(version)
    db.commit()

    # Remove the saved original too (the file name is unique per upload).
    if version.file_path:
        stored_file.unlink(missing_ok=True)

