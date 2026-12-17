"""
Run from the backend folder:
    python -m tests.test_text_utils
"""
from datetime import date

from app.ingestion.text_utils import (
    detect_language, detect_revised, extract_memo_number,
    extract_notice_date, extract_session, file_fingerprint, normalize_digits,
)

# Taken from the exam routine OCR output.
ROUTINE = """Masters in Information Technology
1st Year 2nd Semester/M2 Final Exam Routine (Revised)
Session: 2024-2025
Room: Gallery-01
Date: 16/11/2026"""

# Taken from the Bangla fee notice OCR output.
FEE_NOTICE = """স্মারক নং-আইআইসিটি/২০২৬/ তারিখ; ২৮/০৯/২০২৬
বিজ্ঞপ্তি
এতদ্বারা মাস্টার্স ইন আইটি প্রোগ্রামের ছাত্র-ছাত্রীদের অবগতির জন্য"""

assert normalize_digits("২৮/০৯/২০২৬") == "28/09/2026"

# Dates are read day-first: 16/11/2026 is 16 November.
assert extract_notice_date(ROUTINE) == date(2026, 11, 16)
assert extract_notice_date(FEE_NOTICE) == date(2026, 9, 28)
assert extract_notice_date("no date here") is None
assert extract_notice_date("Date: 31/02/2026") is None  # impossible date

assert extract_session(ROUTINE) == "2024-2025"
assert extract_memo_number(FEE_NOTICE) == "আইআইসিটি/2026"

assert detect_revised(ROUTINE) is True
assert detect_revised(FEE_NOTICE) is False

assert detect_language(ROUTINE) == "en"
assert detect_language(FEE_NOTICE) == "bn"

assert file_fingerprint(b"abc") == file_fingerprint(b"abc")
assert file_fingerprint(b"abc") != file_fingerprint(b"abd")

# Different label styles seen (or likely) on notices.
assert extract_memo_number("Ref No-ICT/2026/45") == "ICT/2026/45"
assert extract_memo_number("Ref. No: 123/A") == "123/A"
assert extract_memo_number("Memo No. 77/IICT") == "77/IICT"
assert extract_memo_number("Our Ref No 55") == "55"
assert extract_memo_number("স্মারক নম্বর: ১২৩/আইআইসিটি") == "123/আইআইসিটি"
assert extract_memo_number("see the reference materials") is None

# One session mentioned: returned. Two different sessions: None.
assert extract_session("সেশন-২০২৩-২০২৪ (পুরাতন)") == "2023-2024"
assert extract_session("সেশন-২০২৩-২০২৪ (নতুন) ও ২০২৪-২০২৫ এর জন্য") is None


print("All tests passed")
