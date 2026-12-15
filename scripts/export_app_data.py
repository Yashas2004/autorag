"""Bundle saved eval runs for the hosted Streamlit app (no HydraDB, no API key online).

Writes results/app_data.json: per question, both systems' answers, the gold answer, graph paths,
and short source excerpts (first 400 chars of each cited passage; the dataset itself is not committed).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autorag.data import ROOT, load_passages

EXCERPT = 400


def main(answers="answers.jsonl", out="app_data.json", label=""):
    res = os.path.join(ROOT, "results")
    texts = {p["pid"]: p for p in load_passages()}
    rows = [json.loads(l) for l in open(os.path.join(res, answers), encoding="utf-8")]
    summary = json.load(open(os.path.join(res, answers.replace("answers", "summary").replace(".jsonl", ".json"))))
    qs = {}
    for r in rows:
        q = qs.setdefault(r["qid"], {"qid": r["qid"], "question": r["question"], "gold": r["gold"],
                                     "split": r["split"], "batch": r.get("batch", "first2"), "question_type": r["question_type"], "systems": {}})
        q["systems"][r["system"]] = {
            "answer": r["pred"], "judge": r["judge"], "num_recall": r["num_recall"],
            "latency_s": round(r["retrieval_s"] + r["llm_s"], 2), "trace": r["trace"],
            "sources": [{"pid": pid, "period": texts[pid]["period"], "company": texts[pid]["company"],
                         "excerpt": texts[pid]["text"][:EXCERPT]} for pid in r["sources"] if pid in texts],
        }
    data = {"meta": {**summary["meta"], "label": label}, "summary": summary["summary"],
            "questions": sorted(qs.values(), key=lambda q: q["qid"])}
    json.dump(data, open(os.path.join(res, out), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote results/{out} with {len(qs)} questions")


if __name__ == "__main__":
    main(*sys.argv[1:])
