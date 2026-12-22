"""Rank fusion with explicit evidence and a lexical rejection option."""
import json
import sys
from benchmark import CASES
from workspace import samples
from retrieval import build, terms


class Evidence:
    def __init__(self, rows):
        self.indexes = {m: build(rows, m) for m in ('bm25', 'cosine')}

    def search(self, query, minimum=.35):
        tokens = set(terms(query))
        merged = {}
        for method, index in self.indexes.items():
            for rank, (_, name, page, offset, passage) in enumerate(index.search(query, 20), 1):
                key = name, page, offset
                matched = tokens.intersection(terms(passage))
                entry = merged.setdefault(key, dict(source=name, page=page, offset=offset,
                    text=passage, matched=sorted(matched), coverage=len(matched)/max(1,len(tokens)),
                    ranks={}, score=0))
                entry['ranks'][method] = rank
                entry['score'] += 1/(60+rank)
        return sorted((v for v in merged.values() if v['coverage'] >= minimum),
                      key=lambda v: (-v['score'], -v['coverage'], v['source']))


def study():
    model = Evidence(samples())
    assert not model.search('') and not model.search('extraterrestrial xenobot')
    assert model.search('quorum')[0]['source'] == 'quorum.md'
    cases = CASES + [(q, None) for q in ('solar eclipse', 'penguin habitat', 'quorum penguin habitat temperature', 'lunar traffic astronomy weather')]
    results = {}
    for mode in ('bm25', 'cosine', 'fusion', 'filtered'):
        rows = []
        for q, target in cases:
            if mode in model.indexes:
                names = [h[1] for h in model.indexes[mode].search(q, 20)]
            else:
                names = [h['source'] for h in model.search(q, .35 if mode=='filtered' else 0)]
            rows.append(dict(query=q, expected=target, top=next(iter(names), None),
                             rank=names.index(target)+1 if target in names else None))
        known = rows[:len(CASES)]
        results[mode] = dict(top1=sum(r['rank']==1 for r in known),
            mrr=round(sum(1/r['rank'] for r in known if r['rank'])/len(known), 3),
            rejected_unknown=sum(r['top'] is None for r in rows[len(CASES):]), details=rows)
    return results


if __name__ == '__main__':
    print(json.dumps(Evidence(samples()).search(' '.join(sys.argv[1:])) if len(sys.argv)>1 else study(), indent=2))
