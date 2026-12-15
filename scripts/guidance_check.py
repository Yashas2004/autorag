"""Fix 3 check: guidance flag by sentence (v2) vs by clause (v3).

Counts flags over every observation, then samples 20 observations v2 flagged as guidance (random seed 0;
the clause rule can only remove flags, so only these can change). Manual labels for the sample, if present,
are read from results/post/guidance_sample_labels.json ({"<pid>|<metric>|<value>": {"guidance": bool, "why": str}}),
and the script reports each rule's agreement with them. Writes results/post/guidance_check.md.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autorag import graphrag_v2, graphrag_v3
from autorag.data import ROOT, load_passages
from autorag.graphrag import _SENT

OUT = os.path.join(ROOT, "results", "post")
rows = []
for p in load_passages():
    v3 = {(o["metric"], o["value"]): o for o in graphrag_v3.extract(p)}
    for o in graphrag_v2.extract(p):
        n = v3[(o["metric"], o["value"])]
        sent = next((s for s in _SENT.split(p["text"]) if o["value"] in s), "")
        rows.append({"key": f"{p['pid']}|{o['metric']}|{o['value']}", "v2": o["guidance"], "v3": n["guidance"],
                     "scope": n["scope"], "sentence": sent})
flag2, flag3 = sum(r["v2"] for r in rows), sum(r["v3"] for r in rows)
sample = random.Random(0).sample([r for r in rows if r["v2"]], 20)
lab_path = os.path.join(OUT, "guidance_sample_labels.json")
labels = json.load(open(lab_path, encoding="utf-8")) if os.path.exists(lab_path) else {}
labels.pop("_note", None)
lines = [f"Observations: {len(rows)}. Flagged guidance: sentence rule (v2) {flag2}, clause rule (v3) {flag3} "
         f"({flag2 - flag3} flags removed).", "",
         "Sample: 20 observations the v2 rule flagged (random, seed 0). `label` is a manual reading of the "
         "sentence (is this value a forecast?), saved in guidance_sample_labels.json; it is a judgement, not a gold label.", "",
         "| # | observation (pid / metric / value) | v2 | v3 | label | sentence |", "|---|---|---|---|---|---|"]
for i, r in enumerate(sample, 1):
    lab = labels.get(r["key"], {}).get("guidance")
    lines.append(f"| {i} | {r['key'].replace('|', ' / ')} | {r['v2']} | {r['v3']} | {'-' if lab is None else lab} | "
                 f"{r['sentence'][:220].replace('|', '/')} |")
lab = [(r, labels[r["key"]]["guidance"]) for r in sample if r["key"] in labels]
if lab:
    a2 = sum(r["v2"] == g for r, g in lab)
    a3 = sum(r["v3"] == g for r, g in lab)
    lines += ["", f"Agreement with the manual labels on {len(lab)} sampled observations: v2 {a2}/{len(lab)}, v3 {a3}/{len(lab)}."]
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "guidance_check.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
