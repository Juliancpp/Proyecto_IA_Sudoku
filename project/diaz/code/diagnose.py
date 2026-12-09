"""Inspect the partner contract and observe actual branching on a development instance."""
import argparse
from collections import Counter
import importlib
import os
from pathlib import Path

from deadline import deadline
from protocol import answer, digest, encoded, EXAMPLES


def dataset(adapter):
    splits, ids, seen = {}, set(), set()
    for split in ("dev", "benchmark"):
        items = []
        for n, item in enumerate(adapter.instances(split)):
            location = f"{split}[{n}]"
            required = {"id", "difficulty", "public", "expected", "native"}
            if not isinstance(item, dict) or required - item.keys():
                raise ValueError(f"{location}: campos requeridos {sorted(required)}")
            for key in ("id", "difficulty"):
                if not isinstance(item[key], str) or not item[key].strip():
                    raise ValueError(f"{location}: {key} debe ser texto no vacío")
            location += "/" + item["id"]
            public = item["public"]
            if not isinstance(public, dict) or set(public) != {"description", "domains", "constraints"}:
                raise ValueError(f"{location}: campos públicos inválidos")
            if not isinstance(public["description"], str) or not public["description"].strip():
                raise ValueError(f"{location}: falta semántica pública")
            domains = public["domains"]
            if not isinstance(domains, dict) or not isinstance(public["constraints"], list):
                raise ValueError(f"{location}: domains debe ser objeto y constraints lista")
            for var, values in domains.items():
                if not isinstance(var, str) or not var or not isinstance(values, list):
                    raise ValueError(f"{location}: dominio inválido {var!r}")
                if len(values) != len(set(map(encoded, values))):
                    raise ValueError(f"{location}: valores duplicados {var}")
            identity = digest([{k:sorted(map(encoded,v)) for k,v in domains.items()},
                               sorted(map(encoded,public["constraints"]))])
            if item["id"] in ids or identity in seen or any(
                domains == e["domains"] and public["constraints"] == e["constraints"] for e,_ in EXAMPLES
            ):
                raise ValueError(f"{location}: instancia repetida o solapada")
            if item["expected"] not in ("SAT","UNSAT"):
                raise ValueError(f"{location}: ground truth debe ser SAT o UNSAT")
            if "witness" in item:
                if item["expected"] != "SAT":
                    raise ValueError(f"{location}: testigo incompatible con etiqueta")
                answer({"status":"SAT","assignment":item["witness"]},domains)
                with deadline(180):
                    if adapter.validate(item["native"],item["witness"]) is not True:
                        raise ValueError(f"{location}: testigo de referencia rechazado")
            ids.add(item["id"])
            seen.add(identity)
            items.append(item)
        if not items:
            raise ValueError(f"partición vacía: {split}")
        splits[split] = sorted(items,key=lambda x:x["id"])
    return splits


def check_priority(adapter, items, timeout):
    for item in items:
        domains = item["public"]["domains"]
        def first(hints):
            with deadline(timeout):
                obj, counts = adapter.solve(item["native"], hints, 42, timeout)
                status, values = answer(obj, domains)
                if status != item["expected"] or (status=="SAT" and adapter.validate(item["native"],values) is not True):
                    raise ValueError(f'{item["id"]}: solución incorrecta con prioridad {hints}')
            if "branch_trace" not in counts:
                raise ValueError("solve debe instrumentar branch_trace en la selección real de variables")
            trace = counts["branch_trace"]
            if not isinstance(trace,list) or any(k not in domains for k in trace):
                raise ValueError("branch_trace inválida")
            return trace[0] if trace else None
        initial = first(())
        if initial is None:
            continue
        for other in domains:
            if other != initial and first((other,)) == other:
                return item["id"], initial, other
    raise ValueError("Prioridad sin evidencia: suministrar caso dev con dos variables elegibles")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--fixture",action="store_true",help="omitir mínimos de tamaño académico")
    p.add_argument("--timeout",type=float,default=180)
    args = p.parse_args()
    try:
        name = os.getenv("CAPSTONE_ADAPTER","partner_adapter")
        adapter = importlib.import_module(name)
        for key in ("instances","solve","validate"):
            fn = adapter.function(key) if name == "partner_adapter" else getattr(adapter,key)
            if not callable(fn):
                raise ValueError(f"{name}.{key} debe ser invocable")
        splits = dataset(adapter)
        for split,items in splits.items():
            print(split,dict(Counter(x["difficulty"] for x in items)))
        bench = splits["benchmark"]
        if not args.fixture and (len(bench)<100 or len({x["difficulty"] for x in bench})<4):
            raise ValueError("benchmark requiere >=100 instancias y >=4 dificultades")
        print("Prioridad observada (instancia, neutral, guiada):",check_priority(adapter,splits["dev"],args.timeout))
    except (OSError, ImportError, AttributeError, KeyError, ValueError, TypeError) as exc:
        p.exit(1,f"Integración pendiente: {exc}\n")
