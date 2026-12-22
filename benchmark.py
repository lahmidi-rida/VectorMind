import json,sys
from time import perf_counter
from statistics import median
from workspace import samples
from retrieval import build

CASES = [
    ("replay committed entries after crash","recovery.md"),
    ("restoring the last snapshot before serving reads","recovery.md"),
    ("consistent snapshot log position","checkpoints.md"),
    ("bound the amount of log replay","checkpoints.md"),
    ("majority intersection","quorum.md"),
    ("how are accepted values discovered","quorum.md"),
    ("failed deployment canary","rollout.md"),
    ("avoid traffic before startup finishes","rollout.md"),
    ("partially filled maker queue","orders.md"),
    ("unfilled market volume","orders.md"),
    ("交易费用","fees.md"),
    ("minimum output price protection","fees.md"),
    ("How do I restart a broken database copy?","recovery.md"),
    ("如何恢复崩溃的副本","recovery.md"),
    ("Que devient un ordre au marché non exécuté ?","orders.md"),
    ("prevent requests reaching an unready service","rollout.md")
]

def evaluate(method):
    rows = samples()
    start = perf_counter()
    idx = build(rows,method)
    elapsed = perf_counter()-start
    ranks,times = [],[]
    for question,expected in CASES:
        for trial in range(4):
            start = perf_counter()
            hits = idx.search(question,3)
            if trial:
                times.append((perf_counter()-start)*1000)
        ranks.append(next((i for i,h in enumerate(hits,1) if h[1]==expected),0))
    return dict(method=method,top1=ranks.count(1)/len(ranks),
        hit3=sum(bool(r) for r in ranks)/len(ranks),
        mrr=sum(1/r for r in ranks if r)/len(ranks),
        ms=round(median(times),4),build_ms=round(elapsed*1000,3),ranks=ranks)

def report(methods):
    return dict(cases=CASES,results=[evaluate(m) for m in methods])

if __name__=="__main__":
    print(json.dumps(report(sys.argv[1:] or ["bm25","cosine","original"]),indent=2))
