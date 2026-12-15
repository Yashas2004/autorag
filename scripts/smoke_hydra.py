"""Step 1: insert one transcript into HydraDB and read it back."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autorag import hydra
from autorag.data import chunk, load_transcripts

BASE = 9_000_000  # id range reserved for the smoke test

doc = [d for d in load_transcripts() if d["doc_id"] == "financials-AON-2022-q1"][0]
ps = chunk(doc)
t = time.time()
hydra.create_node("SmokeDoc", BASE, {"doc_id": doc["doc_id"], "ticker": doc["ticker"], "period": f"{doc['year']}-{doc['quarter']}"})
for i, p in enumerate(ps, 1):
    hydra.create_node("SmokePassage", BASE + i, {"pid": p["pid"], "text": p["text"]})
hydra.create_edges("HAS_PASSAGE", [(BASE, BASE + i) for i in range(1, len(ps) + 1)])
print(f"inserted 1 doc + {len(ps)} passages in {time.time() - t:.1f}s")
got = hydra.rows("MATCH (d:SmokeDoc)-[:HAS_PASSAGE]->(p:SmokePassage) WHERE d.ticker = $t AND d.period = $q RETURN p.pid AS pid, p.text AS text",
                 {"t": "AON", "q": "2022-q1"})
print(f"retrieved {len(got)} passages; first: {got[0]['pid']}: {got[0]['text'][:120]}...")
assert len(got) == len(ps)
print("SMOKE OK")
