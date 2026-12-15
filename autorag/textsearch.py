"""Text search: BM25 + dense embeddings fused with RRF, then a cross-encoder reranker.
Used whole by the baseline, and inside the graph's scope by our system."""
import os
import re

import numpy as np
from rank_bm25 import BM25Okapi

from .data import ROOT

EMB_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_tok = re.compile(r"[a-z0-9]+")


def tokenize(s):
    return _tok.findall(s.lower())


class TextIndex:
    def __init__(self, passages):
        from sentence_transformers import CrossEncoder, SentenceTransformer
        self.passages = passages
        self.pos = {p["pid"]: i for i, p in enumerate(passages)}
        self.bm25 = BM25Okapi([tokenize(p["text"]) for p in passages])
        self.emb = SentenceTransformer(EMB_MODEL)
        cache = os.path.join(ROOT, "cache", "emb_minilm.npy")
        if os.path.exists(cache) and np.load(cache).shape[0] == len(passages):
            self.vecs = np.load(cache)
        else:
            self.vecs = self.emb.encode([p["text"] for p in passages], batch_size=64, normalize_embeddings=True,
                                        show_progress_bar=False)
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            np.save(cache, self.vecs)
        self.reranker = CrossEncoder(RERANK_MODEL)

    def candidates(self, query, allowed=None, k=40):
        """Hybrid first stage: RRF over BM25 and dense rankings, restricted to `allowed` indices."""
        idx = np.arange(len(self.passages)) if allowed is None else np.array(sorted(allowed), dtype=int)
        if len(idx) == 0:
            return []
        bm = self.bm25.get_scores(tokenize(query))[idx]
        qv = self.emb.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
        dn = self.vecs[idx] @ qv
        score = np.zeros(len(idx))
        for s in (bm, dn):
            ranks = np.empty(len(idx))
            ranks[np.argsort(-s)] = np.arange(len(idx))
            score += 1.0 / (60 + ranks)
        top = np.argsort(-score)[:k]
        return [int(idx[i]) for i in top]

    def rerank(self, query, cand_idx):
        if not cand_idx:
            return []
        scores = self.reranker.predict([(query, self.passages[i]["text"]) for i in cand_idx], show_progress_bar=False)
        return [(cand_idx[j], float(scores[j])) for j in np.argsort(-scores)]

    def filter_idx(self, companies=None, periods=None):
        return {i for i, p in enumerate(self.passages)
                if (not companies or p["ticker"] in companies) and (not periods or p["period"] in periods)}
