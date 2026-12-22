# VectorMind

**Offline demo** · [Open Offline-Studio.html](Offline-Studio.html) in a browser. Search six documents, compare rankings and import local text. This self-contained snapshot uses saved report data. Browser changes are temporary. The original report and command-line tools remain available.

**Rank fusion study** · [When should a search assistant decline to answer?](STUDY.md) · [Recorded results](study.json)

A local document search workbench for comparing retrieval methods. Upload a paper, ask a question and inspect the original page, passage and ranking score. Optional local generation uses numbered evidence so you can check each claim.

**Research question** — Does adding character features and a low-rank representation improve retrieval of paraphrased technical questions over simple word matching?

![Measured retrieval results on six sample documents](assets/results.svg)

## How often should search return nothing?

Search for **quorum election timeout milliseconds**. The quorum note contains the word quorum but gives no timeout. In the local web app, switch **Minimum term overlap** from Off to 75% and repeat. Expand any retained result to inspect matched and missing terms. The standalone HTML snapshot uses a separate browser implementation and does not include this filter.

![Correct sources and unsupported queries rejected across five thresholds](assets/overlap.svg)

| Minimum overlap | Correct first source / 16 | Supported queries with no result / 16 | Unsupported queries rejected / 16 |
|---|---:|---:|---:|
| Off | 14 | 1 | 1 |
| 25% | 12 | 4 | 1 |
| 50% | 11 | 5 | 6 |
| 75% | 9 | 7 | 15 |
| 100% | 6 | 10 | 16 |

The original ranker retrieves five candidates. Each passage must contain the selected fraction of distinct query terms, including common words. The default is off to preserve paraphrase recall. At 75% the filter discards seven supported queries. Even perfect lexical overlap cannot establish that a passage answers a question.

Run `python audit.py` for [all three rankers and individual predictions](audit.json). The 16 original questions and 16 hand-written negatives use the same six notes. A rejection means zero retained passages. These are illustrative cases, not a held-out estimate of general performance. The [earlier rank fusion study](STUDY.md) uses a different set of four negatives.

For optional Ollama answers, filtering precedes generation. If a selected document lacks a match, the app returns the available passages and skips generation. It also withholds generated text with missing or out-of-range citation numbers. Checking numbers cannot verify that a source supports a claim. Tests mock the model response.

## Try it

On Windows with Python 3.12 installed, run **Start-VectorMind.cmd**. The launcher creates a virtual environment and installs the web dependencies on first use. Open [the workspace](http://127.0.0.1:8765) and keep the terminal open. Press Ctrl+C to stop.

For manual setup on Windows, macOS or Linux, create and activate a Python 3.12 environment, then run

```sh
python -m pip install -r requirements-web.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8765
```

1. In **Search**, select **Replica crash recovery**. Compare the first passage against the checkpoint note. A score measures method-specific relevance. Scores are not probabilities or comparable across methods.
2. In **Documents**, add a text PDF, Markdown or UTF-8 text file. Check the page and zero-based passage offset in search results. Duplicate filenames are rejected.
3. In **Benchmarks**, run the comparison and inspect individual misses. Export JSON to reproduce or analyze the run. Only the bundled documents enter this evaluation.

For an offline sample, open [the static report](sample-report.html) in a browser. The original command `python dashboard.py docs "majority quorum"` creates a separate report.html containing retrieved text. Keep reports with private passages out of Git.

## Measured results

| Method | First result correct | Hit@3 | MRR@3 |
|---|---:|---:|---:|
| Word + character TF-IDF, SVD and diversity reranking | 14/16 | 93.75% | 0.896 |
| BM25 | 12/16 | 75% | 0.750 |
| Term frequency cosine | 12/16 | 75% | 0.750 |

[Raw ranks, expected sources and timings](results.json) · [Questions and scoring code](benchmark.py)

Run `python benchmark.py` from the repository root. Each of 16 hand-written queries has one expected source among six short notes. Each method runs one warm-up and three timed searches per query. Latency is the median of 48 timed searches. Build time includes lazy imports. Hit@3 counts queries with the target in the first three results. MRR@3 averages the reciprocal rank and assigns zero to a miss.

The combined method found the recovery note for “How do I restart a broken database copy?” but missed the Chinese recovery question. The French order query matched despite no translation model. Shared spelling can help, so a single match cannot demonstrate cross-language understanding. The tiny sample and overlapping vocabulary limit generalization. This comparison changes several components together. An ablation study and an independently labeled multilingual corpus would be needed to isolate their effects.

## Design

```mermaid
flowchart TD
  U[Browser] --> A[FastAPI]
  A --> P[Page extraction and chunking]
  P --> S[(SQLite)]
  S --> I[Cached retrieval index]
  A --> I
  I --> E[Ranked passages]
  E --> U
  E --> L[Optional Ollama]
  L --> U
  A --> B[Fixed benchmark corpus]
```

The original engine in engine.py combines word and character features with truncated SVD when enough features exist. retrieval.py adds BM25, raw term cosine and an optional dense index. workspace.py extracts passages of up to 100 units with 20 units of overlap, counting Han characters individually and other text by whitespace. In-memory indexes rebuild on first search after an edit. SQLite stores extracted content under data/. Use one server process. Local API documentation is at [reference](http://127.0.0.1:8765/reference).

## Optional features

- **Multilingual retrieval** — Install `python -m pip install -r requirements-ai.txt` and restart. Select Multilingual MiniLM. First use downloads sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2. Normalized vectors use exact inner-product search in FAISS with a 0.25 cutoff. CPU is the default. Set VM_DEVICE to cuda only with compatible PyTorch. The encoder can truncate long passages. Run `python benchmark.py original bm25 cosine multilingual` for a local comparison.
- **Local answers** — Install and start Ollama, run `ollama pull qwen2.5:1.5b`, then enable Ask Ollama. VM_MODEL and VM_OLLAMA override the model and server URL. The question and up to five passages go to that endpoint. Verify citations against the displayed evidence. Model errors leave search results available.
- **Enhanced question filters** — The web app runs without Node. For the React, TypeScript and Tailwind benchmark explorer, use Node 22 and run `npm install`, then `npm run build`. Restart FastAPI to serve dist/. Rebuild after frontend edits. The default interface uses plain JavaScript and CSS.
- **Docker** — Run `docker build -t vectormind .` and `docker run --rm -p 127.0.0.1:8765:8765 -v vectormind-data:/app/data vectormind`. This serves the default UI. Use the build argument EXTRAS=ai for the optional dense stack. Container localhost is separate from host Ollama.

## Checks and limits

Install `python -m pip install -r requirements-test.txt` and run `python -m pytest -q` or `python -m unittest -v`. The suite covers retrieval, a generated two-page PDF, deletion, persistence, API validation and mocked generation. The GitHub workflow also builds the enhanced UI and runs screenshots.py with Playwright. Download workspace-previews from a successful Actions run.

This is a single-user local application without authentication. Keep it bound to loopback. Use trusted files only. Limits are 5 MiB, 150 PDF pages and 500,000 extracted characters. Encrypted and image-only PDFs require preprocessing. Deleted text may remain in SQLite storage or backups. Keep private documents outside docs/ and never commit data/, model caches or personal exports.

The original CLI, example corpus, report template and combined ranker were retained. The API, persistent workspace, comparison methods, browser interface and tests extend that starting point. Confirm ownership and licensing before public redistribution.

## Conversation and comparison

Select up to three sources above Search. Each source is ranked independently with up to two passages per source. Try selecting checkpoints.md and recovery.md and asking about log replay. Open passage shows the source text, page and offset. The optional Ollama prompt includes the previous two turns. Numbered citations in the current response jump to the passage. The ten most recent exchanges are held in session storage. Clear history before sharing your device. This is extracted text, not a PDF viewer.
