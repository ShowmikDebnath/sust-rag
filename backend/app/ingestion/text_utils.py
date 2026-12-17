"""
Small helpers that clean up and read metadata from OCR text.
No API calls here: pure Python, so they are easy to test.
"""
import hashlib
import re
from datetime import date

# Table that maps each Bangla digit to its ASCII digit.
BANGLA_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# day/month/year with / . or - between them, e.g. 16/11/2026
DATE_PATTERN = re.compile(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})")

# A line mentioning "Date" (as a whole word) or the Bangla word তারিখ.
# \b stops "Updated" from matching as "date".
DATE_LABEL = re.compile(r"\bdate\b|তারিখ", re.IGNORECASE)

# Finds the memo / reference number printed on a notice.
# Bangla labels: স্মারক নং, স্মারক নম্বর
# English labels: Memo No, Memorandum No, Ref No, Reference No,
#                 Letter No, Our Ref No (with or without dots and dashes)
# [ \t]* means "spaces or tabs only", so the match cannot jump to the next line.
MEMO_PATTERN = re.compile(
    r"(?:স্মারক[ \t]*(?:নং|নম্বর)"
    r"|(?:Memo(?:randum)?|Ref(?:erence)?|Letter|Our[ \t]+Ref)\.?[ \t]*(?:No\b\.?|Number\b)"
    r")[ \t]*[-:–.]?[ \t]*(\S+)",
    re.IGNORECASE,
)



# Words that suggest a notice replaces an earlier one.
REVISION_WORDS = [
    "revised", "updated", "amended", "corrected", "modified",
    "সংশোধিত", "সংশোধনী", "হালনাগাদ", "পরিমার্জিত",
]


def normalize_digits(text: str) -> str:
    """Replace Bangla digits with ASCII digits."""
    return text.translate(BANGLA_TO_ASCII)


def _to_date(day: str, month: str, year: str) -> date | None:
    """Build a date, reading it DAY first (Bangladesh format).
    Returns None for impossible dates such as 31/02/2026."""
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def extract_notice_date(text: str) -> date | None:
    """Find the notice's own date.
    Pass 1: a line labelled 'Date' / 'তারিখ'. Pass 2: the first date anywhere."""
    text = normalize_digits(text)
    for line in text.splitlines():
        if DATE_LABEL.search(line):
            for match in DATE_PATTERN.finditer(line):
                parsed = _to_date(*match.groups())
                if parsed:
                    return parsed
    for match in DATE_PATTERN.finditer(text):
        parsed = _to_date(*match.groups())
        if parsed:
            return parsed
    return None


def extract_memo_number(text: str) -> str | None:
    """Find the memo / reference number, e.g. 'আইআইসিটি/2026'."""
    match = MEMO_PATTERN.search(normalize_digits(text))
    return match.group(1).rstrip("/") if match else None


# Any "2024-2025" style range: two years in a row.
YEAR_RANGE = re.compile(r"(\d{4})\s*[-–]\s*(\d{4})")


def extract_session(text: str) -> str | None:
    """Find the academic session, e.g. '2024-2025'.
    If the text mentions several different sessions, there is no single
    session, so return None and let the admin decide."""
    text = normalize_digits(text)
    sessions = {
        f"{start}-{end}"
        for start, end in YEAR_RANGE.findall(text)
        if int(end) == int(start) + 1  # only consecutive years look like sessions
    }
    return sessions.pop() if len(sessions) == 1 else None


def detect_revised(text: str) -> bool:
    """True if the text contains a word suggesting a revision.
    It is only a hint: the admin makes the final decision."""
    lowered = text.lower()
    return any(word in lowered for word in REVISION_WORDS)


def detect_language(text: str) -> str | None:
    """Return 'bn', 'en' or 'mixed' by counting Bangla vs English letters."""
    bangla = len(re.findall(r"[\u0980-\u09FF]", text))
    english = len(re.findall(r"[A-Za-z]", text))
    total = bangla + english
    if total == 0:
        return None
    ratio = bangla / total
    if ratio > 0.7:
        return "bn"
    if ratio < 0.1:
        return "en"
    return "mixed"


def file_fingerprint(data: bytes) -> str:
    """SHA-256 hash of the file bytes. Identical files give identical hashes."""
    return hashlib.sha256(data).hexdigest()
# Words that usually appear in the line that names a document.
TITLE_WORDS = [
    "routine", "notice", "syllabus", "schedule", "regulation",
    "বিজ্ঞপ্তি", "রুটিন", "সিলেবাস", "প্রজ্ঞাপন",
]


def guess_title(text: str) -> str:
    """Guess a title: the first line containing a title word,
    otherwise the first non-empty line. The admin can edit it later."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        if any(word in line.lower() for word in TITLE_WORDS):
            return line[:300]
    return lines[0][:300] if lines else "Untitled document"






