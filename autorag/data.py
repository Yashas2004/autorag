"""Load the ECT-QA corpus and questions for the selected companies.

Question selection uses the dataset's evidence metadata only to decide which
questions are in scope (answerable from the selected companies alone). Gold
answers and evidence text are never used for indexing or retrieval.
"""
import glob
import json
import os
import random
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

# First 4 companies alphabetically by ticker. ADSK and AON were the first run (2 companies);
# BIDU and CINF were added afterwards with the method frozen.
FIRST_COMPANIES = {"ADSK_US": "ADSK US", "AON": "AON"}
FOUR_COMPANIES = {**FIRST_COMPANIES, "BIDU_US": "BIDU US", "CINF": "CINF"}
# Companies 5-6, added after v1 results were seen: the fresh test for v2.
SIX_COMPANIES = {**FOUR_COMPANIES, "CROX": "CROX", "DXC": "DXC"}  # file ticker -> evidence stock_code
# Companies 7-8 (next 2 alphabetically), added on branch post-hackathon after v3 was designed: the new held-out test.
HOLDOUT_COMPANIES = {"EOG": "EOG", "EPAM_US": "EPAM US"}
COMPANIES = {**SIX_COMPANIES, **HOLDOUT_COMPANIES}
N_TUNE = 10
SEED = 13


def load_transcripts():
    docs = []
    for path in sorted(glob.glob(os.path.join(RAW, "corpus", "*.json"))):
        d = json.load(open(path, encoding="utf-8"))
        docs.append({
            "doc_id": os.path.basename(path)[:-5],
            "company": d["company_name"],
            "ticker": d["stock_code"].replace(" ", "_"),
            "year": int(d["year"]),
            "quarter": d["quarter"].lower(),
            "text": d["cleaned_content"] or d["raw_content"],
        })
    return docs


def chunk(doc, max_words=120):
    """Split a transcript into passages on paragraph boundaries, ~max_words each."""
    paras = []
    for p in re.split(r"\n+", doc["text"]):
        p = p.strip()
        if not p:
            continue
        if len(p.split()) <= max_words:
            paras.append(p)
        else:  # long paragraph: split into sentences
            paras += [s for s in re.split(r"(?<=[.!?])\s+", p) if s]
    out, buf = [], []
    for p in paras:
        buf.append(p)
        if sum(len(b.split()) for b in buf) >= max_words:
            out.append(" ".join(buf))
            buf = []
    if buf:
        out.append(" ".join(buf))
    return [{
        "pid": f"{doc['doc_id']}#{i}",
        "doc_id": doc["doc_id"],
        "company": doc["company"],
        "ticker": doc["ticker"],
        "year": doc["year"],
        "quarter": doc["quarter"],
        "period": f"{doc['year']}-{doc['quarter']}",
        "text": t,
    } for i, t in enumerate(out)]


def load_passages():
    return [p for d in load_transcripts() for p in chunk(d)]


def load_questions():
    qs = []
    for name in ("local_questions_old", "local_questions_new"):
        qs += json.load(open(os.path.join(RAW, "questions", name + ".json"), encoding="utf-8"))
    def only(codes):
        return [q for q in qs if q["evidence_list"] and {e["stock_code"] for e in q["evidence_list"]} <= codes]
    # Ids and the tune/test split of the first run (ADSK, AON) stay fixed; added questions are all test.
    first = only(set(FIRST_COMPANIES.values()))
    added = [q for q in only(set(FOUR_COMPANIES.values())) if not any(q is f for f in first)]
    fresh = [q for q in only(set(SIX_COMPANIES.values())) if not any(q is f for f in first + added)]
    hold = [q for q in only(set(COMPANIES.values())) if not any(q is f for f in first + added + fresh)]
    sel = first + added + fresh + hold
    bounds = [(len(first), "first2"), (len(first) + len(added), "added2"), (len(first) + len(added) + len(fresh), "fresh2")]
    for i, q in enumerate(sel):
        q["qid"] = f"q{i:03d}"
        q["batch"] = next((b for n, b in bounds if i < n), "holdout2")
    ids = [q["qid"] for q in first]
    random.Random(SEED).shuffle(ids)
    tune = set(ids[:N_TUNE])
    for q in sel:
        q["split"] = "tune" if q["qid"] in tune else "test"
    return sel
