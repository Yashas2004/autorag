"""v2: two generic changes over v1 (no hand-written, company- or question-specific terms).

1. Open-vocabulary extraction: a metric is the phrase (1-4 words) right before a reporting verb and a value,
   e.g. "subscription revenue grew 22%". The vocabulary each company's questions are matched against is read
   back from that company's graph in HydraDB (metric names on its observations), not written by hand.
2. If the question matches no metric in the company's graph vocabulary, fall back to the baseline's text
   retrieval restricted to the same company and quarters (not to all facts).

Indexing uses one SelfGraph source per transcript (facts carry the passage id), namespace "ect_v2".
Usage: python -m autorag.graphrag_v2 --build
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
from .graphrag import _VALUE, _GUIDE, _SENT, _store, period_name

NAMESPACE = "ect_v2"
# Generic English: reporting verbs and function words. No finance or company terms.
_VERB = r"(?:grew|grow|increased|increase|decreased|declined|rose|fell|was|were|is|are|of|reached|totaled|totalled|came in at|up|down|improved|expanded)"
_PHRASE = re.compile(rf"((?:[A-Za-z][A-Za-z&-]*\s+){{1,4}}?){_VERB}\s+(?:by\s+|to\s+|approximately\s+|about\s+|nearly\s+|roughly\s+|over\s+)*"
                     rf"(\$\s?\d[\d,.]*\s*(?:billion|million|thousand)?|\d[\d,.]*\s*(?:%|percent|basis points|bps|billion|million))", re.I)
_STOP = set("a an the our its their we this that these those in on at for to and or of with as by from was were is are "
            "be been it which while also again now year quarter period first second third fourth full this last next "
            "approximately about nearly roughly total".split())
MIN_COUNT = 2  # a metric enters a company's vocabulary if its graph holds it at least this often (tuned on tune split)


def _norm(phrase):
    toks = [t for t in re.findall(r"[a-z][a-z&-]*", phrase.lower())]
    while toks and toks[0] in _STOP:
        toks.pop(0)
    while toks and toks[-1] in _STOP:
        toks.pop()
    if not toks or all(t in _STOP for t in toks):
        return None
    return " ".join(toks)


def extract(p):
    out, seen = [], set()
    for s in _SENT.split(p["text"]):
        for m in _PHRASE.finditer(s):
            metric = _norm(m.group(1))
            if metric and (metric, m.group(2)) not in seen:
                seen.add((metric, m.group(2)))
                out.append({"metric": metric, "value": m.group(2).strip(), "guidance": bool(_GUIDE.search(s))})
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


async def build(concurrency=8, tickers=None, out="graph_index_v2.json"):
    docs = [d for d in load_transcripts() if not tickers or d["ticker"] in tickers]
    by_doc = {}
    for p in load_passages():
        by_doc.setdefault(p["doc_id"], []).append(p)
    t, n_obs, done = time.time(), 0, 0
    sem = asyncio.Semaphore(concurrency)
    async with SelfGraph(store=_store(), namespace=NAMESPACE) as g:
        async def one(d):
            nonlocal n_obs, done
            facts, n = facts_for_doc(d, by_doc[d["doc_id"]])
            async with sem:
                await g.insert.text(d["text"][:20000], source_id=d["doc_id"], facts=facts)
            n_obs += n
            done += 1
            if done % 10 == 0:
                print(f"v2 indexed {done}/{len(docs)} transcripts, {n_obs} observations, {time.time() - t:.0f}s", flush=True)
        await asyncio.gather(*(one(d) for d in docs))
    run = {"tickers": sorted({d["ticker"] for d in docs}), "seconds": round(time.time() - t, 1), "transcripts": len(docs),
           "observations": n_obs}
    path = os.path.join(ROOT, "results", out)
    runs = json.load(open(path))["runs"] if os.path.exists(path) else []
    runs = [r for r in runs if not set(r["tickers"]) & set(run["tickers"])] + [run]
    meta = {"seconds": round(sum(r["seconds"] for r in runs), 1), "observations": sum(r["observations"] for r in runs),
            "llm_tokens": 0, "cost_usd": 0.0, "runs": runs}
    json.dump(meta, open(path, "w"), indent=1)
    print(meta)


class GraphRetrieverV2:
    def __init__(self, index):
        self.index = index
        self.loop = asyncio.new_event_loop()
        self.g = SelfGraph(store=_store(), namespace=NAMESPACE)
        self.loop.run_until_complete(self.g.__aenter__())
        self.obs = {}    # (ticker, period) -> relations
        self.vocab = {}  # ticker -> {metric: count}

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
        """Metric vocabulary read back from the company's graph (all periods)."""
        if ticker not in self.vocab:
            c = Counter(r.properties.get("metric") for per in ALL_PERIODS for r in self.observations(ticker, per))
            self.vocab[ticker] = {m: n for m, n in c.items() if m and n >= MIN_COUNT}
        return self.vocab[ticker]

    @staticmethod
    def _toks(s):
        return {t.rstrip("s") for t in re.findall(r"[a-z][a-z&-]*", s.lower())}

    def match_metrics(self, question, companies):
        qt = self._toks(question)
        found = set()
        for c in companies:
            for m in self.company_vocab(c):
                mt = self._toks(m) - _STOP
                if mt and mt <= qt:
                    found.add(m)
        # keep the most specific phrases: drop a metric whose tokens are a strict subset of another match
        return sorted(m for m in found if not any(self._toks(m) < self._toks(o) for o in found))

    def retrieve(self, question):
        ix = self.index
        companies, periods = parse_companies(question), parse_periods(question)
        metrics = self.match_metrics(question, companies) if companies else []
        trace = {"filters": {"companies": companies, "periods": periods}, "metrics": metrics, "fallback": None}
        scope = {}
        for c in companies:
            for per in (periods or ALL_PERIODS):
                for r in self.observations(c, per):
                    pr = r.properties
                    if pr.get("metric") in metrics:
                        scope.setdefault(pr["pid"], []).append(
                            f"Company({c}) -HAS_PERIOD-> Period({per}) -HAS_OBSERVATION-> "
                            f"Observation({pr.get('metric')} = {pr.get('value')}{', guidance' if pr.get('guidance') else ''}) -SOURCE-> {pr['pid']}")
        if not scope:  # change 2: baseline text retrieval within the same company/quarter filters
            trace["fallback"] = "text search in company/quarter scope (no metric match in graph)"
            passages, t2 = baseline.retrieve(ix, question)
            return passages, {**trace, **{k: v for k, v in t2.items() if k != "filters"}}
        idx = [ix.pos[pid] for pid in scope if pid in ix.pos]
        ranked = ix.rerank(question, idx)
        chosen, seen = [], set()
        for i, _ in ranked:  # best passage per period first (as v1)
            if ix.passages[i]["period"] not in seen:
                seen.add(ix.passages[i]["period"])
                chosen.append(i)
        chosen += [i for i, _ in ranked if i not in chosen]
        chosen = sorted(chosen[:CONTEXT_PASSAGES], key=lambda i: (ix.passages[i]["period"], i))
        trace["graph_paths"] = [scope[ix.passages[i]["pid"]][0] for i in chosen]
        trace["scope_passages"] = len(idx)
        if len(chosen) < CONTEXT_PASSAGES:  # top up from text search in the same scope (as v1)
            allowed = ix.filter_idx(companies, periods) - set(chosen)
            extra = [i for i, _ in ix.rerank(question, ix.candidates(question, allowed))][:CONTEXT_PASSAGES - len(chosen)]
            trace["text_topup"] = [ix.passages[i]["pid"] for i in extra]
            chosen += extra
        return [ix.passages[i] for i in chosen], trace


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--tickers", default="")
    ap.add_argument("--out", default="graph_index_v2.json", help="index-run file under results/ (method unchanged)")
    a = ap.parse_args()
    if a.build:
        asyncio.run(build(tickers=set(filter(None, a.tickers.split(","))), out=a.out))
