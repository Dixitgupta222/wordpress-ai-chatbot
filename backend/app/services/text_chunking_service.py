"""Split website text into ordered, overlapping text chunks."""

import re


DEFAULT_CHUNK_SIZE = 500
DEFAULT_OVERLAP = 75
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_PARAGRAPH_BOUNDARY = re.compile(r"\n\s*\n+")
_WHITESPACE = re.compile(r"\s+")


def _split_long_sentence(sentence: str, chunk_size: int) -> list[str]:
    """Split an oversized sentence at word boundaries where possible."""
    words = sentence.split()
    pieces: list[str] = []
    current_words: list[str] = []

    for word in words:
        candidate = " ".join((*current_words, word))
        if current_words and len(candidate) > chunk_size:
            pieces.append(" ".join(current_words))
            current_words = [word]
        else:
            current_words.append(word)

        # A single word longer than the target is kept intact.
        if len(current_words) == 1 and len(current_words[0]) > chunk_size:
            pieces.append(current_words.pop())

    if current_words:
        pieces.append(" ".join(current_words))

    return pieces


def _overlap_suffix(text: str, overlap: int, available: int) -> str:
    """Take a whole-word suffix near the requested overlap size."""
    target = min(overlap, available)
    if target <= 0:
        return ""

    suffix_words: list[str] = []
    for word in reversed(text.split()):
        candidate = " ".join((word, *reversed(suffix_words)))
        if len(candidate) > target:
            break
        suffix_words.append(word)

    return " ".join(reversed(suffix_words))


def chunk_text(
    content: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> list[str]:
    """Return ordered text chunks, preferring paragraph and sentence edges.

    ``chunk_size`` includes overlap where possible. An individual word longer
    than the target is preserved intact, so that exceptional chunk can exceed
    the target size.
    """
    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError("Chunk size must be a positive integer.")
    if isinstance(overlap, bool) or not isinstance(overlap, int) or overlap < 0:
        raise ValueError("Overlap must be a non-negative integer.")
    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")
    if not isinstance(content, str):
        raise TypeError("Content must be a string.")

    normalized_content = content.strip()
    if not normalized_content:
        return []

    paragraphs = [
        _WHITESPACE.sub(" ", paragraph).strip()
        for paragraph in _PARAGRAPH_BOUNDARY.split(normalized_content)
    ]
    paragraphs = [paragraph for paragraph in paragraphs if paragraph]

    units: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= chunk_size:
            units.append(paragraph)
            continue

        for sentence in _SENTENCE_BOUNDARY.split(paragraph):
            sentence = sentence.strip()
            if not sentence:
                continue
            if len(sentence) <= chunk_size:
                units.append(sentence)
            else:
                new_content_size = max(1, chunk_size - overlap)
                units.extend(_split_long_sentence(sentence, new_content_size))

    chunks: list[str] = []
    current = ""

    for unit in units:
        candidate = f"{current} {unit}" if current else unit
        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)
        available_overlap = chunk_size - len(unit) - (1 if len(unit) < chunk_size else 0)
        suffix = _overlap_suffix(current, overlap, available_overlap)
        current = f"{suffix} {unit}" if suffix else unit

    if current:
        chunks.append(current)

    # Keep the first occurrence and its order when the source repeats content.
    return list(dict.fromkeys(chunk for chunk in chunks if chunk.strip()))
