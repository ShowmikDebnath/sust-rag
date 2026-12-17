from datetime import date

from pydantic import BaseModel


class UploadResult(BaseModel):
    """What the upload endpoint returns, so the admin can review it."""
    document_id: int
    version_id: int
    status: str
    title: str
    language: str | None
    notice_date: date | None
    memo_number: str | None
    session: str | None
    marked_revised: bool
    raw_text: str
