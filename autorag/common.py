"""Pieces shared by both systems: question parsing (company + periods), the answer
prompt and the context budget. Nothing here reads gold answers or evidence."""
import re

from . import llm

ALL_PERIODS = [f"{y}-q{q}" for y in range(2020, 2025) for q in range(1, 5)]
COMPANY_PATTERNS = {"ADSK_US": r"autodesk|\badsk\b", "AON": r"\baon\b", "BIDU_US": r"baidu|\bbidu\b", "CINF": r"cincinnati financial|\bcinf\b"}
CONTEXT_PASSAGES = 12  # same context budget for both systems
CONTEXT_WORDS = 2200

_Q = r"(?:q([1-4])[\s-]*(?:of\s+)?(20\d\d)|(20\d\d)[\s-]*q([1-4]))"


def _pq(m):
    if m.group(1):
        return f"{m.group(2)}-q{m.group(1)}"
    return f"{m.group(3)}-q{m.group(4)}"


def _generic_patterns():
    """Companies without a hand-written pattern: match the first word of the company name or the ticker."""
    from .data import COMPANIES, load_transcripts
    out = {}
    for d in load_transcripts():
        if d["ticker"] not in COMPANY_PATTERNS and d["ticker"] in COMPANIES:
            word = re.sub(r"[^a-z0-9]", "", d["company"].split()[0].lower())
            out[d["ticker"]] = rf"\b{word}\b|\b{d['ticker'].split('_')[0].lower()}\b"
    return out


_GEN = None


def parse_companies(question):
    global _GEN
    if _GEN is None:
        _GEN = _generic_patterns()
    q = question.lower()
    return [t for t, pat in {**COMPANY_PATTERNS, **_GEN}.items() if re.search(pat, q)]


def parse_periods(question):
    """Return the list of periods ('2022-q3') the question scopes to, or [] for any."""
    q = question.lower().replace("–", "-")
    idx = {p: i for i, p in enumerate(ALL_PERIODS)}
    quarters = [_pq(m) for m in re.finditer(_Q, q)]
    if re.search(r"\bbefore\b", q):
        ref = quarters[0] if quarters else (re.search(r"before\s+(20\d\d)", q) and re.search(r"before\s+(20\d\d)", q).group(1) + "-q1")
        if ref in idx:
            return ALL_PERIODS[:idx[ref]]
    if re.search(r"\bafter\b", q):
        if quarters:
            return ALL_PERIODS[idx[quarters[0]] + 1:]
        m = re.search(r"after\s+(20\d\d)", q)
        if m:
            return [p for p in ALL_PERIODS if int(p[:4]) > int(m.group(1))]
    if len(quarters) >= 2 and re.search(r"\bto\b|through|until|-", q):
        a, b = sorted((idx[quarters[0]], idx[quarters[1]]))
        return ALL_PERIODS[a:b + 1]
    if quarters:
        return sorted(set(quarters), key=idx.get)
    m = re.search(r"full[\s-]*year\s+(20\d\d)|fiscal\s+(?:year\s+)?(20\d\d)", q)
    if m:  # full-year results are reported on the Q4 call
        return [f"{m.group(1) or m.group(2)}-q4"]
    years = re.findall(r"\b(20[2][0-4])\b", q)
    if years:
        return [p for p in ALL_PERIODS if p[:4] in years]
    return []


ANSWER_SYSTEM = ("You are an equity research assistant. Answer the question using only the numbered "
                 "earnings-call passages. Each passage is labelled with company and fiscal period. "
                 "Be concise: give the requested figures per period, then the direct answer. "
                 "If the passages do not contain the answer, say so.")


def build_context(passages):
    out, words = [], 0
    for i, p in enumerate(passages[:CONTEXT_PASSAGES], 1):
        w = len(p["text"].split())
        if words + w > CONTEXT_WORDS:
            break
        words += w
        out.append(f"[{i}] ({p['company']}, {p['period']}) {p['text']}")
    return "\n\n".join(out), len(out)


def answer(question, passages):
    ctx, n = build_context(passages)
    res = llm.chat(f"Passages:\n{ctx}\n\nQuestion: {question}\nAnswer:", system=ANSWER_SYSTEM, max_tokens=300)
    res["n_passages"] = n
    return res
