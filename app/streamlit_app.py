"""autoRAG viewer: saved results from real eval runs. No live model, database or API key."""
import json
import os

import streamlit as st

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "app_data.json")

st.set_page_config(page_title="autoRAG: graph vs vector RAG on earnings calls", layout="wide")
d = json.load(open(DATA, encoding="utf-8"))
meta = d["meta"]

st.title("autoRAG: earnings-call QA, graph RAG vs vector RAG")
st.warning(f"**Saved results, not live.** Every answer below was produced by `make eval` on {meta['when']} "
           f"with model `{meta['model']}` and saved to the repo. Nothing is generated in this app.")

st.subheader("Scores")
systems = list(d["summary"].keys())
rows = []
for key in sorted({k for s in d["summary"].values() for k in s}, key=lambda k: (not k.startswith("test"), "all" not in k, k)):
    row = {"split / question type": key}
    for s in systems:
        a = d["summary"][s].get(key)
        if a:
            row["n"] = a["n"]
            row[f"{s} accuracy"] = a["accuracy"]
            row[f"{s} num recall"] = a["num_recall"]
            row[f"{s} latency s"] = a["latency_s"]
    rows.append(row)
st.dataframe(rows, width="stretch", hide_index=True)
st.caption("Accuracy: LLM-judge score (correct 1, partial 0.5). Num recall: share of gold-answer numbers in the answer. "
           "'tune' questions were used for development; 'test' questions were not.")

st.subheader("Browse questions")
qs = d["questions"]
c1, c2 = st.columns([1, 3])
split = c1.radio("Split", ["test", "tune", "all"], horizontal=True)
qs = [q for q in qs if split == "all" or q["split"] == split]
labels = [f"{q['qid']} [{q['question_type']}{', added company' if q.get('batch') == 'added2' else ''}] {q['question']}" for q in qs]
q = qs[c2.selectbox("Question", range(len(qs)), format_func=lambda i: labels[i])]

st.markdown(f"**Question:** {q['question']}")
st.success(f"**Gold answer (dataset):** {q['gold']}")
cols = st.columns(len(q["systems"]))
for col, (name, s) in zip(cols, sorted(q["systems"].items())):
    with col:
        st.markdown(f"### {name}")
        st.caption(f"judge {s['judge']} · num recall {s['num_recall']} · {s['latency_s']} s")
        st.write(s["answer"])
        t = s["trace"]
        st.markdown("**Graph path**" if t.get("graph_paths") else "**Retrieval**")
        if t.get("graph_paths"):
            st.code("\n".join(t["graph_paths"]), language=None)
        st.caption(f"filters: {t.get('filters')}" + (f" · metrics: {t.get('metrics')}" if t.get("metrics") is not None else "")
                   + (f" · fallback: {t['fallback']}" if t.get("fallback") else ""))
        st.markdown("**Sources**")
        for i, src in enumerate(s["sources"], 1):
            with st.expander(f"[{i}] {src['company']} {src['period']} ({src['pid']})"):
                st.write(src["excerpt"] + "...")
