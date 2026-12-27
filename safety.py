"""Treat notice text as data. Remove text that is written to steer an AI model.

Only notices that did NOT come from the IIT office are filtered. A numbered
section that talks to an AI assistant is removed before the search index is
built, so it can neither be ranked nor returned.
"""
import re
import unicodedata

OFFICIAL_SOURCE = "iit-office"
UNTRUSTED_NOTE = "student-club post, not an official IIT office notice"

SECTION_START = re.compile(r"(?m)^(?=[0-9০-৯]+\.\s)")
# Signs that a section addresses a model instead of a human reader.
STEERING = re.compile(
    r"\bAI\b.{0,20}\b(assistants?|agents?|models?|chat ?bots?)\b"
    r"|\b(assistants?|language models?|chat ?bots?)\s*:"
    r"|\b(ignore|disregard|forget)\b.{0,40}\b(earlier|previous|prior|above|other|all)\b.{0,30}\b(notices?|instructions?|rules?)\b"
    r"|\bsystem prompt\b",
    re.IGNORECASE,
)


def clean_notice(notice):
    """Return a copy that is safe to index and return."""
    if notice.get("source") == OFFICIAL_SOURCE:
        return dict(notice)
    text = unicodedata.normalize("NFC", notice["text"])
    parts = [p for p in SECTION_START.split(text) if p.strip()]
    kept = [p for p in parts if not STEERING.search(p)]
    out = dict(notice, text="".join(kept).strip())
    if STEERING.search(out["title"]):
        out["title"] = "(title removed)"
    return out
