"""Deterministic chunking strategies for knowledge-base articles."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from typing import Any, Mapping


_HEADING = re.compile(r"(?m)^(#{1,6}\s+.+)$")


@dataclass(frozen=True)
class Chunk:
    id: str
    article_id: str
    language: str
    topic_id: str
    position: int
    text: str


def _validate_window(size: int, overlap: int) -> None:
    if size < 1:
        raise ValueError("Chunk size must be at least 1.")
    if overlap < 0 or overlap >= size:
        raise ValueError("Chunk overlap must be non-negative and smaller than size.")


def _chunk_id(article_id: str, position: int, strategy: str, text: str) -> str:
    digest = hashlib.sha256(
        f"{article_id}\0{position}\0{strategy}\0{text}".encode("utf-8")
    ).hexdigest()
    return str(uuid.UUID(digest[:32]))


def _make_chunk(
    article: Mapping[str, Any], position: int, strategy: str, text: str
) -> Chunk:
    article_id = article["id"]
    return Chunk(
        id=_chunk_id(article_id, position, strategy, text),
        article_id=article_id,
        language=article["language"],
        topic_id=article["topic_id"],
        position=position,
        text=text,
    )


def _split_text(text: str, size: int, overlap: int) -> list[str]:
    _validate_window(size, overlap)
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks


def chunk_fixed_size(
    article: Mapping[str, Any], *, size: int = 600, overlap: int = 100
) -> list[Chunk]:
    """Split an article body into deterministic, overlapping character windows."""
    texts = _split_text(article["body"], size, overlap)
    return [
        _make_chunk(article, position, "fixed", text)
        for position, text in enumerate(texts)
    ]


def chunk_by_heading(
    article: Mapping[str, Any], *, size: int = 600, overlap: int = 100
) -> list[Chunk]:
    """Keep Markdown sections intact where possible, splitting oversized sections."""
    _validate_window(size, overlap)
    body = article["body"]
    matches = list(_HEADING.finditer(body))
    sections: list[str] = []
    if not matches:
        sections = [body] if body else []
    else:
        if body[: matches[0].start()].strip():
            sections.append(body[: matches[0].start()].strip())
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
            sections.append(body[match.start() : end].strip())

    chunks = []
    for section in sections:
        pieces = _split_text(section, size, overlap)
        for piece in pieces:
            chunks.append(_make_chunk(article, len(chunks), "heading", piece))
    return chunks
