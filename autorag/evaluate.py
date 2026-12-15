"""Run both systems on the in-scope questions and score them.

Usage: python -m autorag.evaluate [--systems baseline,graph] [--no-cache]
Gold answers are used only here, for scoring, after the answer is produced.
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import time
from collections import defaultdict

from . import llm
from .common import answer
from .data import ROOT, load_passages, load_questions

RESULTS = os.path.join(ROOT, "results")

JUDGE_SYSTEM = ("You grade answers to financial questions against a reference answer. "
                "Reply with exactly one word: CORRECT if the candidate states the same key facts and "
                "conclusion as the reference (minor wording or rounding differences are fine), PARTIAL if it "
                "gets some but not all of the key facts, WRONG otherwise.")

_num = re.compile(r"\d+(?:\.\d+)?")


def numbers(s):
    return {n.rstrip("0").rstrip(".") if "." in n else n for n in _num.findall(s.replace(",", ""))}


def judge(question, gold, pred):
    r = llm.judge_chat(f"Question: {question}\nReference answer: {gold}\nCandidate answer: {pred}\nGrade:",
                       system=JUDGE_SYSTEM, max_tokens=5)
    w = r["text"].strip().upper()
    score = 1.0 if w.startswith("CORRECT") else 0.5 if w.startswith("PARTIAL") else 0.0
    return score, r


def num_recall(gold, pred):
    g = numbers(gold) - {"2020", "2021", "2022", "2023", "2024", "1", "2", "3", "4"}
    return None if not g else len(g & numbers(pred)) / len(g)


def run_system(name, retrieve_fn, questions):
    rows = []
    for q in questions:
        t0 = time.time()
        passages, trace = retrieve_fn(q["question"])
        t_ret = time.time() - t0
        res = answer(q["question"], passages)
        if trace.get("answer_note"):  # v3: say which quarters had no structured evidence (not an LLM output)
            res["text"] += "\n\n" + trace["answer_note"]
        score, jr = judge(q["question"], q["answer"], res["text"])
        rows.append({
            "qid": q["qid"], "split": q["split"], "batch": q["batch"], "question_type": q["question_type"], "system": name,
            "question": q["question"], "gold": q["answer"], "pred": res["text"],
            "judge": score, "num_recall": num_recall(q["answer"], res["text"]),
            "retrieval_s": round(t_ret, 3), "llm_s": round(res["latency_s"], 3), "cached": res["cached"],
            "latency_s": round(t_ret + (0 if res["cached"] else res["latency_s"]), 3),
            "prompt_tokens": res["prompt_tokens"], "completion_tokens": res["completion_tokens"],
            "judge_tokens": jr["prompt_tokens"] + jr["completion_tokens"], "cost_usd": res["cost_usd"],
            "n_passages": res["n_passages"], "sources": [p["pid"] for p in passages[:res["n_passages"]]],
            "trace": trace,
        })
        print(f"{name} {q['qid']} judge={score} nr={rows[-1]['num_recall']} {rows[-1]['latency_s']}s", flush=True)
    return rows


def summarize(rows):
    def agg(rs):
        nr = [r["num_recall"] for r in rs if r["num_recall"] is not None]
        return {"n": len(rs), "accuracy": round(statistics.mean(r["judge"] for r in rs), 3),
                "num_recall": round(statistics.mean(nr), 3) if nr else None,
                "latency_s": round(statistics.mean(r["retrieval_s"] + r["llm_s"] for r in rs), 2),
                "prompt_tokens": round(statistics.mean(r["prompt_tokens"] for r in rs)),
                "completion_tokens": round(statistics.mean(r["completion_tokens"] for r in rs)),
                "cost_usd": round(statistics.mean(r["cost_usd"] for r in rs), 6)}
    out = defaultdict(dict)
    by = defaultdict(list)
    for r in rows:
        by[(r["system"], r["split"], "all")].append(r)
        if r["split"] == "test":  # held-out questions by company batch
            by[(r["system"], "test", f"all, {r.get('batch', 'first2')} companies")].append(r)
            if r.get("batch") in ("first2", "added2"):  # the 72 questions v1 was tested on
                by[(r["system"], "test", "all, v1's 72 (first2+added2)")].append(r)
        by[(r["system"], r["split"], r["question_type"])].append(r)
    for (s, split, qt), rs in sorted(by.items()):
        out[s][f"{split}/{qt}"] = agg(rs)
    return out


def to_markdown(summary, meta):
    lines = [f"# Results ({meta['when']}, model `{meta['model']}`, judge `{meta.get('judge_model', meta['model'])}`, "
             f"cache {'off' if meta['no_cache'] else 'on'}, commit {meta.get('commit', '?')}{' +uncommitted changes' if meta.get('dirty') else ''})", "",
             "Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.",
             "Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).", ""]
    keys = sorted({k for s in summary.values() for k in s}, key=lambda k: (k.split("/")[0] != "test", k.split("/")[1] != "all", k))
    lines.append("| split / type | " + " | ".join(f"{s} acc | {s} num_recall | {s} latency s | {s} prompt tok" for s in summary) + " | n |")
    lines.append("|---" * (1 + 4 * len(summary) + 1) + "|")
    for k in keys:
        cells, n = [], ""
        for s in summary:
            a = summary[s].get(k)
            cells += [str(a["accuracy"]), str(a["num_recall"]), str(a["latency_s"]), str(a["prompt_tokens"])] if a else ["-"] * 4
            n = a["n"] if a else n
        lines.append(f"| {k.replace('|', ' / ')} | " + " | ".join(cells) + f" | {n} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default="baseline,graph")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--split", default="all", choices=["all", "tune", "test"])
    ap.add_argument("--tag", default="", help="suffix for result files, e.g. v2")
    ap.add_argument("--outdir", default="", help="subfolder of results/, e.g. post")
    ap.add_argument("--batches", default="", help="comma-separated batches to run, e.g. fresh2,holdout2")
    a = ap.parse_args()
    if a.no_cache:
        os.environ["NO_CACHE"] = "1"
    questions = [q for q in load_questions() if (a.split == "all" or q["split"] == a.split)
                 and (not a.batches or q["batch"] in a.batches.split(","))]
    out_dir = os.path.join(RESULTS, a.outdir)
    from .textsearch import TextIndex
    t = time.time()
    index = TextIndex(load_passages())
    indexing = {"text_index_s": round(time.time() - t, 1), "passages": len(index.passages)}
    rows = []
    for s in a.systems.split(","):
        if s == "baseline":
            from . import baseline
            rows += run_system(s, lambda q: baseline.retrieve(index, q), questions)
        elif s == "graph":
            from . import graphrag
            g = graphrag.GraphRetriever(index)
            rows += run_system(s, g.retrieve, questions)
            g.close()
        elif s == "graph_v2":
            from . import graphrag_v2
            g = graphrag_v2.GraphRetrieverV2(index)
            rows += run_system(s, g.retrieve, questions)
            g.close()
        elif s == "graph_v3":
            from . import graphrag_v3
            g = graphrag_v3.GraphRetrieverV3(index)
            rows += run_system(s, g.retrieve, questions)
            g.close()
        elif s in ("graph_only", "text_only"):
            from . import graphrag
            g = graphrag.GraphRetriever(index, mode=s)
            rows += run_system(s, g.retrieve, questions)
            g.close()
    os.makedirs(out_dir, exist_ok=True)
    git = lambda *c: subprocess.run(["git", *c], cwd=os.path.dirname(RESULTS), capture_output=True, text=True).stdout.strip()
    meta = {"when": time.strftime("%Y-%m-%d %H:%M"), "model": llm.MODEL, "judge_model": llm.JUDGE_MODEL,
            "no_cache": a.no_cache, "indexing": indexing, "commit": git("rev-parse", "--short", "HEAD"),
            "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}
    gi = os.path.join(RESULTS, "post/graph_index_v3.json" if "graph_v3" in a.systems else
                      "graph_index_v2.json" if "graph_v2" in a.systems else "graph_index.json")
    if os.path.exists(gi):
        meta["graph_indexing"] = json.load(open(gi))
    summary = summarize(rows)
    tag = ("_" + a.tag if a.tag else "") + ("_nocache" if a.no_cache else "")
    with open(os.path.join(out_dir, f"answers{tag}.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump({"meta": meta, "summary": summary}, open(os.path.join(out_dir, f"summary{tag}.json"), "w"), indent=1)
    md = to_markdown(summary, meta)
    md += f"\nIndexing: text index (BM25 + embeddings) {indexing['text_index_s']}s over {indexing['passages']} passages, $0.\n"
    if "graph_indexing" in meta:
        gm = meta["graph_indexing"]
        md += f"Graph index (SelfGraph -> HydraDB): {gm.get('seconds')}s, {gm.get('observations')} observations, LLM tokens {gm.get('llm_tokens', 0)}, $0.\n"
    open(os.path.join(out_dir, f"summary{tag}.md"), "w", encoding="utf-8").write(md)
    print(md)


if __name__ == "__main__":
    main()
