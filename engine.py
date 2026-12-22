from pathlib import Path
import sys, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize


def read(folder):
    for file in sorted(Path(folder).rglob("*")):
        if file.suffix.lower() == ".pdf":
            from pypdf import PdfReader

            pages = [p.extract_text() or "" for p in PdfReader(file).pages]
        elif file.suffix.lower() in (".md", ".txt"):
            pages = [file.read_text(encoding="utf8")]
        else:
            continue
        for p, text in enumerate(pages, 1):
            words = text.split()
            for i in range(0, len(words), 80):
                yield str(file.relative_to(folder)), p, i, " ".join(words[i : i + 100])
                if i + 100 >= len(words):
                    break


class Index:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        if not self.chunks:
            raise ValueError("No text found")
        texts = [c[-1] for c in self.chunks]
        self.word = TfidfVectorizer(
            ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b\w+\b"
        )
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        self.w = self.word.fit_transform(texts)
        self.c = self.char.fit_transform(texts)
        k = min(64, len(texts) - 1, self.w.shape[1] - 1)
        self.latent = None
        if k >= 2:
            self.latent = TruncatedSVD(k, random_state=2)
            self.z = normalize(self.latent.fit_transform(self.w))

    def search(self, q, n=10):
        w = self.word.transform([q])
        c = self.char.transform([q])
        score = (
            0.65 * (self.w @ w.T).toarray().ravel()
            + 0.35 * (self.c @ c.T).toarray().ravel()
        )
        if self.latent and w.nnz:
            score = 0.85 * score + 0.15 * (
                self.z @ normalize(self.latent.transform(w))[0]
            )
        chosen = []
        penalty = np.zeros(len(score))
        for _ in range(min(n, len(score))):
            rank = score - 0.2 * penalty
            rank[chosen] = -np.inf
            rank[score < 0.025] = -np.inf
            i = int(rank.argmax())
            if not np.isfinite(rank[i]):
                break
            chosen.append(i)
            penalty = np.maximum(penalty, (self.w @ self.w[i].T).toarray().ravel())
        return [[round(float(score[i]), 4), *self.chunks[i]] for i in chosen]


def demo():
    idx = Index(read(sys.argv[1] if len(sys.argv) > 1 else "docs"))
    q = " ".join(sys.argv[2:]) or "How does a replica recover after a crash?"
    rows = idx.search(q)
    return (
        {
            "Chunks": len(idx.chunks),
            "Hits": len(rows),
            "Best score": max([r[0] for r in rows], default=0),
        },
        {"Relevance": [r[0] for r in rows]},
        ["Score", "Source", "Page", "Word offset", "Evidence"],
        rows,
    )
