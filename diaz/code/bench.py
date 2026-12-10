import argparse
import csv
from contextlib import closing
import fcntl
import importlib
import io
import json
import math
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from backend import CacheError, atomic, infer
from deadline import deadline
from diagnose import dataset
from protocol import VARIANTS, Fault, answer, digest, encoded, order, parse, prompt

FIELDS = """run_id experiment_id instance_id difficulty seed method backend model model_version
prompt_version temperature status correct valid_format valid_solution expected_satisfiability
predicted_satisfiability total_runtime_ms llm_runtime_ms solver_runtime_ms validation_runtime_ms
input_tokens output_tokens total_tokens nodes_explored backtracks retries fallback_used cache_hit
error_type error_message timestamp cache_read_ms source_error source_message proposals_accepted proposals_rejected
error_stage seed_supported timed_out transcript_key assignment_json""".split()


def elapsed(start):
    return (time.monotonic() - start) * 1000


def evaluate(item, method, req, row, adapter, args):
    start = time.monotonic()
    public = item["public"]
    hints = []
    stage = "BACKEND_ERROR"
    row.update(correct=0, timed_out=0, status="failed")
    if method == "ablation":
        row.update(llm_runtime_ms=0, input_tokens=0, output_tokens=0, total_tokens=0)
    if method == "hybrid":
        row["fallback_used"] = 0
    try:
        if method != "ablation":
            record, hit, read = infer(req, args.cache_dir, args.cache)
            attempts = record["attempts"]
            last = attempts[-1]
            row.update(cache_hit=int(hit), cache_read_ms=read, llm_runtime_ms=record["original_ms"],
                       retries=len(attempts)-1, transcript_key=digest(req))
            if args.cache == "off":
                atomic(args.results / "transcripts" / (row["run_id"] + ".json"), encoded(record))
            for field, key in (("input_tokens", "prompt_eval_count"), ("output_tokens", "eval_count")):
                counts = [a.get("body", {}).get(key) if isinstance(a.get("body"), dict)
                          else None for a in attempts]
                if all(isinstance(n, int) for n in counts):
                    row[field] = sum(counts)
            if "input_tokens" in row and "output_tokens" in row:
                row["total_tokens"] = row["input_tokens"] + row["output_tokens"]
            try:
                if last.get("error"):
                    raise Fault(last["error"], last.get("message", "respuesta incompleta o inválida"))
                row["valid_format"] = 0
                obj = parse(last["body"]["response"])
                if method == "hybrid":
                    hints, rejected = order(obj, public["domains"])
                    row.update(proposals_accepted=encoded(hints), proposals_rejected=encoded(rejected))
                    if rejected:
                        row["source_error"] = "INVALID_LLM_PROPOSAL"
                    if not hints:
                        raise Fault("INVALID_LLM_PROPOSAL", "sin sugerencias válidas")
                else:
                    if public["description"].startswith("Sudoku 9x9") and set(obj) == {"rows"}:
                        rows = obj["rows"]
                        if not isinstance(rows,list) or len(rows)!=9 or any(
                            not isinstance(r,str) or len(r)!=9 or any(c not in "123456789" for c in r) for r in rows):
                            raise Fault("INVALID_FORMAT","se requieren nueve filas de nueve dígitos")
                        grid = public["constraints"][0]["grid"]
                        if any(v and v != int(rows[r][c]) for r,line in enumerate(grid) for c,v in enumerate(line)):
                            raise Fault("CONSTRAINT_VIOLATION","pista modificada")
                        obj = dict(status="SAT", assignment={k:int(rows[int(k[1])-1][int(k[3])-1]) for k in public["domains"]})
                    if set(obj) == {"status","assignment"} and isinstance(obj["assignment"], dict):
                        row["valid_format"] = int(obj["status"] == "SAT" or
                                                  (obj["status"] == "UNSAT" and not obj["assignment"]))
                    status, values = answer(obj, public["domains"])
                row["valid_format"] = 1
            except Fault as exc:
                row["timed_out"] = int(exc.kind == "TIMEOUT")
                if method != "hybrid":
                    raise
                row.update(source_error=exc.kind, source_message=str(exc), fallback_used=1)
        if method in ("hybrid", "ablation"):
            stage = "SOLVER_ERROR"
            before = time.monotonic()
            try:
                with deadline(args.timeout):
                    solution, counters = adapter.solve(item["native"], tuple(hints), 42 if row["seed"] is None else row["seed"], args.timeout)
                row.update({k: counters.get(k) for k in ("nodes_explored", "backtracks")})
                status, values = answer(solution, public["domains"])
            finally:
                row["solver_runtime_ms"] = elapsed(before)
        row["predicted_satisfiability"] = status
        row["assignment_json"] = encoded(values)
        if status == "SAT":
            stage = "VALIDATOR_ERROR"
            before = time.monotonic()
            try:
                with deadline(args.timeout):
                    valid = adapter.validate(item["native"], values)
                if type(valid) is not bool:
                    raise TypeError("validate debe devolver bool")
                row["valid_solution"] = int(valid)
            finally:
                row["validation_runtime_ms"] = elapsed(before)
        if status != item["expected"]:
            raise Fault("INCORRECT_" + status, "discrepancia con etiqueta")
        if status == "SAT" and not valid:
            raise Fault("CONSTRAINT_VIOLATION", "el validador rechazó el testigo")
        row.update(correct=1, status="ok")
    except (CacheError, FileNotFoundError):
        raise
    except Exception as exc:
        kind = exc.kind if isinstance(exc, Fault) else stage
        if isinstance(exc, TimeoutError):
            kind = "TIMEOUT"
        row.update(error_stage=stage, error_type=kind, error_message=str(exc), timed_out=int(kind == "TIMEOUT" or row["timed_out"]))
    row["total_runtime_ms"] = elapsed(start)
    return row


def export(db, directory, name):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, FIELDS)
    writer.writeheader()
    for (raw,) in db.execute("select body from runs where file=? order by rowid", (name,)):
        row = json.loads(raw)
        writer.writerow({k: row[k] if row.get(k) is not None else "NA" for k in FIELDS})
    atomic(directory / (name + ".csv"), stream.getvalue())


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--method", choices=["llm_direct","hybrid","ablation","dev"], required=True)
    p.add_argument("--prompt", choices=VARIANTS, default="baseline")
    p.add_argument("--backend", choices=["ollama","manual"], default="ollama")
    p.add_argument("--model", default=os.getenv("MODEL","qwen2.5:3b"))
    p.add_argument("--model-version", default=os.getenv("MODEL_VERSION") or None)
    p.add_argument("--revision", default=os.getenv("STUDY_REVISION","1"))
    p.add_argument("--experiment-id", default="final")
    p.add_argument("--seeds", nargs="+", type=int, default=[42,123,2026])
    p.add_argument("--difficulty", action="append")
    p.add_argument("--instance")
    p.add_argument("--limit", type=int)
    p.add_argument("--timeout", type=float, default=180)
    p.add_argument("--temperature", type=float, default=0.2)
    p.add_argument("--max-tokens", type=int, default=768)
    p.add_argument("--retries", type=int, default=0)
    p.add_argument("--results", type=Path, default=Path("results"))
    p.add_argument("--cache-dir", type=Path, default=Path(".llm_cache"))
    p.add_argument("--cache", choices=["on","off","offline"], default="on")
    p.add_argument("--deterministic-ablation", action="store_true", help="solver neutral determinista confirmado")
    p.add_argument("--resume", action="store_true")
    a = p.parse_args()
    if (not math.isfinite(a.timeout) or a.timeout <= 0 or a.retries < 0 or a.max_tokens < 1
        or not math.isfinite(a.temperature) or a.temperature < 0 or (a.limit is not None and a.limit < 1)):
        p.error("límites inválidos")
    if a.deterministic_ablation and a.method != "ablation":
        p.error("--deterministic-ablation solo aplica a ablation")
    if a.method != "ablation" and not a.model_version:
        p.error("especifique MODEL_VERSION o --model-version")
    return a


def run(args):
    adapter = importlib.import_module(os.getenv("CAPSTONE_ADAPTER","partner_adapter"))
    items = dataset(adapter)["dev" if args.method == "dev" else "benchmark"]
    deterministic = getattr(args,"deterministic_ablation",False)
    seeds = [None] if deterministic else list(dict.fromkeys(args.seeds))
    partial = args.instance or args.limit or args.difficulty
    if args.method != "dev" and not partial:
        if len(items) < 100 or len({i["difficulty"] for i in items}) < 4 or (not deterministic and len(seeds) < 3):
            raise ValueError("benchmark completo requiere 100 instancias, 4 niveles y 3 semillas")
    if args.method != "dev":
        from itertools import zip_longest
        levels = sorted({i["difficulty"] for i in items})
        # Alternate standard and Jigsaw within each difficulty for balanced partial runs.
        def stratum(level):
            group = [i for i in items if i["difficulty"] == level]
            if not all(i["public"]["description"].startswith("Sudoku 9x9 ") for i in group):
                return group
            variants = ("standard", "jigsaw")
            buckets = [[i for i in group if i["public"]["description"].lower().endswith(v)] for v in variants]
            if sum(map(len,buckets)) != len(group):
                return group
            return [i for pair in zip_longest(*buckets) for i in pair if i is not None]
        items = [i for group in zip_longest(*(stratum(level) for level in levels))
                 for i in group if i is not None]
    items = [i for i in items if (not args.instance or i["id"] == args.instance)
             and (not args.difficulty or i["difficulty"] in args.difficulty)][:args.limit]
    if not items:
        raise ValueError("selección vacía")
    method = "llm_direct" if args.method == "dev" else args.method
    name = "prompt_experiments" if args.method == "dev" else method
    variants = VARIANTS if args.method == "dev" else [args.prompt if method == "llm_direct" else "order"]
    with closing(sqlite3.connect(args.results / "runs.sqlite")) as db:
        db.execute("create table if not exists runs(id text primary key,file text,body text)")
        if (args.results / (name+".csv")).exists() and not db.execute(
                "select 1 from runs where file=?", (name,)).fetchone():
            raise ValueError("CSV previo sin diario asociado, elija otro directorio")
        total = len(items) * len(seeds) * len(variants)
        started = time.monotonic()
        done = fresh = 0
        if args.method == "dev":
            (args.results/"dev_complete.json").unlink(missing_ok=True)
        for item in items:
            for seed in seeds:
                for variant in variants:
                    version, content = prompt(item["public"], variant)
                    req = dict(prompt=content, prompt_version=version, instance_id=item["id"],
                               backend=args.backend, model=args.model, model_version=args.model_version,
                               temperature=args.temperature, seed=seed, max_tokens=args.max_tokens,
                               retries=args.retries, timeout=args.timeout, experiment_id=args.experiment_id,
                               endpoint=os.getenv("OLLAMA_URL","http://127.0.0.1:11434").rstrip("/"))
                    key = digest([method, req, args.revision, item["expected"], item["difficulty"]])
                    if db.execute("select 1 from runs where id=?", (key,)).fetchone():
                        if args.resume:
                            done += 1
                            continue
                        raise ValueError("ejecución existente, use --resume")
                    row = dict(run_id=key, experiment_id=args.experiment_id, instance_id=item["id"],
                               difficulty=item["difficulty"], seed=seed, method=method,
                               expected_satisfiability=item["expected"], timestamp=datetime.now(timezone.utc).isoformat())
                    if method != "ablation":
                        row.update({k:req[k] for k in ("backend","model","model_version","prompt_version","temperature")})
                        row["seed_supported"] = int(args.backend == "ollama")
                    evaluate(item, method, req, row, adapter, args)
                    with db:
                        db.execute("insert into runs values(?,?,?)", (key,name,encoded(row)))
                    done += 1
                    fresh += 1
                    seconds = time.monotonic()-started
                    print(f"{name} {done}/{total} {seconds:.1f}s ETA {seconds/fresh*(total-done):.1f}s",file=sys.stderr,flush=True)
                    if method != "ablation" or fresh == 1 or fresh % 10 == 0:
                        export(db,args.results,name)
        export(db,args.results,name)
    if args.method == "dev":
        atomic(args.results/"dev_complete.json", encoded({"ids":[i["id"] for i in items], "seeds":seeds,
               "experiment_id":args.experiment_id,"rows":total}))


if __name__ == "__main__":
    args = arguments()
    args.results.mkdir(parents=True, exist_ok=True)
    with (args.results / ".runner.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            run(args)
        except KeyboardInterrupt:
            sys.exit("Interrumpido. SQLite conserva los intentos terminados. Repetir con --resume.")
