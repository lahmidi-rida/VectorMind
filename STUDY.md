# When should a search assistant decline to answer?

## Implemented

Two existing retrievers rank passages. Reciprocal rank fusion adds 1/(60 + rank) per matching retriever. The optional filter requires at least 35% of distinct query terms to appear in a passage. Search results expose terms, source, page, passage and ranks.

## Run from this directory

Use Python 3.11+ with the standard library.

```sh
python study.py
```

Try `python study.py "replay committed entries after crash"`. Use `Evidence(rows)` from study.py with workspace passage tuples to query another collection.

## Recorded findings

All four variants got 12 of 16 known sources first. Filtering rejected all four unsupported probes versus two for unfiltered fusion. Mean reciprocal rank on known queries fell from 0.766 to 0.750. This tiny lexical test does not measure generated answer quality.

## Tested and unverified

The study checked empty input, unrelated terms and quorum retrieval. All three original engine tests passed. The web suite was blocked by missing FastAPI and the pytest runner was unavailable.

Inspect [the implementation](study.py) and [the recorded output](study.json). This study is a separate command-line entry point. The original dashboard does not run it.

## Proposed only

Label independent multilingual queries, tune rejection on a validation split and measure citation support on held-out PDFs.
