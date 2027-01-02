"""Reusable text ingestion and normalization helpers for low-resource languages."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Iterable

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class FilterResult:
    text: str
    matches: tuple[str, ...]


def strip_social_noise(text: str, remove_emoji: bool) -> str:
    result = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "@" and (i == 0 or not word_char(text[i - 1])):
            end = i + 1
            while end < len(text) and (word_char(text[end]) or text[end] in ".-"):
                end += 1
            if end > i + 1:
                result.append(" ")
                i = end
                continue
        if remove_emoji and unicodedata.category(ch) == "So":
            result.append(" ")
            i += 1
            while i < len(text) and (
                text[i] in "\ufe0e\ufe0f\u200d" or "🏻" <= text[i] <= "🏿"
            ):
                i += 1
            continue
        result.append(ch)
        i += 1
    return "".join(result)


def clean_text(text: str, *, remove_emoji: bool = True) -> str:
    """Normalize Unicode and social-media noise without stripping language letters.

    NFC preserves meaningful orthography such as ä, ö, ɛ and ɔ. Removed symbols (So) and
    their emoji modifiers separate adjacent words. Keep vowel marks intact.
    """
    text = unicodedata.normalize("NFC", str(text))
    text = URL_RE.sub(" ", text)
    text = strip_social_noise(text, remove_emoji)
    # Keep a hashtag's word, dropping only its marker.
    text = re.sub(r"(?<!\w)#", "", text)
    return WHITESPACE_RE.sub(" ", text).strip()


def word_char(ch: str) -> bool:
    """Include combining marks that Python's regex word class omits."""
    return ch.isalnum() or ch == "_" or unicodedata.category(ch).startswith("M")


def apply_filter_terms(
    text: str, terms: Iterable[str], mode: str = "mask"
) -> FilterResult:
    """Apply a caller-supplied lexicon; never assumes a built-in Nuer word list.

    mode is ``mask`` (replace matched terms), ``exclude`` (return empty text if
    any term matches), or ``keep`` (report matches but leave text unchanged).
    Matching is case-insensitive and whole-term based.
    """
    if mode not in {"mask", "exclude", "keep"}:
        raise ValueError("mode must be one of: mask, exclude, keep")
    canonical = unicodedata.normalize("NFC", text)
    names = {}
    for raw in terms:
        term = unicodedata.normalize("NFC", str(raw).strip())
        if term:
            names.setdefault(term.lower(), term)
    spans = []
    for term in names.values():
        # Look ahead so a repeated phrase can overlap itself.
        for match in re.finditer(f"(?=({re.escape(term)}))", canonical, re.IGNORECASE):
            start, end = match.span(1)
            if start and word_char(canonical[start - 1]):
                continue
            if end < len(canonical) and word_char(canonical[end]):
                continue
            spans.append((start, end, term))
    spans.sort(key=lambda hit: (hit[0], -hit[1]))
    matches = [term for _, _, term in spans]
    output = text
    if mode == "mask" and spans:
        # Mask the union once. Never scan replacement labels for new hits.
        pieces = []
        cursor = 0
        for start, end, _ in spans:
            if start >= cursor:
                pieces.extend((canonical[cursor:start], "[FILTERED]"))
            cursor = max(cursor, end)
        pieces.append(canonical[cursor:])
        output = "".join(pieces)
    if mode == "exclude" and matches:
        output = ""
    return FilterResult(text=output, matches=tuple(matches))


def make_record(
    raw: dict[str, Any],
    *,
    language_code: str,
    source: str = "local_file",
    filter_terms: Iterable[str] = (),
    filter_mode: str = "mask",
    remove_emoji: bool = True,
) -> dict[str, Any]:
    """Convert an input object to the shared JSONL record schema."""
    raw_text = str(raw.get("raw_text", raw.get("text", "")))
    cleaned = clean_text(raw_text, remove_emoji=remove_emoji)
    filtered = apply_filter_terms(cleaned, filter_terms, filter_mode)
    original_metadata = (
        raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    )
    annotations = (
        raw.get("annotations") if isinstance(raw.get("annotations"), dict) else {}
    )
    metadata = {"source": source, **original_metadata}
    return {
        "id": str(raw.get("id") or ""),
        "language_code": language_code,
        "raw_text": raw_text,
        "cleaned_text": filtered.text,
        "english_translation": raw.get("english_translation"),
        "annotations": {
            "sentiment": annotations.get("sentiment"),
            "toxicity_score": annotations.get("toxicity_score"),
            "is_hate_speech": annotations.get("is_hate_speech"),
        },
        "metadata": metadata,
        "filter_matches": list(filtered.matches),
        "excluded": filter_mode == "exclude" and bool(filtered.matches),
    }
