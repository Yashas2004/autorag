# Works on Windows (Git Bash / PowerShell with GNU make) and Unix.
ifeq ($(OS),Windows_NT)
PY := .venv/Scripts/python
else
PY := .venv/bin/python
endif

.PHONY: setup data hydradb index index-v2 eval eval-v1 eval-nocache ablation ask smoke

setup:
	python -m venv .venv
	$(PY) -m pip install -r requirements.txt

data:
	$(PY) scripts/download_data.py

hydradb:
	bash scripts/start_hydradb.sh

smoke:
	$(PY) scripts/smoke_hydra.py

index:
	$(PY) -m autorag.graphrag --build

# v1 target (frozen method). To reproduce v1's saved numbers exactly, use commit 6fd1228.
eval-v1:
	$(PY) -m autorag.evaluate
	$(PY) scripts/bootstrap.py
	$(PY) scripts/export_app_data.py
	$(PY) scripts/update_readme.py

eval-nocache:
	$(PY) -m autorag.evaluate --systems baseline,graph_v2 --tag v2 --no-cache

# Main eval: v2 + baseline, 6 companies. Reruns every headline number, CIs, app data and README tables.
eval:
	$(PY) -m autorag.evaluate --systems baseline,graph_v2 --tag v2
	$(PY) scripts/bootstrap.py answers_v2.jsonl graph_v2 bootstrap_v2.md
	$(PY) scripts/export_app_data.py answers_v2.jsonl app_data_v2.json v2
	$(PY) scripts/headline.py
	$(PY) scripts/update_readme.py

index-v2:
	$(PY) -m autorag.graphrag_v2 --build

# Ablation (graph scope only, no text ranker or top-up). Last run in the 2-company setting (commit 5672af1).
ablation:
	$(PY) -m autorag.evaluate --systems baseline,graph,graph_only


ask:
	$(PY) -m autorag.ask "$(Q)"

# --- branch post-hackathon: v3 (four generic fixes), holdout EOG + EPAM. Outputs go to results/post/. ---
index-v3:
	$(PY) -m autorag.graphrag_v3 --build

eval-v3:
	$(PY) -m autorag.evaluate --systems baseline,graph_v2,graph_v3 --split test --tag v3 --outdir post
	$(PY) scripts/post_report.py

eval-v3-tune:
	$(PY) -m autorag.evaluate --systems baseline,graph_v3 --split tune --tag v3tune --outdir post

guidance-check:
	$(PY) scripts/guidance_check.py
