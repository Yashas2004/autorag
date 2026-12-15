"""One LLM for both systems and the judge, with an on-disk cache.

LLM_PROVIDER=ollama (default, local llama3, $0) or openai (any OpenAI-compatible API).
For openai: LLM_MODEL (default gpt-4o-mini), LLM_BASE_URL (default https://api.openai.com/v1),
LLM_API_KEY (falls back to OPENAI_API_KEY). Read from the environment or .env.
NO_CACHE=1 bypasses the cache entirely (no reads, no writes).
Judge: JUDGE_PROVIDER / JUDGE_MODEL (default: same as the answer model) so the grader can be a different model.
"""
import hashlib
import json
import os
import sqlite3
import time
import urllib.request

from .data import ROOT


def _load_env():
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()
PROVIDER = os.environ.get("LLM_PROVIDER", "ollama")
MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini" if PROVIDER == "openai" else "llama3")
JUDGE_PROVIDER = os.environ.get("JUDGE_PROVIDER", PROVIDER)
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", MODEL if JUDGE_PROVIDER == PROVIDER else
                             ("gpt-4o-mini" if JUDGE_PROVIDER == "openai" else "llama3"))
OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
# USD per 1M tokens (input, output). Local models cost $0.
PRICES = {"gpt-4o-mini": (0.15, 0.60)}
_db = None


def cost_usd(prompt_tokens, completion_tokens, provider=None, model=None):
    provider, model = provider or PROVIDER, model or MODEL
    pi, po = PRICES.get(model, (0.0, 0.0)) if provider == "openai" else (0.0, 0.0)
    return (prompt_tokens * pi + completion_tokens * po) / 1e6


def _cache():
    global _db
    if _db is None:
        os.makedirs(os.path.join(ROOT, "cache"), exist_ok=True)
        _db = sqlite3.connect(os.path.join(ROOT, "cache", "llm.sqlite"))
        _db.execute("CREATE TABLE IF NOT EXISTS c (k TEXT PRIMARY KEY, v TEXT)")
    return _db


def _post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=900))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 4 and b"insufficient_quota" not in e.read():
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"LLM HTTP {e.code}") from None


def chat(prompt, system="", max_tokens=300, provider=None, model=None):
    """Return dict(text, prompt_tokens, completion_tokens, latency_s, cost_usd, cached)."""
    PROVIDER, MODEL = provider or globals()["PROVIDER"], model or globals()["MODEL"]
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    if PROVIDER == "openai":
        payload = {"model": MODEL, "temperature": 0, "seed": 0, "max_tokens": max_tokens, "messages": messages}
    else:
        payload = {"model": MODEL, "stream": False, "messages": messages,
                   "options": {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": max_tokens}}
    key = hashlib.sha256(json.dumps([PROVIDER, payload], sort_keys=True).encode()).hexdigest()
    db = _cache()
    if os.environ.get("NO_CACHE") != "1":
        hit = db.execute("SELECT v FROM c WHERE k=?", (key,)).fetchone()
        if hit:
            out = json.loads(hit[0])
            out["cached"] = True
            return out
    t = time.time()
    if PROVIDER == "openai":
        base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        key = os.environ.get("LLM_API_KEY") or os.environ["OPENAI_API_KEY"]
        d = _post(f"{base}/chat/completions", payload, {"Authorization": "Bearer " + key})
        out = {"text": d["choices"][0]["message"]["content"].strip(),
               "prompt_tokens": d["usage"]["prompt_tokens"], "completion_tokens": d["usage"]["completion_tokens"]}
    else:
        d = _post(f"{OLLAMA}/api/chat", payload, {})
        out = {"text": d["message"]["content"].strip(),
               "prompt_tokens": d.get("prompt_eval_count", 0), "completion_tokens": d.get("eval_count", 0)}
    out["latency_s"] = time.time() - t
    out["cost_usd"] = cost_usd(out["prompt_tokens"], out["completion_tokens"], PROVIDER, MODEL)
    if os.environ.get("NO_CACHE") != "1":  # a no-cache run never overwrites the cached run
        db.execute("INSERT OR REPLACE INTO c VALUES (?,?)", (key, json.dumps(out)))
        db.commit()
    out["cached"] = False
    return out


def judge_chat(prompt, system="", max_tokens=5):
    return chat(prompt, system=system, max_tokens=max_tokens, provider=JUDGE_PROVIDER, model=JUDGE_MODEL)
