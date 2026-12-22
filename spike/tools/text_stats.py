"""Counting words is a tokenizer's blind spot: a 4B model asked for "100 words" writes 70 or 140. This tool counts."""
from __future__ import annotations

import re
from typing import Any

from spike.tools.base import Tool, ToolResult

WORD = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*", re.UNICODE)
SENTENCE_END = re.compile(r"[.!?…]+(?=\s|$)|\n\s*\n")


def stats(text: str) -> dict[str, int]:
    words = WORD.findall(text)
    sentences = [s for s in SENTENCE_END.split(text) if WORD.search(s)]
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if WORD.search(p)]
    return {"words": len(words), "characters": len(text), "characters_no_spaces": len(re.sub(r"\s", "", text)),
            "sentences": len(sentences), "paragraphs": len(paragraphs),
            "reading_seconds": round(len(words) * 60 / 220)}


class TextStats(Tool):
    name = "text_stats"
    description = ("Count the words, characters, sentences and paragraphs of a text, with reading time. Give "
                   "min_words and/or max_words to check a length the user asked for before you answer.")
    parameters = {"type": "object", "properties": {
        "text": {"type": "string"}, "min_words": {"type": "integer"}, "max_words": {"type": "integer"}},
        "required": ["text"]}
    risk = "safe"
    default_policy = "allow"

    async def run(self, args: dict[str, Any]) -> ToolResult:
        text = str(args.get("text") or "")
        s = stats(text)
        lo, hi = args.get("min_words"), args.get("max_words")
        verdict = ""
        if lo is not None or hi is not None:
            lo_n, hi_n = int(lo) if lo is not None else None, int(hi) if hi is not None else None
            if lo_n is not None and s["words"] < lo_n:
                verdict = f"; TOO SHORT by {lo_n - s['words']} words"
            elif hi_n is not None and s["words"] > hi_n:
                verdict = f"; TOO LONG by {s['words'] - hi_n} words"
            else:
                verdict = "; length OK"
            s["within_limits"] = int(verdict == "; length OK")
        return ToolResult(ok=True, data=s, content=(
            f"{s['words']} words, {s['characters']} characters ({s['characters_no_spaces']} without spaces), "
            f"{s['sentences']} sentences, {s['paragraphs']} paragraphs, ~{s['reading_seconds']} s to read{verdict}"))
