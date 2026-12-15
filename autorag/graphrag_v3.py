"""v3 (branch post-hackathon): four generic fixes over v2, motivated by q119 (DXC gross margin, a clean-test
question, so the CROX/DXC test is now *seen*) and by the README's failure notes. No finance, company or
question-specific terms are written by hand; every word list below is generic English.

1. Missing periods: when the question names specific quarters and the graph has observations for only some of
   them, one text passage per missing quarter is retrieved from the same company scope, and the answer ends with
   a note naming the quarters that had no structured (graph) evidence.
2. Metric normalisation: metric names are matched by lemma (plural forms) and by aliases derived from each
   company's own graph vocabulary (acronyms of multi-word vocabulary phrases, e.g. a phrase "a b c revenue"
   also matches "abc revenue"). A vocabulary metric is rejected if it covers under half of the question's
   metric phrase (e.g. vocabulary "revenue" for a question about "net revenue retention rate"); such questions
   then go to the text fallback instead of the wrong graph scope.
3. Guidance flag: an observation is guidance only if a guidance cue is in the same clause as its value
   (v2 used the whole sentence).
4. Scope: each observation stores whether its value covers a quarter, the full year, or is unstated. Questions
   about a full/fiscal year prefer year-scope observations and others prefer quarter-scope ones, when both exist.

Usage: python -m autorag.graphrag_v3 --build [--tickers EOG,EPAM_US]
"""
import argparse
import asyncio
import json
import os
import re
import time
from collections import Counter

from selfgraph import SelfGraph
from selfgraph.ids import entity_id

from . import baseline
from .common import ALL_PERIODS, CONTEXT_PASSAGES, parse_companies, parse_periods
from .data import ROOT, load_passages, load_transcripts
from .graphrag import _GUIDE, _SENT, _store, period_name
from .graphrag_v2 import _PHRASE, _STOP, MIN_COUNT, _norm

NAMESPACE = "ect_v3"
OUT_DIR = os.path.join(ROOT, "results", "post")
COVERAGE = 0.5      # a vocabulary metric must cover at least this share of the question's metric phrase
MAX_MISSING = 8     # fix 1 applies when the question names at most this many quarters

# Clause boundaries: ; : and ", " / " but " / " while " / " whereas " (generic English).
_CLAUSE = re.compile(r";|:|,\s+|\s+(?:but|while|whereas|although)\s+", re.I)
_YEAR = re.compile(r"full[- ]year|fiscal(?: year)?|for the year|annual|year[- ]to[- ]date|\bfy\s?\d{2,4}\b|twelve months|12 months", re.I)
_QTR = re.compile(r"quarter|\bq[1-4]\b|three months|3 months", re.I)
# Generic question words, ignored when finding the question's metric phrase.
_QSTOP = _STOP | set("what which how when where who why did does do each every any all between among during compared "
                     "versus vs much many company company's companies inc corporation corp ltd quarters years "
                     "change changes trend over across report reported highest lowest largest smallest biggest greatest "
                     "most least strongest weakest best worst specified".split())


# ---------- extraction (fixes 3 and 4) ----------

def _clause_at(sentence, pos):
    start = 0
    for m in _CLAUSE.finditer(sentence):
        if m.start() >= pos:
            return sentence[start:m.start()]
        start = m.end()
    return sentence[start:]


def _scope(clause, sentence, pos_in_sentence):
    for text, pos in ((clause, None), (sentence, pos_in_sentence)):
        ys, qs = [m.start() for m in _YEAR.finditer(text)], [m.start() for m in _QTR.finditer(text)]
        if ys and not qs:
            return "year"
        if qs and not ys:
            return "quarter"
        if ys and qs and pos is not None:  # both in the sentence: the cue nearest the value
            return "year" if min(abs(y - pos) for y in ys) < min(abs(q - pos) for q in qs) else "quarter"
    return "unstated"


def extract(p):
    out, seen = [], set()
    for s in _SENT.split(p["text"]):
        for m in _PHRASE.finditer(s):
            metric = _norm(m.group(1))
            if not metric or (metric, m.group(2)) in seen:
                continue
            seen.add((metric, m.group(2)))
            clause = _clause_at(s, m.start(2))
            out.append({"metric": metric, "value": m.group(2).strip(), "guidance": bool(_GUIDE.search(clause)),
                        "scope": _scope(clause, s, m.start(2))})
    return out


def facts_for_doc(doc, passages):
    comp, per = doc["ticker"], period_name(doc["ticker"], f"{doc['year']}-{doc['quarter']}")
    ents = [{"type": "Company", "name": comp}, {"type": "Period", "name": per}]
    rels = [{"from_entity": entity_id("Company", comp), "type": "HAS_PERIOD", "to_entity": entity_id("Period", per)}]
    n = 0
    for p in passages:
        for i, o in enumerate(extract(p)):
            oname = f"{p['pid']} {o['metric']} {i}"
            ents.append({"type": "Observation", "name": oname, "properties": {**o, "pid": p["pid"]}})
            rels.append({"from_entity": entity_id("Period", per), "type": "HAS_OBSERVATION",
                         "to_entity": entity_id("Observation", oname), "properties": {**o, "pid": p["pid"]}})
            n += 1
    return {"entities": ents, "relations": rels}, n


async def build(concurrency=8, tickers=None):
    docs = [d for d in load_transcripts() if not tickers or d["ticker"] in tickers]
    by_doc = {}
    for p in load_passages():
        by_doc.setdefault(p["doc_id"], []).append(p)
    t, n_obs = time.time(), 0
    sem = asyncio.Semaphore(concurrency)
    async with SelfGraph(store=_store(), namespace=NAMESPACE) as g:
        async def one(d):
            nonlocal n_obs
            facts, n = facts_for_doc(d, by_doc[d["doc_id"]])
            async with sem:
                await g.insert.text(d["text"][:20000], source_id=d["doc_id"], facts=facts)
            n_obs += n
        await asyncio.gather(*(one(d) for d in docs))
    run = {"tickers": sorted({d["ticker"] for d in docs}), "seconds": round(time.time() - t, 1),
           "transcripts": len(docs), "observations": n_obs}
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "graph_index_v3.json")
    runs = json.load(open(path))["runs"] if os.path.exists(path) else []
    runs = [r for r in runs if not set(r["tickers"]) & set(run["tickers"])] + [run]
    meta = {"seconds": round(sum(r["seconds"] for r in runs), 1), "observations": sum(r["observations"] for r in runs),
            "llm_tokens": 0, "cost_usd": 0.0, "runs": runs}
    json.dump(meta, open(path, "w"), indent=1)
    print(meta)


# ---------- matching (fix 2) ----------

def lemma(t):
    t = t.lower().replace("'s", "").strip("'")
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
        return t[:-1]
    return t


def _words(s):
    return [lemma(t) for t in re.findall(r"[A-Za-z][A-Za-z&'-]*", s)]


class GraphRetrieverV3:
    def __init__(self, index):
        self.index = index
        self.loop = asyncio.new_event_loop()
        self.g = SelfGraph(store=_store(), namespace=NAMESPACE)
        self.loop.run_until_complete(self.g.__aenter__())
        self.obs, self.vocab = {}, {}

    def close(self):
        self.loop.run_until_complete(self.g.__aexit__(None, None, None))
        self.loop.close()

    async def _list(self, ticker, period):
        rels, cursor = [], None
        while True:
            page = await self.g.relations.list(from_entity=entity_id("Period", period_name(ticker, period)),
                                               type="HAS_OBSERVATION", cursor=cursor, limit=500)
            rels += page.items
            cursor = getattr(page, "next_cursor", None)
            if not cursor:
                return rels

    def observations(self, ticker, period):
        if (ticker, period) not in self.obs:
            self.obs[(ticker, period)] = self.loop.run_until_complete(self._list(ticker, period))
        return self.obs[(ticker, period)]

    def company_vocab(self, ticker):
        """{metric: count} read back from the company's graph (all periods)."""
        if ticker not in self.vocab:
            c = Counter(r.properties.get("metric") for per in ALL_PERIODS for r in self.observations(ticker, per))
            self.vocab[ticker] = {m: n for m, n in c.items() if m and n >= MIN_COUNT}
        return self.vocab[ticker]

    def _phrases(self, question, companies):
        """The question's candidate metric phrases: runs of adjacent content words, broken by punctuation,
        generic question/stop words and the company's own name."""
        comp = {w for c in companies for name in self._company_names(c) | {c.split("_")[0]} for w in _words(name)}
        runs, cur = [], []
        for piece in re.split(r"[,;:?()/.]|\s-\s", question.replace("\u2019", "'")):
            for w in _words(piece):
                if len(w) > 1 and w not in _QSTOP and w not in comp:
                    cur.append(w)
                elif cur:
                    runs.append(cur)
                    cur = []
            if cur:
                runs.append(cur)
                cur = []
        return runs

    @staticmethod
    def _fit(vt, run):
        """Share of the question phrase `run` that vocabulary phrase `vt` accounts for (0 if it does not fit).
        An acronym on one side may stand for a span of spelled-out words on the other (never acronym vs acronym)."""
        def acronyms(ws):
            return {"".join(w[0] for w in ws[i:j]): j - i for i in range(len(ws)) for j in range(i + 2, len(ws) + 1)}
        run_acr = acronyms(run)

        def score(tokens, acr_ok):
            c = 0
            for t in tokens:
                if t in run:
                    c += 1
                elif acr_ok and t in run_acr:  # vocabulary acronym, spelled out in the question
                    c += run_acr[t]
                else:
                    return 0.0
            return c / len(run)
        best = score(vt, True)
        for i in range(len(vt)):  # question acronym for a spelled-out vocabulary span
            for j in range(i + 2, len(vt) + 1):
                a = "".join(w[0] for w in vt[i:j])
                if a in run:
                    best = max(best, score(vt[:i] + [a] + vt[j:], False))
        return min(best, 1.0)

    def match_metrics(self, question, companies):
        """Return (kept, rejected) vocabulary metrics for the question (fix 2)."""
        runs = self._phrases(question, companies)
        best = {}
        for c in companies:
            for m in self.company_vocab(c):
                vt = [w for w in _words(m) if w not in _STOP]
                cov = max((self._fit(vt, r) for r in runs), default=0.0) if vt else 0.0
                if cov > 0:
                    best[m] = max(best.get(m, 0.0), cov)
        toks = {m: set(_words(m)) - _STOP for m in best}  # most specific: drop strict subsets of another match
        best = {m: c for m, c in best.items() if not any(toks[m] < toks[o] for o in best)}
        kept = sorted(m for m, c in best.items() if c >= COVERAGE)
        return kept, sorted(m for m in best if m not in kept)

    def _company_names(self, ticker):
        if not hasattr(self, "_cn"):
            self._cn = {}
            for p in self.index.passages:
                self._cn.setdefault(p["ticker"], set()).add(p["company"])
        return self._cn.get(ticker, set())

    # ---------- retrieval (fixes 1 and 4) ----------

    def retrieve(self, question):
        ix = self.index
        companies, periods = parse_companies(question), parse_periods(question)
        metrics, rejected = self.match_metrics(question, companies) if companies else ([], [])
        want = "year" if re.search(r"full[- ]year|fiscal year|annual", question, re.I) else "quarter"
        trace = {"filters": {"companies": companies, "periods": periods}, "metrics": metrics,
                 "rejected_metrics": rejected, "fallback": None}
        scope, covered = {}, set()
        for c in companies:
            for per in (periods or ALL_PERIODS):
                rs = [r for r in self.observations(c, per) if r.properties.get("metric") in metrics]
                if any(r.properties.get("scope") == want for r in rs):  # fix 4: prefer the asked-for scope
                    rs = [r for r in rs if r.properties.get("scope") in (want, "unstated")]
                for r in rs:
                    pr = r.properties
                    covered.add((c, per))
                    scope.setdefault(pr["pid"], []).append(
                        f"Company({c}) -HAS_PERIOD-> Period({per}) -HAS_OBSERVATION-> "
                        f"Observation({pr.get('metric')} = {pr.get('value')}, {pr.get('scope', 'unstated')}"
                        f"{', guidance' if pr.get('guidance') else ''}) -SOURCE-> {pr['pid']}")
        if not scope:
            trace["fallback"] = ("text search in company/quarter scope (" +
                                 ("no graph observation for the matched metric in these quarters" if metrics else
                                  "graph metric covers too little of the question's phrase" if rejected else
                                  "no metric match in graph") + ")")
            passages, t2 = baseline.retrieve(ix, question)
            return passages, {**trace, **{k: v for k, v in t2.items() if k != "filters"}}
        # fix 1: quarters the question names that have no graph observation for the matched metrics
        missing = [(c, per) for c in companies for per in periods if (c, per) not in covered] \
            if periods and len(periods) <= MAX_MISSING else []
        gap = []
        for c, per in missing[:CONTEXT_PASSAGES // 2]:
            allowed = ix.filter_idx([c], [per])
            r = ix.rerank(question, ix.candidates(question, allowed))
            if r:
                gap.append(r[0][0])
        idx = [ix.pos[pid] for pid in scope if pid in ix.pos]
        ranked = ix.rerank(question, idx)
        chosen, seen = [], set()
        for i, _ in ranked:
            if ix.passages[i]["period"] not in seen:
                seen.add(ix.passages[i]["period"])
                chosen.append(i)
        chosen += [i for i, _ in ranked if i not in chosen]
        chosen = [i for i in chosen if i not in gap][:CONTEXT_PASSAGES - len(gap)]
        trace["graph_paths"] = [scope[ix.passages[i]["pid"]][0] for i in chosen]
        trace["scope_passages"] = len(idx)
        if missing:
            trace["missing_periods"] = [f"{c} {per}" for c, per in missing]
            trace["missing_period_text"] = [ix.passages[i]["pid"] for i in gap]
            trace["answer_note"] = ("No structured (graph) evidence for " + ", ".join(metrics) + " in: " +
                                    ", ".join(f"{c} {per}" for c, per in missing) +
                                    ". Those quarters were answered from text search only.")
        chosen += gap
        if len(chosen) < CONTEXT_PASSAGES:
            allowed = ix.filter_idx(companies, periods) - set(chosen)
            extra = [i for i, _ in ix.rerank(question, ix.candidates(question, allowed))][:CONTEXT_PASSAGES - len(chosen)]
            trace["text_topup"] = [ix.passages[i]["pid"] for i in extra]
            chosen += extra
        chosen = sorted(chosen, key=lambda i: (ix.passages[i]["period"], i))
        return [ix.passages[i] for i in chosen], trace


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--tickers", default="")
    a = ap.parse_args()
    if a.build:
        asyncio.run(build(tickers=set(filter(None, a.tickers.split(",")))))
