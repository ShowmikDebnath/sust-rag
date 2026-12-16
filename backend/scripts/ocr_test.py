"""
Quick experiment: extract text from a notice (image or PDF).
Run from the backend folder:
    python -m scripts.ocr_test ../data/notice1.jpg
"""
import sys
from pathlib import Path

import fitz  # PyMuPDF, used to read PDFs
from google import genai
from google.genai import types

from app.core.config import settings

# The instruction we give the model. Strict wording matters: we want a
# faithful copy of the notice, not a summary or a "cleaned up" version.
PROMPT = (
    "Transcribe all text in this notice exactly as written. "
    "Keep Bangla and English as they appear. Keep every number, date "
    "and name exactly. Do not summarise or translate. "
    "If something is unreadable, write [unclear]. "
    "Return only the transcribed text."
)

# One client object is reused for every request.
client = genai.Client(api_key=settings.gemini_api_key)

# Maps file extension -> MIME type, which the API needs to read the image.
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


def ocr_image(image_bytes: bytes, mime_type: str) -> str:
    """Send one image to Gemini and return the text it reads."""
    response = client.models.generate_content(
        model=settings.gemini_ocr_model,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            PROMPT,
        ],
    )
    return response.text or ""


def extract_from_pdf(path: Path) -> str:
    """Read a PDF page by page. Use embedded text if there is any,
    otherwise treat the page as a scan and OCR it."""
    pages = []
    doc = fitz.open(path)
    for number, page in enumerate(doc, start=1):
        text = page.get_text().strip()
        if len(text) > 50:
            # Enough real text: no OCR needed (and no API call used).
            print(f"page {number}: embedded text")
            pages.append(text)
        else:
            # Almost no text: it is a scan. Render the page to a PNG
            # image (150 dpi is a good balance of clarity and size).
            print(f"page {number}: scanned, using OCR")
            png_bytes = page.get_pixmap(dpi=150).tobytes("png")
            pages.append(ocr_image(png_bytes, "image/png"))
    return "\n\n".join(pages)


def main():
    path = Path(sys.argv[1])
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        result = extract_from_pdf(path)
    elif suffix in IMAGE_TYPES:
        result = ocr_image(path.read_bytes(), IMAGE_TYPES[suffix])
    else:
        sys.exit(f"Unsupported file type: {suffix}")

    print("\n----- EXTRACTED TEXT -----\n")
    print(result)


if __name__ == "__main__":
    main()

