"""Audit lexical support without interpreting ranking scores as confidence."""
import re
from retrieval import terms


def screen(question, hits, minimum=0):
    query = set(terms(question))
    kept, details = [], []
    for hit in hits:
        matched = query.intersection(terms(hit[-1]))
        coverage = len(matched) / max(len(query), 1)
        if coverage >= minimum:
            kept.append(hit)
            details.append(dict(matched=sorted(matched), missing=sorted(query-matched),
                                coverage=coverage))
    return dict(hits=kept, support=details, excluded=len(hits)-len(kept),
                minimum=minimum)


def citations_valid(answer, count):
    """Validate reference numbers only, never infer entailment."""
    refs = re.findall(r"\[([^\]]*)\]", answer)
    return bool(refs) and all(re.fullmatch(r"[1-9][0-9]{0,5}", ref)
                              and int(ref) <= count for ref in refs)
