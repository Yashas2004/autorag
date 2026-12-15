# Works on Windows (Git Bash / PowerShell with GNU make) and Unix.
ifeq ($(OS),Windows_NT)
PY := .venv/Scripts/python
else
PY := .venv/bin/python
endif

.PHONY: setup data hydradb index eval eval-nocache eval-tune ask smoke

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


ask:
	$(PY) -m autorag.ask "$(Q)"
