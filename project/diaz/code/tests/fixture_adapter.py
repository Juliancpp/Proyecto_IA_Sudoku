"""Test double only. Returns a fixed witness with instrumented variable visits."""
def instances(split):
    a, b = split + "_a", split + "_b"
    witness = {a: 1, b: 2}
    yield {"id": "fixture-" + split, "difficulty": "fixture", "expected": "SAT",
           "native": witness, "public": {"description": "Fixture técnico",
           "domains": {a: [1], b: [2]}, "constraints": [f"{a} < {b}"]}}


def solve(native, order, seed, timeout):
    visited = dict.fromkeys((*order, *native))
    return {"status": "SAT", "assignment": {k: native[k] for k in visited}}, {"branch_trace":list(visited)}


def validate(native, assignment):
    return assignment == native
