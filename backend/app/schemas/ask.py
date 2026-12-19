from datetime import date

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Source(BaseModel):
    """A chunk used (or offered) as evidence for the answer."""
    number: int             # the [1], [2] label used inside the answer
    document_id: int
    version_id: int
    version_number: int
    title: str
    notice_date: date | None
    score: float
    text: str


class AskResponse(BaseModel):
    answer: str
    abstained: bool                 # True if the system declined to answer
    abstain_reason: str | None      # "low_score" or "model_not_found"
    top_score: float | None         # best retrieval score for this question
    cited: bool                     # did the answer cite its sources?
    sources: list[Source]




