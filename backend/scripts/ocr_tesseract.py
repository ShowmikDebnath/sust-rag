"""
Experiment: extract text from a notice using Tesseract (local, free).
Run from the backend folder:
    python -m scripts.ocr_tesseract ../data/yourfile.jpeg 3
The last number is the 'psm' mode (optional, default 3).
"""
import io
import sys
from pathlib import Path

import pymupdf  # PyMuPDF: reads PDFs and renders pages as images
import pytesseract
from PIL import Image, ImageOps

# Languages to recognise: Bangla + English.
LANGS = "ben+eng"

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def preprocess(image: Image.Image) -> Image.Image:
    """Clean up the image so Tesseract can read it more easily."""
    # Grayscale removes colour noise.
    gray = ImageOps.grayscale(image)
    # Autocontrast stretches dark and light areas to the full range,
    # which helps with uneven photo lighting.
    gray = ImageOps.autocontrast(gray)
    # Tesseract works best when text is large, so upscale smaller images.
    if gray.width < 2000:
        scale = 2000 / gray.width
        gray = gray.resize(
            (int(gray.width * scale), int(gray.height * scale)),
            Image.LANCZOS,
        )
    return gray


def ocr_image(image: Image.Image, psm: int = 3) -> str:
    """Run Tesseract on one image and return the text.
    psm = how Tesseract assumes the page is laid out:
    3 = automatic, 4 = single column, 6 = single block, 11 = sparse text."""
    return pytesseract.image_to_string(
        preprocess(image), lang=LANGS, config=f"--psm {psm}"
    )


def extract_from_pdf(path: Path, psm: int = 3) -> str:
    """Read a PDF page by page: use embedded text if present,
    otherwise treat the page as a scan and OCR it."""
    pages = []
    doc = pymupdf.open(path)
    for number, page in enumerate(doc, start=1):
        text = page.get_text().strip()
        if len(text) > 50:
            # A real text layer exists, so no OCR is needed.
            print(f"page {number}: embedded text")
            pages.append(text)
        else:
            # Scanned page: render it to an image, then OCR it.
            print(f"page {number}: scanned, using OCR")
            png_bytes = page.get_pixmap(dpi=200).tobytes("png")
            image = Image.open(io.BytesIO(png_bytes))
            pages.append(ocr_image(image, psm))
    return "\n\n".join(pages)


def main():
    path = Path(sys.argv[1])
    suffix = path.suffix.lower()
    # Optional second argument: the psm mode. Defaults to 3.
    psm = int(sys.argv[2]) if len(sys.argv) > 2 else 3

    if suffix == ".pdf":
        result = extract_from_pdf(path, psm)
    elif suffix in IMAGE_SUFFIXES:
        result = ocr_image(Image.open(path), psm)
    else:
        sys.exit(f"Unsupported file type: {suffix}")

    print("\n----- EXTRACTED TEXT -----\n")
    print(result)


if __name__ == "__main__":
    main()

