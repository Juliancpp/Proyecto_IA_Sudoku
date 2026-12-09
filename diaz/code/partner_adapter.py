"""Bridge to native partner functions configured as module:function in data/bridge.json."""
import importlib
import json
from functools import lru_cache
from pathlib import Path


@lru_cache
def function(name):
    path = Path("data/bridge.json")
    if not path.is_file():
        raise FileNotFoundError(f"Falta {path}. Configurar las tres funciones según data/bridge.example.json")
    config = json.loads(path.read_text())
    spec = config.get(name)
    if not isinstance(spec, str) or spec.count(":") != 1:
        raise ValueError(f"{path}: falta o es inválida la entrada {name} (módulo:función)")
    module, attribute = spec.split(":")
    fn = getattr(importlib.import_module(module), attribute, None)
    if not callable(fn):
        raise ValueError(f"{path}: {name} apunta a una función ausente: {spec}")
    return fn


def instances(split):
    return function("instances")(split)


def solve(native, order, seed, timeout):
    return function("solve")(native, order, seed, timeout)


def validate(native, assignment):
    return function("validate")(native, assignment)
