"""CLI: python -m autorag.ask "What was Autodesk's billings in each quarter of 2023?" [--system graph|baseline]

Prints the answer, the graph path and the source passages. Needs HydraDB running and the graph built.
"""
import argparse
import warnings

warnings.filterwarnings("ignore")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--system", default="graph", choices=["graph", "baseline"])
    a = ap.parse_args()
    from .common import answer
    from .data import load_passages
    from .textsearch import TextIndex
    index = TextIndex(load_passages())
    if a.system == "graph":
        from .graphrag import GraphRetriever
        g = GraphRetriever(index)
        passages, trace = g.retrieve(a.question)
        g.close()
    else:
        from . import baseline
        passages, trace = baseline.retrieve(index, a.question)
    res = answer(a.question, passages)
    print(f"\nANSWER ({a.system}):\n{res['text']}\n")
    print(f"SCOPE: {trace['filters']}" + (f"  metrics={trace.get('metrics')}" if "metrics" in trace else ""))
    if trace.get("fallback"):
        print(f"FALLBACK: {trace['fallback']}")
    if trace.get("graph_paths"):
        print("\nGRAPH PATH:")
        for p in trace["graph_paths"][:res["n_passages"]]:
            print("  " + p)
    print("\nSOURCES:")
    for i, p in enumerate(passages[:res["n_passages"]], 1):
        print(f"  [{i}] {p['pid']} ({p['company']}, {p['period']}): {p['text'][:200]}...")
    print(f"\n{res['prompt_tokens']}+{res['completion_tokens']} tokens, {res['latency_s']:.1f}s, ${res['cost_usd']:.5f}")


if __name__ == "__main__":
    main()
