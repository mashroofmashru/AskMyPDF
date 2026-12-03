"""Document summary and starter-question generation. Failures are non-fatal."""

from __future__ import annotations

import json
import logging
from typing import Sequence

from app.services.llm import LLM
from app.services.pdf_parser import PageText

logger = logging.getLogger(__name__)

SUMMARY_CHAR_BUDGET = 12_000
MAX_STARTERS = 4

SUMMARY_SYSTEM_PROMPT = (
    "You summarize documents. Reply with JSON only, no prose, in this shape: "
    '{"summary": "<3 to 4 sentence summary>", "starter_questions": ["<question>", "<question>", "<question>", "<question>"]}. '
    "Starter questions must be answerable from the text provided. Use only that text."
)


def build_excerpt(pages: Sequence[PageText], budget: int = SUMMARY_CHAR_BUDGET) -> str:
    """Concatenate page text, tagged with page numbers, until the character budget is used up."""
    separator = "\n\n"
    parts: list[str] = []
    used = 0  # characters in the output so far, including separators
    for page in pages:
        if not page.text:
            continue
        block = f"[p. {page.page}]\n{page.text}"
        sep = len(separator) if parts else 0
        room = budget - used - sep
        if room <= 0:
            break
        if len(block) > room:
            parts.append(block[:room])
            break
        parts.append(block)
        used += sep + len(block)
    return separator.join(parts)


def parse_summary(raw: str) -> tuple[str, list[str]]:
    """Extract ``(summary, starter_questions)`` from the model's JSON reply. Empty values if it is malformed."""
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        return "", []
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return "", []
    if not isinstance(data, dict):
        return "", []

    summary = data.get("summary")
    summary_text = summary.strip() if isinstance(summary, str) else ""
    raw_questions = data.get("starter_questions")
    questions: list[str] = []
    if isinstance(raw_questions, list):
        questions = [q.strip() for q in raw_questions if isinstance(q, str) and q.strip()][:MAX_STARTERS]
    return summary_text, questions


async def make_summary(llm: LLM, pages: Sequence[PageText]) -> tuple[str, list[str]]:
    """Ask the LLM for a summary and starter questions. Failure returns empty values instead of raising."""
    excerpt = build_excerpt(pages)
    if not excerpt:
        return "", []
    try:
        raw = await llm.complete(SUMMARY_SYSTEM_PROMPT, f"DOCUMENT TEXT:\n{excerpt}")
    except Exception:
        logger.warning("Summary generation failed; continuing without it", exc_info=True)
        return "", []
    return parse_summary(raw)
