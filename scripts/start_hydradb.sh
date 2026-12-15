#!/usr/bin/env bash
# Start a local single-node HydraDB (dev only; plaintext, loopback-only ports).
set -e
cd "$(dirname "$0")/.."
mkdir -p .hydradb/store
[ -f .hydradb/auth-token ] || printf '%s\n' 'local-development-token-32-bytes' > .hydradb/auth-token
if docker ps -a --format '{{.Names}}' | grep -qx hydradb; then docker start hydradb >/dev/null; else
MSYS_NO_PATHCONV=1 docker run -d --name hydradb \
  -p 127.0.0.1:7687:7687 -p 127.0.0.1:8443:8443 -p 127.0.0.1:9090:9090 \
  -v "$(pwd -W 2>/dev/null || pwd)/.hydradb/store:/data" \
  -v "$(pwd -W 2>/dev/null || pwd)/.hydradb/auth-token:/run/secrets/auth-token:ro" \
  -e CLOUD_PROVIDER=local -e LOCAL_PATH=/data \
  -e GRAPH_NAMESPACE=default -e GRAPH_ID=default \
  -e GRAPH_CELL_ID=cell-0 -e GRAPH_CELLS=cell-0 -e GRAPH_NODE_ID=node-0 \
  -e GRAPH_ADVERTISED_BOLT_ADDR=127.0.0.1:7687 \
  -e GRAPH_BOLT_NODE_ADDRESSES=node-0=127.0.0.1:7687 \
  -e GRAPH_AUTH_TOKEN_FILE=/run/secrets/auth-token -e GRAPH_ALLOW_PLAINTEXT=true \
  -e GRAPH_USAGE_REPORT_ENABLED=false \
  ghcr.io/hydra-db/hydradb:0.5.0 >/dev/null
fi
for i in $(seq 1 30); do curl -fsS http://127.0.0.1:9090/readyz >/dev/null 2>&1 && { echo "HydraDB READY"; exit 0; }; sleep 2; done
echo "HydraDB not ready"; exit 1
