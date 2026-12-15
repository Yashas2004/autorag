"""Thin HydraDB client over its HTTP query API (see hydradb README).

HydraDB 0.5 accepts: CREATE of one node with an integer `id` plus properties,
and `UNWIND $rows AS r CREATE ({id: r.a})-[:T]->({id: r.b})` for batched edges.
"""
import os

import requests

URL = os.environ.get("HYDRADB_HTTP", "http://127.0.0.1:8443")
TOKEN_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".hydradb", "auth-token")
_session = requests.Session()


def token():
    return os.environ.get("HYDRADB_TOKEN") or open(TOKEN_FILE).read().strip()


def query(cypher, params=None):
    body = {"cell_id": "cell-0", "query": cypher}
    if params:
        body["parameters"] = params
    r = _session.post(f"{URL}/v1/graphs/default/query", json=body, timeout=120, headers={
        "Authorization": f"Bearer {token()}", "X-Graph-Namespace": "default"})
    if r.status_code >= 400:
        raise RuntimeError(f"HydraDB {r.status_code}: {r.text[:500]}")
    return r.json()


def rows(cypher, params=None):
    """Run a read query; return list of dicts with plain values."""
    res = query(cypher, params)
    cols = res["columns"]
    return [{c: v.get("value") if isinstance(v, dict) else v for c, v in zip(cols, row)} for row in res["rows"]]


def create_node(label, nid, props):
    keys = ", ".join(f"{k}: ${k}" for k in props)
    query(f"CREATE (:{label} {{id: {int(nid)}{', ' + keys if keys else ''}}})", props)


def create_edges(rel, pairs, batch=500):
    pairs = [{"a": int(a), "b": int(b)} for a, b in pairs]
    for i in range(0, len(pairs), batch):
        query(f"UNWIND $rows AS r CREATE ({{id: r.a}})-[:{rel}]->({{id: r.b}})", {"rows": pairs[i:i + batch]})
