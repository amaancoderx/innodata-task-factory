"""Variation guard: reject batches where two tasks are the same task reworded.

Two specs conflict when they share a variation axis, touch the same novel identifier, or their
summaries are too similar (token Jaccard after removing stop words and repository vocabulary).
"""

from __future__ import annotations

import itertools
import re

from .records import Record

STOP = set("""a an the and or of to in on for with by is are be as at it its this that from when
which into new option options command commands click value values user users can should must
not no if then so such each any all their they them""".split())


def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z_]{3,}", text.lower()) if w not in STOP}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def check(records: list[Record], max_jaccard: float) -> dict:
    pairs, violations = [], []
    for a, b in itertools.combinations(records, 2):
        sim = round(jaccard(tokens(a.summary), tokens(b.summary)), 3)
        pairs.append({"a": a.id, "b": b.id, "summary_jaccard": sim})
        if a.axis == b.axis:
            violations.append(f"{a.id} and {b.id} share axis {a.axis}")
        if sim > max_jaccard:
            violations.append(f"{a.id} and {b.id} summaries too similar ({sim})")
        if set(a.novel_identifiers) & set(b.novel_identifiers):
            violations.append(f"{a.id} and {b.id} introduce the same identifier")
    return {
        "axes": {r.id: r.axis for r in records},
        "kinds": {r.id: r.kind for r in records},
        "pairs": pairs,
        "max_pair_jaccard": max((p["summary_jaccard"] for p in pairs), default=0.0),
        "violations": violations,
    }
