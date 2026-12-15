"""Baseline vector RAG: company/quarter filters -> BM25+embeddings (RRF) -> cross-encoder rerank -> top passages."""
from .common import CONTEXT_PASSAGES, parse_companies, parse_periods


def retrieve(index, question):
    companies, periods = parse_companies(question), parse_periods(question)
    allowed = index.filter_idx(companies, periods)
    if not allowed:  # filters matched nothing: search everything
        allowed = None
    ranked = index.rerank(question, index.candidates(question, allowed))
    passages = [index.passages[i] for i, _ in ranked[:CONTEXT_PASSAGES]]
    trace = {"filters": {"companies": companies, "periods": periods},
             "candidates": len(allowed) if allowed else len(index.passages)}
    return passages, trace
