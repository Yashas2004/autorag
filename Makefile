# Works on Windows (Git Bash / PowerShell with GNU make) and Unix.
ifeq ($(OS),Windows_NT)
PY := .venv/Scripts/python
else
PY := .venv/bin/python
endif

.PHONY: setup data hydradb index index-v2 eval eval-v2 eval-nocache ablation ask smoke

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

# Reruns every reported number: answers, scores, latency, tokens, bootstrap CI, viewer data, README tables.
eval:
	$(PY) -m autorag.evaluate
	$(PY) scripts/bootstrap.py
	$(PY) scripts/export_app_data.py
	$(PY) scripts/update_readme.py

eval-nocache:
	$(PY) -m autorag.evaluate --no-cache

# v2 (graph-derived vocabulary + baseline text fallback), 6 companies. Reruns every v2 number.
eval-v2:
	$(PY) -m autorag.evaluate --systems baseline,graph_v2 --tag v2
	$(PY) scripts/bootstrap.py answers_v2.jsonl graph_v2 bootstrap_v2.md
	$(PY) scripts/export_app_data.py answers_v2.jsonl app_data_v2.json v2
	$(PY) scripts/update_readme.py

index-v2:
	$(PY) -m autorag.graphrag_v2 --build

# Ablation (graph scope only, no text ranker or top-up). Last run in the 2-company setting (commit 5672af1).
ablation:
	$(PY) -m autorag.evaluate --systems baseline,graph,graph_only


ask:
	$(PY) -m autorag.ask "$(Q)"
