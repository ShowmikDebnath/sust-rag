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


class VersionSummary(BaseModel):
    """One line per version, for list views."""
    id: int
    document_id: int
    version_number: int
    status: str
    title: str
    doc_type: str
    session: str | None
    notice_date: date | None
    marked_revised: bool
    original_filename: str | None


class VersionDetail(VersionSummary):
    """A version in full, including both texts."""
    program: str | None
    semester: str | None
    language: str | None
    memo_number: str | None
    supersedes_id: int | None
    raw_text: str | None
    approved_text: str | None


class VersionUpdate(BaseModel):
    """Fields an admin may change. Any field left out stays unchanged."""
    title: str | None = None
    doc_type: str | None = None
    program: str | None = None
    session: str | None = None
    semester: str | None = None
    notice_date: date | None = None
    memo_number: str | None = None
    marked_revised: bool | None = None
    approved_text: str | None = None


class ApproveRequest(BaseModel):
    """Set this only when the version is a revision of an older one."""
    supersedes_version_id: int | None = None


