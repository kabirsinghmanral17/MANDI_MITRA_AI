"""Lightweight local RAG over the project's crop guides and added knowledge files.

The retriever deliberately returns source-labelled excerpts. It does not invent
citations or claim that built-in guidance is an official government document.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{1,}|[ऀ-ॿ]{2,}", re.UNICODE)


def _tokens(text: str) -> list[str]:
    return [token.casefold() for token in TOKEN_RE.findall(text or "")]


@dataclass
class KnowledgeChunk:
    source: str
    title: str
    text: str
    crop: str | None = None


class KnowledgeRetriever:
    """BM25-lite retrieval that runs locally without an external vector service."""

    def __init__(self, knowledge_dir: Path):
        self.knowledge_dir = knowledge_dir
        self._chunks: list[KnowledgeChunk] = []
        self.reload()

    def reload(self) -> None:
        self._chunks = []
        if not self.knowledge_dir.exists():
            return
        for path in sorted(self.knowledge_dir.glob("*")):
            if path.name.lower() == "readme.md":
                continue
            if path.suffix.lower() == ".json":
                self._load_json(path)
            elif path.suffix.lower() in {".md", ".txt"}:
                self._load_text(path)
            elif path.suffix.lower() == ".pdf":
                self._load_pdf(path)

    def _load_json(self, path: Path) -> None:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if isinstance(payload, dict):
            for crop, guide in payload.items():
                if not isinstance(guide, dict):
                    continue
                sections = [f"Crop: {crop}"]
                for key, value in guide.items():
                    label = key.replace("_", " ").title()
                    if isinstance(value, list):
                        value = "; ".join(str(item) for item in value)
                    sections.append(f"{label}: {value}")
                self._chunks.append(KnowledgeChunk(
                    source=path.name,
                    title=f"{crop} field guide",
                    text="\n".join(sections),
                    crop=str(crop),
                ))

    def _load_text(self, path: Path) -> None:
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            return
        # Split on headings/paragraph boundaries so retrieved evidence stays focused.
        parts = re.split(r"\n\s*\n|(?=^#{1,3}\s)", raw, flags=re.MULTILINE)
        for index, part in enumerate(parts):
            text = part.strip()
            if len(text) < 40:
                continue
            title = next((line.lstrip("# ").strip() for line in text.splitlines() if line.strip()), path.stem)
            self._chunks.append(KnowledgeChunk(path.name, title[:120], text[:5000]))

    def _load_pdf(self, path: Path) -> None:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            for page_number, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                if len(text) < 40:
                    continue
                paragraphs = re.split(r"\n\s*\n", text)
                for index, paragraph in enumerate(paragraphs):
                    paragraph = paragraph.strip()
                    if len(paragraph) >= 40:
                        self._chunks.append(KnowledgeChunk(
                            source=f"{path.name} · page {page_number}",
                            title=f"{path.stem} · page {page_number} · section {index + 1}",
                            text=paragraph[:5000],
                        ))
        except (ImportError, OSError, ValueError):
            # PDF support is optional at runtime; Markdown/text/JSON retrieval remains available.
            return

    def retrieve(self, query: str, crop_hint: str | None = None, limit: int = 5) -> list[dict[str, Any]]:
        query_tokens = set(_tokens(query))
        if crop_hint:
            query_tokens.update(_tokens(crop_hint))
        if not query_tokens or not self._chunks:
            return []

        docs_tokens = [_tokens(chunk.text + " " + chunk.title) for chunk in self._chunks]
        df: dict[str, int] = {}
        for tokens in docs_tokens:
            for token in set(tokens):
                df[token] = df.get(token, 0) + 1
        total_docs = max(1, len(self._chunks))
        scored: list[tuple[float, KnowledgeChunk]] = []
        for chunk, tokens in zip(self._chunks, docs_tokens):
            counts: dict[str, int] = {}
            for token in tokens:
                counts[token] = counts.get(token, 0) + 1
            score = 0.0
            for token in query_tokens:
                freq = counts.get(token, 0)
                if not freq:
                    continue
                idf = math.log(1 + (total_docs - df.get(token, 0) + 0.5) / (df.get(token, 0) + 0.5))
                score += idf * (freq * 2.2) / (freq + 1.2)
            if crop_hint and chunk.crop and chunk.crop.casefold() == crop_hint.casefold():
                score += 3.0
            if score > 0:
                scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "source": chunk.source,
                "title": chunk.title,
                "crop": chunk.crop,
                "excerpt": chunk.text[:1800],
                "relevance_score": round(score, 3),
            }
            for score, chunk in scored[: max(1, min(limit, 8))]
        ]

    @property
    def document_count(self) -> int:
        return len(self._chunks)
