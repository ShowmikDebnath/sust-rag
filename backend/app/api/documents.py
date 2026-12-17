from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentVersion
from app.db.session import get_db
from app.ingestion import text_utils
from app.ingestion.ocr import ALLOWED_SUFFIXES, extract_text
from app.schemas.document import UploadResult

router = APIRouter(prefix="/documents", tags=["documents"])

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB

# Uploaded originals are kept in sust-rag/data/uploads (ignored by Git).
# Temporary: on a hosted server this will move to cloud storage.
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "data" / "uploads"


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
    # Later, the admin can instead attach it as a revision of an existing one.
    title = text_utils.guess_title(raw_text)
    document = Document(
        title=title,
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


