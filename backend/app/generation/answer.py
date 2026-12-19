"""
Retrieve evidence, ask the LLM to answer from it only, and check the result.
"""
import re

from groq import Groq
from sqlalchemy.orm import Session

from app.core.config import settings
from app.ingestion.text_utils import detect_language, normalize_digits
from app.retrieval.vector import Hit, search_chunks
from app.schemas.ask import AskResponse, Source

# Strict rules for the model. This prompt is a core part of the project:
# it is what keeps answers grounded in the notices.
SYSTEM_PROMPT = """You answer questions about university notices using ONLY the numbered sources provided.
Rules:
1. Use only information written in the sources. Never add assumptions, guesses or outside knowledge.
2. Copy times, dates and amounts exactly as written. Do NOT add words such as morning, afternoon, evening, AM or PM unless the source itself says them.
3. Include the directly relevant details the sources give (day, date, time, amount, deadline, session).
4. After each fact, cite its source number in plain square brackets, like [1]. Always use the ASCII characters [ and ].
5. A notice may apply only to certain sessions or student groups. Say so when it matters.
6. If sources disagree, say that they disagree and cite both.
7. If the sources do not contain the answer, reply with exactly: NOT_FOUND
8. Write the answer in the language requested in the user message, even if the sources are in another language."""

# Shown to the user when the system declines to answer.
NOT_FOUND_MESSAGE = {
    "bn": "দুঃখিত, উপলব্ধ নোটিশগুলোতে এই প্রশ্নের উত্তর খুঁজে পাওয়া যায়নি।",
    "en": "Sorry, I could not find the answer to this question in the available notices.",
}

# Language names used in the instruction to the model.
LANGUAGE_NAME = {"bn": "Bengali (বাংলা)", "en": "English"}

# Matches [1], 【1】, ［1］ and Bangla digits like [১].
CITATION = re.compile(r"[\[【［]\s*([0-9০-৯]+)\s*[\]】］]")


def _not_found(question: str) -> str:
    """Pick the message in the language of the question."""
    return NOT_FOUND_MESSAGE["bn" if detect_language(question) == "bn" else "en"]


def _to_source(number: int, hit: Hit) -> Source:
    return Source(
        number=number, document_id=hit.document_id, version_id=hit.version_id,
        version_number=hit.version_number, title=hit.title,
        notice_date=hit.notice_date, score=hit.score, text=hit.text,
    )


def _build_prompt(question: str, hits: list[Hit]) -> str:
    """Put the numbered sources, the question and the language into one message."""
    blocks = []
    for number, hit in enumerate(hits, start=1):
        date_text = hit.notice_date.isoformat() if hit.notice_date else "unknown"
        blocks.append(
            f"[{number}] {hit.title} (version {hit.version_number}, "
            f"notice date {date_text})\n{hit.text}"
        )
    language = LANGUAGE_NAME.get(detect_language(question))
    instruction = (
        f"Answer in {language}." if language
        else "Answer in the same language as the question."
    )
    return (
        "Sources:\n\n" + "\n\n".join(blocks)
        + f"\n\nQuestion: {question}\n{instruction}"
    )


def _clean_citations(text: str) -> str:
    """Rewrite every citation style to plain [n], so answers look consistent."""
    return CITATION.sub(lambda m: f"[{int(normalize_digits(m.group(1)))}]", text)


def answer_question(db: Session, question: str) -> AskResponse:
    hits = search_chunks(db, question, k=settings.answer_chunks)
    top_score = hits[0].score if hits else None

    # Layer 1: weak retrieval means no real evidence. Do not even call the LLM.
    usable = [h for h in hits if h.score >= settings.min_score]
    if not usable:
        return AskResponse(
            answer=_not_found(question), abstained=True,
            abstain_reason="low_score", top_score=top_score,
            cited=False, sources=[],
        )

    # Ask the model, with temperature 0 so answers are repeatable.
    client = Groq(api_key=settings.groq_api_key)
    reply = client.chat.completions.create(
        model=settings.groq_model,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_prompt(question, usable)},
        ],
    )
    text = (reply.choices[0].message.content or "").strip()

    # Layer 2: the model itself says the sources do not contain the answer.
    if text.startswith("NOT_FOUND"):
        return AskResponse(
            answer=_not_found(question), abstained=True,
            abstain_reason="model_not_found", top_score=top_score,
            cited=False, sources=[],
        )

    # Normalise citation styles, then keep only sources the answer cites
    # (valid numbers only). If it cites nothing, return all offered sources
    # and flag cited=False.
    text = _clean_citations(text)
    cited_numbers = {int(n) for n in re.findall(r"\[(\d+)\]", text)}
    valid = {n for n in cited_numbers if 1 <= n <= len(usable)}
    chosen = valid or set(range(1, len(usable) + 1))
    sources = [_to_source(n, usable[n - 1]) for n in sorted(chosen)]

    return AskResponse(
        answer=text, abstained=False, abstain_reason=None,
        top_score=top_score, cited=bool(valid), sources=sources,
    )
