"""Host-only fixture study. Five generation calls at most, no retries."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

from backend import atomic
from protocol import encoded

root = Path(__file__).resolve().parents[1]
out = root/"results/technical_validation"
cache = out/"cache"
url = os.environ.get("OLLAMA_URL","http://127.0.0.1:11434").rstrip("/")
model = os.environ.get("MODEL","qwen2.5:3b")


def api(route):
    with urlopen(url+"/api/"+route, timeout=10) as response:
        return json.load(response)


def main():
    version = api("version")
    tag = next((m for m in api("tags")["models"] if m["name"]==model),None)
    if not tag:
        raise SystemExit(f"Falta modelo {model}")
    env = dict(os.environ,MODEL=model, MODEL_VERSION=tag["digest"],CAPSTONE_ADAPTER="fixture_adapter",
               PYTHONPATH=str(root/"code/tests"))
    def command(*args):
        subprocess.run([sys.executable,*map(str,args)],env=env,cwd=root,check=True)
    def run(method, directory=out, mode="on"):
        command("code/bench.py","--method",method,"--limit","1","--seeds","42","--experiment-id","fixture-ollama",
                "--max-tokens","128","--temperature","0.2","--retries","0","--cache",mode,
                "--cache-dir",cache,"--results",directory,"--resume")
    for method in ("dev","llm_direct","hybrid","ablation"):
        run(method)
    loaded = next((m for m in api("ps")["models"] if m.get("digest")==tag["digest"]),{})
    metadata = dict(purpose="technical fixtures only",model=model,digest=tag["digest"],server=version,
                    loaded_size_bytes=loaded.get("size"),loaded_vram_bytes=loaded.get("size_vram"))
    atomic(out/"ollama.json",encoded(metadata))
    for method in ("llm_direct","hybrid"):
        run(method)  # resume using SQLite
        run(method,out/"offline","offline")
        with (out/"offline"/(method+".csv")).open() as f:
            replay, = csv.DictReader(f)
        with (out/(method+".csv")).open() as f:
            original, = csv.DictReader(f)
        if replay["cache_hit"]!="1" or any(replay[k]!=original[k] for k in (
            "transcript_key","correct","llm_runtime_ms","input_tokens","output_tokens")):
            raise RuntimeError("replay inconsistente")
        print(method,{k:original[k] for k in ("valid_format","correct","error_type","llm_runtime_ms","input_tokens","output_tokens")})
    command("code/analyze.py","--results",out,"--experiment-id","fixture-ollama")
    print(metadata)
    if loaded.get("size_vram")!=0 or not loaded.get("size"):
        raise RuntimeError("Sin confirmación de residencia exclusiva en CPU")
    for path in cache.glob("*.json"):
        attempt = json.loads(path.read_text())["attempts"][-1]
        if attempt.get("error"):
            raise RuntimeError(f"{path}: {attempt['error']}")


if __name__ == "__main__":
    main()
