"""Pair source retrieval with rejection on deliberately overlapping negatives."""
import json
from benchmark import CASES
from evidence import screen
from retrieval import build
from workspace import samples

UNKNOWN = [
    "quorum election timeout milliseconds", "checkpoint compression algorithm",
    "replay log encryption keys", "canary deployment percentage",
    "market order cancellation deadline", "input asset fee percentage",
    "replica startup memory limit", "snapshot file format",
    "how much does replication cost", "traffic volume by city",
    "minimum output tax rate", "how many nodes failed",
    "majority quorum size for seven nodes", "log replay speed",
    "market orders per second", "solar eclipse",
]


def audit(method):
    index = build(samples(), method)
    cases = CASES + [(q, None) for q in UNKNOWN]
    raw = [(q, target, index.search(q, 5)) for q, target in cases]
    report = []
    for minimum in (0, .25, .5, .75, 1):
        rows = []
        for question, target, hits in raw:
            selected = screen(question, hits, minimum)["hits"]
            top = selected[0][1] if selected else None
            rows.append(dict(question=question, expected=target, top=top))
        known, unknown = rows[:len(CASES)], rows[len(CASES):]
        report.append(dict(minimum=minimum,
                           correct=sum(r["top"] == r["expected"] for r in known),
                           missed=sum(r["top"] is None for r in known),
                           rejected=sum(r["top"] is None for r in unknown),
                           rows=rows))
    return report


if __name__ == "__main__":
    print(json.dumps({m: audit(m) for m in ("bm25", "cosine", "original")}, indent=2))
