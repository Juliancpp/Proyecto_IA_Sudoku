#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export MODEL_VERSION=357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b
python - <<'PY'
import os,json,urllib.request
tags=json.load(urllib.request.urlopen(os.getenv("OLLAMA_URL","http://127.0.0.1:11434")+"/api/tags"))["models"]
assert any(m["name"]=="qwen2.5:3b" and m["digest"]==os.environ["MODEL_VERSION"] for m in tags)
PY
python code/diagnose.py
MODEL_VERSION= python code/bench.py --method ablation --deterministic-ablation --resume --results results/sudoku
for limit in 4 8 100; do
  for seed in 42 123 2026; do
    for method in hybrid llm_direct; do
      tokens=192
      if [ "$method" = hybrid ]; then tokens=64; fi
      python code/bench.py --results results/sudoku --resume --model qwen2.5:3b --method "$method" --max-tokens "$tokens" --limit "$limit" --seeds "$seed"
    done
  done
  python code/sudoku_report.py
  if [ "${1:-}" = pilot ] || { [ "${1:-}" = balanced ] && [ "$limit" = 8 ]; }; then break; fi
done
