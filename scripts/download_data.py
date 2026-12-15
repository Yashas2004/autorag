"""Download ECT-QA transcripts for the selected companies and the local (specific) questions."""
import os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from autorag.data import RAW
BASE = "https://huggingface.co/datasets/austinmyc/ECT-QA/resolve/main"
FILES = {"information_technology-ADSK_US", "financials-AON", "information_technology-BIDU_US", "financials-CINF", "consumer_discretionary-CROX", "information_technology-DXC",
         "energy-EOG", "information_technology-EPAM_US"}  # last 2: post-hackathon holdout

def get(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for attempt in range(4):
        try:
            urllib.request.urlretrieve(url, dst); return
        except Exception as e:
            time.sleep(2 * (attempt + 1)); err = e
    raise SystemExit(f"download failed: {url}: {err}")

for q in ("local_questions_old", "local_questions_new"):
    get(f"{BASE}/questions/{q}.json", os.path.join(RAW, "questions", q + ".json"))
for c in sorted(FILES):
    for y in range(2020, 2025):
        for qt in range(1, 5):
            era = "new" if y == 2024 else "old"
            name = f"{c}-{y}-q{qt}.json"
            get(f"{BASE}/data/{era}/{name}", os.path.join(RAW, "corpus", name))
print("data ok")
