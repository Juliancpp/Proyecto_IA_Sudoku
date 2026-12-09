"""One bounded local generation, or a human-entered transcript."""
import json
import os
import select
import sys
import tempfile
import time
from pathlib import Path

from urllib.request import Request, urlopen

from deadline import deadline
from protocol import digest, encoded


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
    os.replace(file.name, path)


def generate(req, timeout):
    if req["backend"] == "manual":
        print(req["prompt"], "\nPegue una línea JSON:", flush=True)
        if not select.select([sys.stdin], [], [], timeout)[0]:
            raise TimeoutError("transcripción")
        line = sys.stdin.readline()
        return {"response": line, "done": bool(line)}
    payload = {"model": req["model"], "prompt": req["prompt"], "stream": False,
               "keep_alive": "10m", "format": "json", "options": {"temperature": req["temperature"],
               "seed": req["seed"], "num_predict": req["max_tokens"], "num_gpu": 0}}
    request = Request(req["endpoint"] + "/api/generate", encoded(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


class CacheError(RuntimeError):
    """Local evidence cannot be replayed reliably."""


def infer(req, cache, mode, transport=generate):
    path = Path(cache) / (digest(req) + ".json")
    start = time.monotonic()
    if mode != "off" and path.exists():
        try:
            record = json.loads(path.read_text())
            if record["request"] != req or not record["attempts"] or record["original_ms"] < 0:
                raise ValueError("metadatos inconsistentes")
            for attempt in record["attempts"]:
                if not attempt.get("error") and not isinstance(attempt["body"]["response"], str):
                    raise ValueError("respuesta ausente")
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            raise CacheError(f"Caché ilegible {path}: {exc}") from exc
        return record, True, (time.monotonic() - start) * 1000
    if mode == "offline":
        raise FileNotFoundError(f"Falta transcripción {path}")
    attempts = []
    for _ in range(req["retries"] + 1):
        left = req["timeout"] - (time.monotonic() - start)
        if left <= 0:
            break
        before = time.monotonic()
        entry = {}
        try:
            with deadline(left):
                body = transport(req, left)
            entry["body"] = body
            if not isinstance(body, dict) or not isinstance(body.get("response"), str):
                entry["error"] = "BACKEND_ERROR"
            elif not body.get("done") or body.get("done_reason") == "length":
                entry["error"] = "INCOMPLETE_RESPONSE"
        except (OSError, ValueError) as exc:
            timed_out = isinstance(getattr(exc, "reason", exc), TimeoutError)
            entry.update(error="TIMEOUT" if timed_out else "BACKEND_ERROR", message=str(exc))
        entry["ms"] = (time.monotonic() - before) * 1000
        attempts.append(entry)
        if entry.get("error") != "BACKEND_ERROR":
            break
    if not attempts:
        attempts.append({"error":"TIMEOUT","message":"plazo agotado antes del envío","ms":0})
    record = {"request": req, "attempts": attempts,
              "original_ms": (time.monotonic() - start) * 1000}
    if mode != "off":
        atomic(path, encoded(record))
    return record, False, None
