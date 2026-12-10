"""Public projection for finite-domain CSPs. Native objects stay in the adapter."""
import hashlib
import json


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


class Fault(ValueError):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


VARIANTS = ("baseline", "structured", "fewshot")
EXAMPLES = [
    ({"domains": {"demo_a": [1, 2]}, "constraints": ["demo_a > 1"]},
     {"status": "SAT", "assignment": {"demo_a": 2}}),
    ({"domains": {"demo_b": [1]}, "constraints": ["demo_b > 1"]},
     {"status": "UNSAT", "assignment": {}}),
]


def prompt(public, variant):
    version = variant + "-v1"
    if variant == "order":
        instruction = ('Devuelve JSON {"order":["variable", ...]}. Prioriza las variables '
                       'que conviene explorar primero según las restricciones. Se admite un prefijo.')
    elif variant in VARIANTS:
        instruction = ('Resuelve el CSP. Devuelve solo JSON con status SAT o UNSAT y assignment '
                       '(objeto con cada variable y su valor para SAT, objeto vacío para UNSAT).')
        if variant != "baseline":
            instruction += (' Examina cada dominio y cada restricción. Comprueba tu asignación '
                            'completa antes de responder. Declara UNSAT solo si es imposible.')
        if variant == "fewshot":
            instruction += '\nEjemplos didácticos (entrada, salida): ' + encoded(EXAMPLES)
    else:
        raise ValueError(variant)
    if public["description"].startswith("Sudoku 9x9"):
        board = public["constraints"][0]
        rows = lambda matrix: "/".join("".join(map(str,row)) for row in matrix)
        task = ("Sudoku 9x9. Zero is blank. Preserve clues. Each row, column and region "
                "must contain digits 1-9 once. Grid: " + rows(board["grid"]) +
                ". Region IDs by cell: " + rows(board["regions"]) + ". ")
        if variant == "order":
            task += 'Return only {"order":["r1c2"]} with up to four distinct blank cells, most constrained first. Coordinates start at 1.'
        else:
            task += 'Return only {"rows":["123456789",...]} with nine solved rows as digit strings, or {"status":"UNSAT","assignment":{}} if impossible.'
            if variant != "baseline":
                task += " Check each clue and region before responding."
            if variant == "fewshot":
                task += ' For example, a completed row with digits one through nine is encoded "123456789".'
        return version + "-sudoku", task
    return version, instruction + '\nInstancia:\n' + encoded(public)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise Fault("INVALID_FORMAT", "clave duplicada")
    return obj


def invalid_constant(token):
    raise Fault("INVALID_FORMAT", f"constante JSON inválida: {token}")


def parse(raw):
    raw = raw.strip()
    if raw.startswith("```json\n") and raw.endswith("\n```"):
        raw = raw[8:-4]
    try:
        obj = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)
        encoded(obj)  # Reject overflowing exponents before using values as assignments.
    except Fault:
        raise
    except (ValueError, RecursionError) as exc:
        raise Fault("PARSING_ERROR", str(exc)) from exc
    if not isinstance(obj, dict):
        raise Fault("INVALID_FORMAT", "se requiere objeto JSON")
    return obj


def answer(obj, domains):
    if set(obj) != {"status", "assignment"} or not isinstance(obj["assignment"], dict):
        raise Fault("INVALID_FORMAT", "esquema de solución")
    status, values = obj["status"], obj["assignment"]
    if status not in ("SAT", "UNSAT") or (status == "UNSAT" and values):
        raise Fault("INVALID_FORMAT", "status o assignment incompatible")
    if status == "SAT":
        if values.keys() - domains.keys():
            raise Fault("HALLUCINATED_VARIABLE", "variable desconocida")
        if domains.keys() - values.keys():
            raise Fault("INCOMPLETE_SOLUTION", "faltan variables")
        for key, value in values.items():
            if encoded(value) not in map(encoded, domains[key]):
                raise Fault("INVALID_ASSIGNMENT", key)
    return status, values


def order(obj, domains):
    if set(obj) != {"order"} or not isinstance(obj["order"], list):
        raise Fault("INVALID_LLM_PROPOSAL", "solo se admite order")
    accepted, rejected = [], []
    for key in obj["order"]:
        if isinstance(key, str) and key in domains and key not in accepted:
            accepted.append(key)
        else:
            rejected.append(key)
    return accepted, rejected
