"""
Extract text from an uploaded file: PDF (text layer or scanned) or image.
Uses Tesseract (local, free). Works on bytes, so it needs no file on disk.
"""
import io
from pathlib import Path

import pymupdf  # PyMuPDF: reads PDFs and renders pages as images
import pytesseract
from PIL import Image, ImageOps

# Languages to recognise: Bangla + English.
LANGS = "ben+eng"

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
ALLOWED_SUFFIXES = IMAGE_SUFFIXES | {".pdf"}


def _preprocess(image: Image.Image) -> Image.Image:
    """Clean up the image so Tesseract can read it more easily."""
    gray = ImageOps.grayscale(image)        # remove colour noise
    gray = ImageOps.autocontrast(gray)      # even out photo lighting
    if gray.width < 2000:                   # Tesseract likes large text
        scale = 2000 / gray.width
        gray = gray.resize(
            (int(gray.width * scale), int(gray.height * scale)),
            Image.LANCZOS,
        )
    return gray


def _ocr_image(image: Image.Image) -> str:
    """Run Tesseract on one image. psm 3 = automatic page layout
    (it gave the best overall result in our tests)."""
    return pytesseract.image_to_string(
        _preprocess(image), lang=LANGS, config="--psm 3"
    )


def _extract_pdf(data: bytes) -> str:
    """Read a PDF page by page: use the text layer when there is one,
    otherwise render the page to an image and OCR it."""
    pages = []
    doc = pymupdf.open(stream=data, filetype="pdf")
    for page in doc:
        text = page.get_text().strip()
        if len(text) > 50:
            pages.append(text)
        else:
            png_bytes = page.get_pixmap(dpi=200).tobytes("png")
            pages.append(_ocr_image(Image.open(io.BytesIO(png_bytes))))
    return "\n\n".join(pages)


def extract_text(data: bytes, filename: str) -> str:
    """Pick the right method from the file extension."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(data)
    if suffix in IMAGE_SUFFIXES:
        return _ocr_image(Image.open(io.BytesIO(data)))
    raise ValueError(f"Unsupported file type: {suffix}")

