"""Paired bootstrap 95% CI on the accuracy difference (graph - baseline), test split, from results/answers.jsonl."""
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = os.path.join(ROOT, "results", sys.argv[1] if len(sys.argv) > 1 else "answers.jsonl")
rows = [json.loads(l) for l in open(path, encoding="utf-8")]
out = []
for split, batch in (("test", None), ("test", "first2"), ("test", "added2"), ("tune", None)):
    for metric in ("judge", "num_recall"):
        by = {}
        for r in rows:
            if r["split"] == split and (batch is None or r.get("batch", "first2") == batch) and r["system"] in ("graph", "baseline") and r[metric] is not None:
                by.setdefault(r["qid"], {})[r["system"]] = r[metric]
        pairs = [(v["graph"], v["baseline"]) for v in by.values() if len(v) == 2]
        if not pairs:
            continue
        diff = sum(g - b for g, b in pairs) / len(pairs)
        rng = random.Random(0)
        boots = sorted(sum(g - b for g, b in (rng.choice(pairs) for _ in pairs)) / len(pairs) for _ in range(10000))
        lo, hi = boots[249], boots[9749]
        out.append(f"| {split}{' (' + batch + ' companies)' if batch else ''} | {metric} | {len(pairs)} | {diff:+.3f} | [{lo:+.3f}, {hi:+.3f}] |")
md = ("#### Paired bootstrap (graph - baseline), 10,000 resamples, seed 0\n\n| split | metric | n | mean diff | 95% CI |\n"
      "|---|---|---|---|---|\n" + "\n".join(out) + "\n")
open(os.path.join(ROOT, "results", "bootstrap.md"), "w", encoding="utf-8").write(md)
print(md)
