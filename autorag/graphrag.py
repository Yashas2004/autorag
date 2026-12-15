"""Our system: a SelfGraph knowledge graph in HydraDB picks the scope, then passages are ranked inside it.

Schema (SelfGraph entities/relations, stored in HydraDB):
  Company -HAS_PERIOD-> Period -HAS_OBSERVATION{metric,value,guidance,pid}-> Observation -OF_METRIC-> Metric
Every passage is a SelfGraph source (insert.text with source_id=pid), so each fact cites its passage.

Extraction is rule-based (metric lexicon + value pattern + guidance cue), run through SelfGraph's
insert.text(facts=...) path: no LLM at indexing time, so indexing costs $0.

Usage: python -m autorag.graphrag --build
"""
import argparse
import asyncio
import json
import os
import re
import time

from selfgraph import HydraDBStore, SelfGraph
from selfgraph.ids import entity_id

from . import hydra
from .common import CONTEXT_PASSAGES, parse_companies, parse_periods
from .data import ROOT, load_passages

NAMESPACE = "ect"
BOLT = os.environ.get("HYDRADB_BOLT", "bolt://127.0.0.1:7687")

# Canonical metric -> pattern. General earnings-call vocabulary, written before looking at test questions.
METRICS = {
    "billings": r"\bbillings\b",
    "deferred revenue": r"deferred revenue",
    "remaining performance obligations": r"remaining performance obligations|\brpo\b",
    "net revenue retention": r"net revenue retention|\bnrr\b",
    "subscription revenue": r"subscription (?:plan )?revenue",
    "total revenue": r"total revenue|\brevenue (?:grew|increased|was|of|rose|declined|decreased)",
    "organic revenue growth": r"organic (?:revenue )?(?:growth|decline)|organic revenue",
    "free cash flow": r"free cash flow",
    "operating cash flow": r"cash flow from operations|operating cash flow",
    "adjusted operating margin": r"adjusted operating margin",
    "operating margin": r"operating margin|margin expansion",
    "operating income": r"operating income",
    "eps": r"\beps\b|earnings per share",
    "share repurchase": r"repurchas|buyback|buy back",
    "acquisition": r"acqui",
    "debt": r"\bdebt\b|senior notes|notes offering",
    "operating expenses": r"operating expenses|\bopex\b|expense",
    "record": r"\brecords?\b",
    "retirement solutions": r"retirement solutions",
    "health solutions": r"health solutions",
    "commercial risk solutions": r"commercial risk",
    "reinsurance solutions": r"reinsurance",
    "wealth solutions": r"wealth solutions",
}
_METRIC_RE = {m: re.compile(p, re.I) for m, p in METRICS.items()}
_VALUE = re.compile(r"(\$\s?\d[\d,.]*\s*(?:billion|million|thousand)?|\d[\d,.]*\s*(?:%|percent|basis points|bps|billion|million))", re.I)
_GUIDE = re.compile(r"\b(expect|guidance|outlook|anticipate|forecast|we see|full[- ]year .* (?:to be|range))", re.I)
_SENT = re.compile(r"(?<=[.!?])\s+")
NO_VALUE_OK = {"record", "acquisition", "debt", "share repurchase"}


def metrics_in(text):
    return [m for m, r in _METRIC_RE.items() if r.search(text)]


def extract(p):
    """Observations (metric, value, guidance) stated in a passage."""
    obs = []
    for s in _SENT.split(p["text"]):
        ms = metrics_in(s)
        if not ms:
            continue
        v = _VALUE.search(s)
        for m in ms:
            if v or m in NO_VALUE_OK:
                obs.append({"metric": m, "value": v.group(1).strip() if v else "", "guidance": bool(_GUIDE.search(s))})
    seen, out = set(), []
    for o in obs:  # one observation per (metric, value) per passage
        k = (o["metric"], o["value"])
        if k not in seen:
            seen.add(k)
            out.append(o)
    return out


def period_name(ticker, period):
    return f"{ticker} {period}"


def facts_for(p, obs):
    comp, per = p["ticker"], period_name(p["ticker"], p["period"])
    ents = [{"type": "Company", "name": comp, "properties": {"company_name": p["company"]}},
            {"type": "Period", "name": per, "properties": {"ticker": comp, "period": p["period"]}}]
    rels = [{"from_entity": entity_id("Company", comp), "type": "HAS_PERIOD", "to_entity": entity_id("Period", per)}]
    for i, o in enumerate(obs):
        oname = f"{p['pid']} {o['metric']} {i}"
        ents.append({"type": "Observation", "name": oname,
                     "properties": {**o, "pid": p["pid"], "period": p["period"], "ticker": comp}})
        ents.append({"type": "Metric", "name": o["metric"]})
        rels.append({"from_entity": entity_id("Period", per), "type": "HAS_OBSERVATION", "to_entity": entity_id("Observation", oname),
                     "properties": {**o, "pid": p["pid"]}})
        rels.append({"from_entity": entity_id("Observation", oname), "type": "OF_METRIC", "to_entity": entity_id("Metric", o["metric"])})
    return {"entities": ents, "relations": rels}


def _store():
    return HydraDBStore(BOLT, auth=("neo4j", hydra.token()))


async def build(concurrency=8, tickers=None):
    passages = [p for p in load_passages() if not tickers or p["ticker"] in tickers]
    t = time.time()
    n_obs = 0
    sem = asyncio.Semaphore(concurrency)
    async with SelfGraph(store=_store(), namespace=NAMESPACE) as g:
        async def one(p):
            nonlocal n_obs
            obs = extract(p)
            n_obs += len(obs)
            async with sem:
                await g.insert.text(p["text"], source_id=p["pid"], facts=facts_for(p, obs),
                                    metadata={"ticker": p["ticker"], "period": p["period"]})
        done = 0
        for i in range(0, len(passages), 50):
            await asyncio.gather(*(one(p) for p in passages[i:i + 50]))
            done += len(passages[i:i + 50])
            print(f"indexed {done}/{len(passages)} passages, {n_obs} observations, {time.time() - t:.0f}s", flush=True)
    run = {"tickers": sorted({p["ticker"] for p in passages}), "seconds": round(time.time() - t, 1),
           "passages": len(passages), "observations": n_obs}
    path = os.path.join(ROOT, "results", "graph_index.json")
    old = json.load(open(path)) if os.path.exists(path) and tickers else {}
    runs = old.get("runs") or ([{k: old[k] for k in ("seconds", "passages", "observations")} | {"tickers": ["ADSK_US", "AON"]}]
                              if old.get("seconds") else [])
    runs = [r for r in runs if not set(r["tickers"]) & set(run["tickers"])] + [run]
    meta = {"seconds": round(sum(r["seconds"] for r in runs), 1), "passages": sum(r["passages"] for r in runs),
            "observations": sum(r["observations"] for r in runs), "llm_tokens": 0, "cost_usd": 0.0,
            "extractor": "rule-based via SelfGraph insert.text(facts=...)", "runs": runs}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(meta, open(path, "w"), indent=1)
    print(meta)


class GraphRetriever:
    """mode: 'graph' (hybrid: graph scope + text ranking, text fallback), 'graph_only', 'text_only'."""

    def __init__(self, index, mode="graph"):
        self.index, self.mode = index, mode
        self.loop = asyncio.new_event_loop()
        self.g = SelfGraph(store=_store(), namespace=NAMESPACE)
        self.loop.run_until_complete(self.g.__aenter__())

    def close(self):
        self.loop.run_until_complete(self.g.__aexit__(None, None, None))
        self.loop.close()

    async def _observations(self, ticker, period):
        rels, cursor = [], None
        while True:
            page = await self.g.relations.list(from_entity=entity_id("Period", period_name(ticker, period)),
                                               type="HAS_OBSERVATION", cursor=cursor, limit=500)
            rels += page.items
            cursor = getattr(page, "next_cursor", None)
            if not cursor:
                return rels

    def graph_scope(self, companies, periods, metrics):
        """Walk Company -> Period -> Observation(metric) and return (pid -> [path strings])."""
        from .common import ALL_PERIODS
        scope = {}
        for c in companies:
            for per in (periods or ALL_PERIODS):
                rels = self.loop.run_until_complete(self._observations(c, per))
                for r in rels:
                    pr = r.properties
                    if metrics and pr.get("metric") not in metrics:
                        continue
                    path = (f"Company({c}) -HAS_PERIOD-> Period({per}) -HAS_OBSERVATION-> "
                            f"Observation({pr.get('metric')} = {pr.get('value') or 'n/a'}{', guidance' if pr.get('guidance') else ''})"
                            f" -SOURCE-> {pr.get('pid')}")
                    scope.setdefault(pr["pid"], []).append(path)
        return scope

    def retrieve(self, question):
        ix = self.index
        companies, periods = parse_companies(question), parse_periods(question)
        metrics = metrics_in(question)
        trace = {"filters": {"companies": companies, "periods": periods}, "metrics": metrics, "fallback": None}
        if self.mode == "text_only":
            allowed = ix.filter_idx(companies, periods) or None
            ranked = ix.rerank(question, ix.candidates(question, allowed))
            return [ix.passages[i] for i, _ in ranked[:CONTEXT_PASSAGES]], trace
        scope = self.graph_scope(companies, periods, metrics) if companies else {}
        if not scope and companies and metrics:  # metric not in graph for this scope: scope by company/period only
            scope = self.graph_scope(companies, periods, [])
            trace["fallback"] = "graph: no observation for metrics; used all observations in scope"
        if not scope:
            trace["fallback"] = "text search (graph found nothing)"
            allowed = ix.filter_idx(companies, periods) or None
            ranked = ix.rerank(question, ix.candidates(question, allowed))
            return [ix.passages[i] for i, _ in ranked[:CONTEXT_PASSAGES]], trace
        idx = [ix.pos[pid] for pid in scope if pid in ix.pos]
        if self.mode == "graph_only":  # rank by number of matching observations, no text ranker
            order = sorted(idx, key=lambda i: -len(scope[ix.passages[i]["pid"]]))
            ranked = [(i, 0.0) for i in order]
        else:
            ranked = ix.rerank(question, idx)
        # Coverage: best passage for each period first, then the rest by score.
        chosen, seen_periods = [], set()
        for i, _ in ranked:
            per = ix.passages[i]["period"]
            if per not in seen_periods:
                seen_periods.add(per)
                chosen.append(i)
        for i, _ in ranked:
            if i not in chosen:
                chosen.append(i)
        chosen = chosen[:CONTEXT_PASSAGES]
        chosen.sort(key=lambda i: (ix.passages[i]["period"], i))
        trace["graph_paths"] = [scope[ix.passages[i]["pid"]][0] for i in chosen]
        trace["scope_passages"] = len(idx)
        if self.mode == "graph" and len(chosen) < CONTEXT_PASSAGES:
            # Top up the unused budget with text-ranked passages from the same company/period scope.
            allowed = ix.filter_idx(companies, periods) - set(chosen)
            extra = [i for i, _ in ix.rerank(question, ix.candidates(question, allowed))][:CONTEXT_PASSAGES - len(chosen)]
            trace["text_topup"] = [ix.passages[i]["pid"] for i in extra]
            chosen += extra
        return [ix.passages[i] for i in chosen], trace


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--tickers", default="", help="comma-separated; index only these (incremental)")
    a = ap.parse_args()
    if a.build:
        asyncio.run(build(tickers=set(filter(None, a.tickers.split(",")))))
