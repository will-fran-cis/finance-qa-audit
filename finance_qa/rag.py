"""Retrieval: split pages into chunks, embed them locally, and find the chunks closest to a question."""
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .clean import text_path
from .models import Question

# Small local embedding model: 384 numbers per text, about 90 MB, runs on CPU
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
# The model reads about 256 tokens (roughly 190 words) and ignores the rest,
# so stay well under that, counting the page title added to every chunk
CHUNK_WORDS_LIMIT = 150


@dataclass
class Chunk:
    url: str      # the page it came from, so answers can cite it
    number: int   # position within the page, starting at 0
    text: str


def chunk_text(text: str) -> list[str]:
    """Split one page's text into chunks.

    The text has one heading or paragraph per line (from clean.py). Whole lines
    are grouped until the next one would pass CHUNK_WORDS_LIMIT, so sentences
    are never cut. Every chunk starts with the page title, so it says which
    account it is about, and repeats the previous chunk's last line, so a fact
    on a boundary appears in both. A table split across chunks gets its caption
    and column names repeated at the top of each chunk.
    """
    lines = text.splitlines()
    if not lines:
        return []
    title, line_list = lines[0], lines[1:]
    budget = CHUNK_WORDS_LIMIT - len(title.split())

    # A single line longer than the budget is split by words.
    # Tables (lines with "|"): each piece remembers its table's header, the line before the
    # table (its caption) plus the first row (column names). None outside tables.
    pieces: list[tuple[str, str | None]] = []
    header: str | None = None
    previous = title
    for line in line_list:
        if "|" not in line:
            header = None
        elif header is None:
            header = f"{previous}\n{line}"
        words = line.split()
        for start in range(0, len(words), budget):
            pieces.append((" ".join(words[start:start + budget]), header))
        previous = line

    def word_count(group: list[str]) -> int:
        return sum(len(line.split()) for line in group)

    chunk_list: list[list[str]] = []
    current: list[str] = []
    for piece, header in pieces:
        if current and word_count(current + [piece]) > budget:
            chunk_list.append(current)
            current = []
            # A table split across chunks: start the new chunk with its caption and column
            # names, so rows of numbers still say what they are ("TFSA dollar limit")
            if header and piece not in header.splitlines():
                current.extend(header.splitlines())
            # Overlap: carry the last line over, if it isn't already there and still fits
            last = chunk_list[-1][-1]
            if last not in current and word_count(current + [last, piece]) <= budget:
                current.append(last)
        current.append(piece)
    if current or not chunk_list:
        chunk_list.append(current)

    return ["\n".join([title, *group]) for group in chunk_list]


def build_chunks(urls: list[str]) -> list[Chunk]:
    """Chunk every page's cached text."""
    chunks: list[Chunk] = []
    for url in urls:
        text = text_path(url).read_text(encoding="utf-8")
        for number, piece in enumerate(chunk_text(text)):
            chunks.append(Chunk(url, number, piece))
    return chunks


_model = None  # the embedding model, loaded once by embed()


def embed(texts: list[str]) -> np.ndarray:
    """One row of 384 numbers per text. The model is loaded on first use (slow), then cached."""
    from sentence_transformers import SentenceTransformer  # slow import, so only when needed

    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model.encode(texts)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """How similar two embeddings are: 1.0 same direction, 0 unrelated, -1.0 opposite."""

    return float(np.dot(a, b) / ((np.linalg.norm(a)) * np.linalg.norm(b)))



def search(question: str, chunks: list[Chunk], vectors: np.ndarray, k: int = 3) -> list[tuple[float, Chunk]]:
    """The k chunks most similar to the question, best first, with their scores."""
    query = embed([question])[0]
    scored = [(cosine_similarity(query, vector), chunk) for vector, chunk in zip(vectors, chunks)]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:k]


CHROMA_DIR = Path("data") / "chroma"
COLLECTION = "pages"


def build_index(chunks: list[Chunk], vectors: np.ndarray, path: Path = CHROMA_DIR):
    """Store the chunks and their embeddings in Chroma, replacing any old index.

    Rebuilt every time so it can never go stale after a chunking change.
    """
    import chromadb  # slow import, so only when needed
    from chromadb.config import Settings

    client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    # Chroma's default distance is L2; ask for cosine to match cosine_similarity()
    collection = client.create_collection(COLLECTION, configuration={"hnsw": {"space": "cosine"}})
    collection.add(
        ids=[f"{chunk.url}#{chunk.number}" for chunk in chunks],
        embeddings=vectors.tolist(),
        documents=[chunk.text for chunk in chunks],
        metadatas=[{"url": chunk.url, "number": chunk.number} for chunk in chunks],
    )
    return collection


def chroma_search(question: str, collection, k: int = 3) -> list[tuple[float, Chunk]]:
    """Same as search(), but Chroma finds the nearest chunks."""
    query = embed([question])[0]
    found = collection.query(query_embeddings=[query.tolist()], n_results=k,
                             include=["documents", "metadatas", "distances"])
    results = []
    for text, meta, distance in zip(found["documents"][0], found["metadatas"][0], found["distances"][0]):
        # Chroma returns a distance (smaller is closer); cosine distance = 1 - cosine similarity
        results.append((1 - distance, Chunk(meta["url"], meta["number"], text)))
    return results


def retrieval_hits(questions: list[Question], search_fn: Callable[[str], list[tuple[float, Chunk]]]
                   ) -> list[tuple[Question, bool, list[str]]]:
    """For each question: was its source page among the retrieved chunks? Also returns the pages.

    search_fn takes a question and returns the top chunks, so either search can be measured.
    """
    results = []
    for question in questions:
        top_urls = [chunk.url for _, chunk in search_fn(question.question)]
        results.append((question, question.source_url in top_urls, top_urls))
    return results
