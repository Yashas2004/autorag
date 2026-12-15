"""Headline table from saved runs: v1 (frozen), v2 post-hoc, v2 clean fresh test. Writes results/headline.md."""
import json, os, random, statistics
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "results")
SETS = [("v1 (frozen): 4 companies, held-out", "v1/answers.jsonl", "graph", {"first2", "added2"}),
        ("v2 post-hoc: v1's 72 questions", "answers_v2.jsonl", "graph_v2", {"first2", "added2"}),
        ("v2 clean test: CROX + DXC (fresh)", "answers_v2.jsonl", "graph_v2", {"fresh2"})]

def ci(pairs):
    rng = random.Random(0)
    b = sorted(sum(g - x for g, x in (rng.choice(pairs) for _ in pairs)) / len(pairs) for _ in range(10000))
    return b[249], b[9749]

def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None

lines = ["| run | question type | n | graph acc | baseline acc | diff [95% CI] | graph num_recall | baseline num_recall | cost/q graph, baseline | latency/q s graph, baseline |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for name, f, sysn, batches in SETS:
    rows = [json.loads(l) for l in open(os.path.join(R, f), encoding="utf-8")]
    rows = [r for r in rows if r["split"] == "test" and r.get("batch", "first2") in batches]
    types = ["all"] + sorted({r["question_type"] for r in rows})
    for t in types:
        g = {r["qid"]: r for r in rows if r["system"] == sysn and (t == "all" or r["question_type"] == t)}
        b = {r["qid"]: r for r in rows if r["system"] == "baseline" and r["qid"] in g}
        pairs = [(g[q]["judge"], b[q]["judge"]) for q in g]
        lo, hi = ci(pairs)
        d = mean(x - y for x, y in pairs)
        f3 = lambda v: "-" if v is None else f"{v:.3f}"
        lat = lambda rs: mean(r["retrieval_s"] + r["llm_s"] for r in rs)
        lines.append(f"| {name if t == 'all' else ''} | {t.replace('|', ' / ')} | {len(pairs)} | {f3(mean(x for x, _ in pairs))} | "
                     f"{f3(mean(y for _, y in pairs))} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | {f3(mean(r['num_recall'] for r in g.values()))} | "
                     f"{f3(mean(r['num_recall'] for r in b.values()))} | ${mean(r['cost_usd'] for r in g.values()):.4f}, ${mean(r['cost_usd'] for r in b.values()):.4f} | "
                     f"{lat(g.values()):.1f}, {lat(b.values()):.1f} |")
md = ("Accuracy = LLM-judge score (correct 1, partial 0.5). diff = graph - baseline, paired bootstrap 95% CI "
      "(10,000 resamples, seed 0). num_recall = share of gold-answer numbers in the answer. Cost is $0 because "
      "the model is local. Latency = retrieval + answer generation.\n\n" + "\n".join(lines) + "\n")
open(os.path.join(R, "headline.md"), "w", encoding="utf-8").write(md)
print(md)
