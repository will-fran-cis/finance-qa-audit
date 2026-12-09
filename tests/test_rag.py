"""Retrieval math and chunking. No model download: these use hand-made vectors and text."""
import numpy as np
import pytest

from finance_qa.rag import CHUNK_WORDS_LIMIT, chunk_text, cosine_similarity


def test_cosine_same_direction_is_one():
    # Different lengths, same direction: only the direction should count
    assert cosine_similarity(np.array([1, 2]), np.array([2, 4])) == pytest.approx(1.0)


def test_cosine_right_angle_is_zero():
    assert cosine_similarity(np.array([1, 0]), np.array([0, 1])) == pytest.approx(0.0)


def test_cosine_opposite_is_minus_one():
    assert cosine_similarity(np.array([1, 0]), np.array([-3, 0])) == pytest.approx(-1.0)


def test_chunks_start_with_title_and_stay_under_limit():
    text = "Opening a TFSA\n" + "\n".join(f"Paragraph {n} " + "word " * 40 for n in range(10))
    chunks = chunk_text(text)
    assert len(chunks) > 1
    assert all(chunk.startswith("Opening a TFSA\n") for chunk in chunks)
    assert all(len(chunk.split()) <= CHUNK_WORDS_LIMIT for chunk in chunks)
