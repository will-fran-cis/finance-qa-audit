"""Retrieval: split pages into chunks, embed them (locally or with Gemini), and find the chunks closest to a question."""
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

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

class EmbeddingError(Exception): 
    pass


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


def embedding_backend() -> str:
    """Which embedder to use, from the EMBEDDING_LOCATION environment variable (default: local)."""
    backend = os.getenv("EMBEDDING_LOCATION", "local")
    if backend not in ("local", "gemini"):
        raise EmbeddingError(f"EMBEDDING_LOCATION={backend!r} is not valid: use 'local' or 'gemini'")
    return backend


def embedding_model_name() -> str:
    """The model the current backend embeds with."""
    return GEMINI_EMBEDDING_MODEL if embedding_backend() == "gemini" else EMBEDDING_MODEL


def embed(texts: list[str], kind: Literal["query", "document"] = "document") -> np.ndarray:
    """One row of numbers per text: 384 locally (MiniLM), 3072 with Gemini.

    kind says whether the texts are chunks being indexed or a search query. Gemini embeds
    them differently; the local model ignores it.
    """
    if embedding_backend() == "gemini":
        return _gemini_embed(texts, kind)

    from sentence_transformers import SentenceTransformer  # slow import, so only when needed

    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model.encode(texts)


GEMINI_EMBEDDING_MODEL = "gemini-embedding-2"
# The free tier counts every text as one request, 100 a minute. Batches cut network calls,
# not quota, so a big index build waits out the limit (see _gemini_embed_batch)
GEMINI_BATCH_SIZE = 100
GEMINI_MAX_ATTEMPTS = 3
_gemini_client = None  # created once by _gemini_embed()


def _gemini_format(text: str, kind: Literal["query", "document"]) -> str:
    """gemini-embedding-2 has no task-type field: the task goes in the text itself.

    Every chunk starts with its page title on the first line (see chunk_text), so that
    line becomes the document title.
    """
    if kind == "query":
        return f"task: search result | query: {text}"
    title, _, body = text.partition("\n")
    return f"title: {title} | text: {body}" if body else f"title: none | text: {title}"


def _gemini_embed(texts: list[str], kind: Literal["query", "document"]) -> np.ndarray:
    """Embed with the Gemini API in batches. Vectors come back normalized."""
    from google import genai  # only needed in Gemini mode
    from google.genai import types

    global _gemini_client
    if _gemini_client is None:
        _gemini_client = genai.Client()  # reads GEMINI_API_KEY from the environment

    vectors = []
    for start in range(0, len(texts), GEMINI_BATCH_SIZE):
        batch = texts[start:start + GEMINI_BATCH_SIZE]
        # One Content per text, so each gets its own vector. A plain list of strings
        # would be merged into ONE embedding for the whole batch.
        contents = [types.Content(parts=[types.Part(text=_gemini_format(text, kind))]) for text in batch]
        response = _gemini_embed_batch(contents)
        if len(response.embeddings) != len(batch):
            raise EmbeddingError(f"Gemini returned {len(response.embeddings)} vectors for {len(batch)} texts")
        vectors.extend(embedding.values for embedding in response.embeddings)
    return np.array(vectors, dtype=np.float32)


def _gemini_embed_batch(contents: list):
    """One embed_content call, waiting and retrying when the per-minute quota runs out (429)."""
    from google.genai import errors

    for attempt in range(1, GEMINI_MAX_ATTEMPTS + 1):
        try:
            return _gemini_client.models.embed_content(model=GEMINI_EMBEDDING_MODEL, contents=contents)
        except errors.ClientError as err:
            if err.code != 429 or attempt == GEMINI_MAX_ATTEMPTS:
                raise
            # Gemini says how long to wait, e.g. "retryDelay": "42s" (same idea as server_delay in llm.py)
            delay = next((float(d["retryDelay"].rstrip("s")) for d in (err.details or {}).get("error", {}).get("details", [])
                          if d.get("@type", "").endswith("RetryInfo")), 60.0)
            time.sleep(min(delay + 1, 90))


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """How similar two embeddings are: 1.0 same direction, 0 unrelated, -1.0 opposite."""

    return float(np.dot(a, b) / ((np.linalg.norm(a)) * np.linalg.norm(b)))



def search(question: str, chunks: list[Chunk], vectors: np.ndarray, k: int = 3) -> list[tuple[float, Chunk]]:
    """The k chunks most similar to the question, best first, with their scores."""
    query = embed([question], kind="query")[0]
    scored = [(cosine_similarity(query, vector), chunk) for vector, chunk in zip(vectors, chunks)]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:k]


CHROMA_DIR = Path("data") / "chroma"


def chroma_dir() -> Path:
    """The index folder for the current embedder: vectors from different models can't share one."""
    return CHROMA_DIR if embedding_backend() == "local" else Path("data") / "chroma_gemini"
COLLECTION = "pages"


def build_index(chunks: list[Chunk], vectors: np.ndarray, path: Path | None = None):
    """Store the chunks and their embeddings in Chroma, replacing any old index.

    Rebuilt every time so it can never go stale after a chunking change. The default
    folder depends on the embedder (data/chroma or data/chroma_gemini).
    """
    import chromadb  # slow import, so only when needed
    from chromadb.config import Settings

    path = path or chroma_dir()
    client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    # Chroma's default distance is L2; ask for cosine to match cosine_similarity()
    # The model name is stored so load_index() can refuse an index made by another embedder
    collection = client.create_collection(COLLECTION, configuration={"hnsw": {"space": "cosine"}},
                                          metadata={"embedding_model": embedding_model_name()})
    collection.add(
        ids=[f"{chunk.url}#{chunk.number}" for chunk in chunks],
        embeddings=vectors.tolist(),
        documents=[chunk.text for chunk in chunks],
        metadatas=[{"url": chunk.url, "number": chunk.number} for chunk in chunks],
    )
    return collection


def load_index(path: Path | None = None):
    """Open an index saved by build_index, without rebuilding it.

    Raises EmbeddingError if there is no index, or if it was built with a different
    embedding model than the current one (its vectors couldn't be compared with queries).
    """
    import chromadb  # slow import, so only when needed
    from chromadb.config import Settings

    path = path or chroma_dir()
    if not path.exists():
        raise EmbeddingError(f"No index at {path}. Build one with: python -m finance_qa.cli build-index")
    client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
    if COLLECTION not in [c.name for c in client.list_collections()]:
        raise EmbeddingError(f"No {COLLECTION!r} collection in {path}. Rebuild it with build-index")
    collection = client.get_collection(COLLECTION)
    built_with = (collection.metadata or {}).get("embedding_model")
    if built_with != embedding_model_name():
        raise EmbeddingError(f"The index in {path} was built with {built_with!r}, but the current model is "
                             f"{embedding_model_name()!r}. Rebuild it with build-index")
    return collection


def chroma_search(question: str, collection, k: int = 3) -> list[tuple[float, Chunk]]:
    """Same as search(), but Chroma finds the nearest chunks."""
    query = embed([question], kind="query")[0]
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
