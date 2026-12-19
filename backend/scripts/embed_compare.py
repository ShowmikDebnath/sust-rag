"""
Compare embedding models on our approved notices.
Run from the backend folder:
    python -m scripts.embed_compare
The first run downloads each model (bge-m3 is about 2 GB). Be patient.
"""
import time

from sentence_transformers import SentenceTransformer
from sqlalchemy import select

from app.db.models import DocumentVersion
from app.db.session import SessionLocal
from app.ingestion.chunking import chunk_text

# model name -> (prefix for queries, prefix for passages).
# E5 models need these prefixes; bge-m3 does not.
MODELS = {
    "intfloat/multilingual-e5-small": ("query: ", "passage: "),
    "BAAI/bge-m3": ("", ""),
}

# Test questions: Bangla and English, about both notices, plus one that
# no notice can answer (to see what "no match" scores look like).
QUERIES = [
    "When is the Cloud Computing exam?",
    "মেশিন লার্নিং পরীক্ষা কবে?",          # Bangla question, English notice
    "Which room is the exam held in?",
    "কোর্স ফি কত?",                          # Bangla question, Bangla notice
    "What is the late fee penalty?",         # English question, Bangla notice
    "রকেটে ফি কিভাবে জমা দিতে হয়?",
    "What is the weather today?",            # unanswerable
]


def load_chunks() -> list[tuple[str, str]]:
    """Return (label, chunk text) for every approved version."""
    db = SessionLocal()
    try:
        versions = db.scalars(
            select(DocumentVersion).where(DocumentVersion.status == "approved")
        ).all()
        result = []
        for version in versions:
            doc = version.document
            header = f"{doc.title} (session {doc.session or 'n/a'})"
            for i, chunk in enumerate(chunk_text(version.approved_text, header)):
                result.append((f"doc{doc.id}-chunk{i}", chunk))
        return result
    finally:
        db.close()


def main():
    chunks = load_chunks()
    print(f"{len(chunks)} chunks loaded\n")

    for name, (q_prefix, p_prefix) in MODELS.items():
        print("=" * 70)
        print(name)
        start = time.time()
        model = SentenceTransformer(name)
        print(f"loaded in {time.time() - start:.1f}s")

        # Embed all chunks once. normalize=True makes the dot product
        # equal cosine similarity (1.0 = identical meaning).
        passages = [p_prefix + text for _, text in chunks]
        vectors = model.encode(passages, normalize_embeddings=True)
        print(f"vector size: {vectors.shape[1]}")

        for query in QUERIES:
            q_vec = model.encode([q_prefix + query], normalize_embeddings=True)[0]
            scores = vectors @ q_vec  # similarity to every chunk
            top = scores.argsort()[::-1][:2]  # two best chunks
            print(f"\nQ: {query}")
            for rank in top:
                label, text = chunks[rank]
                preview = text.replace("\n", " ")[-90:]
                print(f"  {scores[rank]:.3f}  {label}  ...{preview}")


if __name__ == "__main__":
    main()




