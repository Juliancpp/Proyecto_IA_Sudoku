"""Cluster bootstrap over instance-level means, paired on common seeds."""
import argparse
import csv
import io
import itertools
import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path
from backend import atomic

METRICS = """accuracy success_rate valid_witness_rate error_rate timeout_rate fallback_used
total_runtime_ms solver_runtime_ms llm_runtime_ms validation_runtime_ms input_tokens output_tokens
total_tokens nodes_explored backtracks""".split()


def quantile(values, q):
    v = sorted(values)
    pos = (len(v)-1)*q
    lo = int(pos)
    return v[lo] + (v[min(lo+1,len(v)-1)]-v[lo])*(pos-lo)


def value(row, metric):
    if metric == "error_rate":
        return 1-int(row["correct"])
    if metric == "success_rate":
        return int(row["status"] == "ok")
    field = {"accuracy":"correct","valid_witness_rate":"valid_solution","timeout_rate":"timed_out"}.get(metric,metric)
    if field == "total_runtime_ms" and row.get("cache_hit") == "1":
        return None
    raw = row.get(field)
    return None if raw in (None,"NA","") else float(raw)


def stats(values):
    return dict(mean=st.fmean(values), median=st.median(values), p90=quantile(values,.90),
                p95=quantile(values,.95), sd=st.stdev(values) if len(values)>1 else None)


def estimates(values, context, draws, rates=False):
    if not values:
        return [dict(context, statistic="mean", estimate="NA",low95="NA",high95="NA", n_instances=0)]
    point = stats(values)
    if rates:
        point = {"mean":point["mean"]}
    samples = defaultdict(list)
    rng = random.Random(2026)
    if len(values)>1:
        for _ in range(draws):
            sample = rng.choices(values,k=len(values))
            measures = {"mean":st.fmean(sample)} if rates else stats(sample)
            for k in point:
                samples[k].append(measures[k])
    return [dict(context,statistic=k,estimate=v if v is not None else "NA",n_instances=len(values),
                 low95=quantile(samples[k],.025) if samples[k] else "NA",
                 high95=quantile(samples[k],.975) if samples[k] else "NA") for k,v in point.items()]


def save(path, rows, fields):
    stream = io.StringIO()
    w = csv.DictWriter(stream,fields)
    w.writeheader()
    w.writerows(rows)
    atomic(path,stream.getvalue())


def read(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def select_prompt(rows):
    groups = defaultdict(dict)
    for r in rows:
        cells = groups[r["prompt_version"]]
        key = r["instance_id"],r["seed"]
        if key in cells:
            raise ValueError("mezcla de configuraciones de desarrollo")
        cells[key] = int(r["correct"])
    names = ["baseline","structured","fewshot"]
    suffix = "-v1-sudoku" if "baseline-v1-sudoku" in groups else "-v1"
    cells = [groups[n+suffix] for n in names]
    if not cells[0] or not all(c.keys()==cells[0].keys() for c in cells):
        raise ValueError("desarrollo incompleto o desemparejado")
    return max(names,key=lambda n:sum(groups[n+suffix].values()))


def summarize(rows, directory, draws):
    groups = defaultdict(dict)
    taxonomy = []
    for r in rows:
        for event, source in ((r["error_type"],"final"),(r.get("source_error"),"proposal"),
                              ("FALLBACK_TRIGGERED" if r.get("fallback_used")=="1" else None,"operation")):
            if event in (None,"","NA"):
                continue
            truth = event in ("INCORRECT_SAT","INCORRECT_UNSAT")
            origin = ("infrastructure" if event in ("BACKEND_ERROR","TIMEOUT","VALIDATOR_ERROR")
                      else "integration" if source=="operation" else "model" if
                      r["method"]=="llm_direct" or source=="proposal" else "solver")
            if event == "TIMEOUT" and source == "final":
                origin = {"SOLVER_ERROR":"solver","VALIDATOR_ERROR":"validator"}.get(r.get("error_stage"),origin)
            if event == "VALIDATOR_ERROR":
                origin = "validator"
            taxonomy.append(dict(run_id=r["run_id"],instance_id=r["instance_id"],method=r["method"],
                event=event,stage=source,origin=origin, detection="ground_truth" if truth else "automatic",
                silent_without_truth=int(truth),recovered=int(r["correct"]),evidence=r.get("source_message","NA") if source=="proposal" else r.get("error_message","NA")))
        for level in (r["difficulty"],"ALL"):
            cells = groups[level,r["method"]]
            key = r["instance_id"],r["seed"]
            if key in cells:
                raise ValueError("filas duplicadas o configuraciones mezcladas")
            cells[key] = r
    summary = []
    for level in sorted({g[0] for g in groups}):
        methods = sorted(m for d,m in groups if d==level)
        comparisons = [(m,None) for m in methods]+list(itertools.combinations(methods,2))
        for left,right in comparisons:
            if left=="ablation" and right=="hybrid":
                left,right = right,left
            if right and all(k[1]=="NA" for k in groups[level,left]):
                left,right = right,left
            a,b = groups[level,left], groups.get((level,right),{})
            for metric in METRICS:
                clusters = defaultdict(list)
                n = 0
                for key,r in a.items():
                    x = value(r,metric)
                    if x is None:
                        continue
                    if right:
                        # A deterministic classic may supply one observation with seed NA.
                        match = b.get(key,b.get((key[0],"NA")))
                        if match is None:
                            continue
                        y = value(match,metric)
                        if y is None:
                            continue
                        x -= y
                    clusters[key[0]].append(x)
                    n += 1
                ctx = dict(difficulty=level,method=left,minus=right or "NA",metric=metric,n_rows=n)
                summary.extend(estimates([st.fmean(v) for v in clusters.values()],ctx,draws,
                                         metric in METRICS[:6]))
    save(directory/"summary.csv",summary,"difficulty method minus metric n_rows statistic estimate n_instances low95 high95".split())
    save(directory/"failure_taxonomy.csv",taxonomy,
         "run_id instance_id method event stage origin detection silent_without_truth recovered evidence".split())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--results",type=Path,default=Path("results"))
    p.add_argument("--select",action="store_true")
    p.add_argument("--draws",type=int,default=1000)
    p.add_argument("--experiment-id",default="final")
    p.add_argument("--classic",type=Path)
    args = p.parse_args()
    if args.select:
        plan = json.loads((args.results/"dev_complete.json").read_text())
        rows = [r for r in read(args.results/"prompt_experiments.csv") if r["experiment_id"]==plan["experiment_id"]]
        expected = {(i,str(s)) for i in plan["ids"] for s in plan["seeds"]}
        if len(rows)!=plan["rows"] or {(r["instance_id"],r["seed"]) for r in rows} != expected:
            p.error("desarrollo incompleto o mezclado")
        print(select_prompt(rows))
    else:
        paths = [args.results/(m+".csv") for m in ("llm_direct","hybrid","ablation")]
        if args.classic:
            paths.append(args.classic)
        rows = [r for path in paths for r in read(path) if r["experiment_id"]==args.experiment_id]
        if not rows or args.draws < 2:
            p.error("sin filas o remuestreos insuficientes")
        summarize(rows,args.results,args.draws)
