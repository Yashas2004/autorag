"""Branch post-hackathon report: v3 vs v2 vs baseline, next to the saved submission (main) results.

Reads results/post/answers_v3.jsonl (this branch's run) and results/answers_v2.jsonl (main's saved run, commit
55745a3) and writes results/post/report.md. Paired bootstrap 95% CI, 10,000 resamples, seed 0.
"""
import json
import os
import random
import statistics
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "results")
SETS = [("v1's 72 (ADSK, AON, BIDU, CINF): post-hoc, seen", {"first2", "added2"}),
        ("CROX + DXC (42): was the clean test, now seen (q119 drove v3)", {"fresh2"}),
        ("EOG + EPAM (79): new held-out test, unseen", {"holdout2"})]


def load(path, label):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    return [dict(r, run=label) for r in rows if r["split"] == "test"]


def ci(pairs):
    rng = random.Random(0)
    b = sorted(sum(x - y for x, y in (rng.choice(pairs) for _ in pairs)) / len(pairs) for _ in range(10000))
    return b[249], b[9749]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None


def compare(a, b, metric):
    q = sorted(set(a) & set(b))
    pairs = [(a[k][metric], b[k][metric]) for k in q if a[k][metric] is not None and b[k][metric] is not None]
    if not pairs:
        return "-"
    lo, hi = ci(pairs)
    return f"{mean(x - y for x, y in pairs):+.3f} [{lo:+.3f}, {hi:+.3f}] (n={len(pairs)})"


post_meta = json.load(open(os.path.join(R, "post", "summary_v3.json")))["meta"]
main_meta = json.load(open(os.path.join(R, "summary_v2.json")))["meta"]
post = load(os.path.join(R, "post", "answers_v3.jsonl"), "post")
main = load(os.path.join(R, "answers_v2.jsonl"), "main")
c = post_meta.get("commit", "?") + (" +uncommitted" if post_meta.get("dirty") else "")
f3 = lambda v: "-" if v is None else f"{v:.3f}"

out = [f"# Branch post-hackathon results (run at commit {c}, {post_meta['when']}; answer model `{post_meta['model']}`, "
       f"judge `{post_meta.get('judge_model', post_meta['model'])}`)", "",
       "Same answer model, prompt, judge and context budget (12 passages / 2,200 words) for every system. "
       f"Submission numbers are from main's saved run (`results/answers_v2.jsonl`, commit 55745a3, {main_meta['when']}). "
       "This branch's corpus adds EOG and EPAM, which changes BM25 statistics, so baseline and v2 answers on old "
       "questions can differ slightly from main's.", "",
       "Accuracy = LLM-judge score (CORRECT 1, PARTIAL 0.5). Diffs are paired, with bootstrap 95% CIs.", ""]
for name, batches in SETS:
    by = {}
    for r in post + main:
        if r.get("batch", "first2") in batches:
            by.setdefault((r["run"], r["system"]), {})[r["qid"]] = r
    B, V2, V3 = by.get(("post", "baseline"), {}), by.get(("post", "graph_v2"), {}), by.get(("post", "graph_v3"), {})
    mB, mV2 = by.get(("main", "baseline"), {}), by.get(("main", "graph_v2"), {})
    out += [f"## {name}", "", "| system (run) | n | accuracy | num_recall |", "|---|---|---|---|"]
    for lab, d in ((f"baseline (main 55745a3)", mB), (f"v2 (main 55745a3)", mV2),
                   (f"baseline ({c})", B), (f"v2 ({c})", V2), (f"v3 ({c})", V3)):
        if d:
            out.append(f"| {lab} | {len(d)} | {f3(mean(r['judge'] for r in d.values()))} | "
                       f"{f3(mean(r['num_recall'] for r in d.values()))} |")
    out += ["", "| comparison | accuracy diff [95% CI] | num_recall diff [95% CI] |", "|---|---|---|"]
    for lab, a, b in (("v3 - baseline", V3, B), ("v2 - baseline", V2, B), ("v3 - v2", V3, V2)):
        if a and b:
            out.append(f"| {lab} | {compare(a, b, 'judge')} | {compare(a, b, 'num_recall')} |")
    if V3:
        fb = Counter((r["trace"].get("fallback") or "graph path").split(" (")[-1].rstrip(")") for r in V3.values())
        miss = sum(1 for r in V3.values() if r["trace"].get("missing_periods"))
        out += ["", f"v3 retrieval routes: " + ", ".join(f"{k}: {v}" for k, v in fb.most_common()) +
                f". Questions with a missing-quarter note: {miss}."]
    if "holdout2" in batches and V3:
        out += ["", "By question type (v3 - baseline, accuracy):", "", "| question type | n | v3 | baseline | diff [95% CI] |",
                "|---|---|---|---|---|"]
        for t in sorted({r["question_type"] for r in V3.values()}):
            a = {k: r for k, r in V3.items() if r["question_type"] == t}
            b = {k: B[k] for k in a if k in B}
            out.append(f"| {t.replace('|', ' / ')} | {len(a)} | {f3(mean(r['judge'] for r in a.values()))} | "
                       f"{f3(mean(r['judge'] for r in b.values()))} | {compare(a, b, 'judge').split(' (n')[0]} |")
    out.append("")
lat = {s: mean(r["retrieval_s"] + r["llm_s"] for r in post if r["system"] == s) for s in ("baseline", "graph_v2", "graph_v3")}
gi = post_meta.get("graph_indexing", {})
out += ["## Cost and latency", "",
        f"Mean latency per question (retrieval + answer, s): " + ", ".join(f"{s} {v:.1f}" for s, v in lat.items() if v) +
        ". Cost $0 (local model).",
        f"v3 graph index (8 companies): {gi.get('seconds')} s, {gi.get('observations')} observations, no LLM calls.", ""]
open(os.path.join(R, "post", "report.md"), "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
