"""
Split approved text into chunks small enough to embed and search.
Own logic, no libraries: easy to explain and to change.
"""
import re

# Sentence endings in English (. ? !) and Bangla (।).
SENTENCE_END = re.compile(r"(?<=[.?!।])\s+")


def _split_long_line(line: str, max_chars: int) -> list[str]:
    """Break one very long line at sentence endings, then at word
    boundaries if a sentence is still too long."""
    pieces, current = [], ""
    for sentence in SENTENCE_END.split(line):
        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                pieces.append(current)
            # A single sentence longer than max_chars: cut by words.
            while len(sentence) > max_chars:
                cut = sentence.rfind(" ", 0, max_chars)
                cut = cut if cut > 0 else max_chars
                pieces.append(sentence[:cut].strip())
                sentence = sentence[cut:].strip()
            current = sentence
    if current:
        pieces.append(current)
    return pieces


def chunk_text(text: str, header: str = "", max_chars: int = 700) -> list[str]:
    """Group lines into chunks of at most max_chars characters.
    Lines are never split unless one line alone is too long.
    'header' (e.g. the document title) is added to the start of every
    chunk, so each chunk makes sense on its own."""
    # Collect pieces: each non-empty line, with very long lines pre-split.
    pieces: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if len(line) > max_chars:
            pieces.extend(_split_long_line(line, max_chars))
        else:
            pieces.append(line)

    # Pack pieces into chunks without exceeding max_chars.
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + len(piece) + 1 > max_chars:
            chunks.append(current)
            current = piece
        else:
            current = f"{current}\n{piece}".strip()
    if current:
        chunks.append(current)

    # Prepend the header so each chunk carries its context.
    if header:
        chunks = [f"{header}\n{chunk}" for chunk in chunks]
    return chunks


