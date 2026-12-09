import json
import random
from pathlib import Path

from classical_solver import solve, standard_regions
from validator import validate_solution

ROOT = Path(__file__).resolve().parents[1]

SEEDS = [42, 123, 2026]

LEVELS = [
    ("easy", 45, 13, 12),
    ("medium", 38, 12, 13),
    ("hard", 32, 13, 12),
    ("expert", 28, 12, 13)
]

JIGSAW_REGIONS = [
    [0,0,0,1,1,1,2,2,2],
    [0,0,1,1,1,2,2,2,2],
    [0,0,0,0,1,1,1,2,2],
    [3,3,3,4,4,4,5,5,5],
    [3,3,4,4,4,5,5,5,5],
    [3,3,3,3,4,4,4,5,5],
    [6,6,6,7,7,7,8,8,8],
    [6,6,7,7,7,8,8,8,8],
    [6,6,6,6,7,7,7,8,8]
]


def generate():
    dataset = []
    seen = set()

    for variant in ["standard", "jigsaw"]:

        regions = (
            standard_regions()
            if variant == "standard"
            else JIGSAW_REGIONS
        )

        empty = [[0]*9 for _ in range(9)]
        base = solve(empty, regions)["solution"]

        if not base:
            raise RuntimeError("No valid base grid")

        for level, clues, n_std, n_jig in LEVELS:

            count = n_std if variant == "standard" else n_jig

            for i in range(count):

                seed = SEEDS[len(dataset) % len(SEEDS)]
                rng = random.Random(seed + len(dataset)*1009)

                while True:
                    digits = list(range(1, 10))
                    rng.shuffle(digits)

                    solution = [
                        [digits[x-1] for x in row]
                        for row in base
                    ]

                    positions = rng.sample(range(81), clues)

                    grid = [[0]*9 for _ in range(9)]

                    for pos in positions:
                        r, c = divmod(pos, 9)
                        grid[r][c] = solution[r][c]

                    key = (variant, tuple(map(tuple, grid)))

                    if key not in seen:
                        seen.add(key)
                        break

                valid, reason = validate_solution(
                    grid, solution, regions
                )

                if not valid:
                    raise RuntimeError(reason)

                dataset.append({
                    "id": f"sudoku_{len(dataset)+1:03d}",
                    "variant": variant,
                    "difficulty": level,
                    "clues": clues,
                    "seed": seed,
                    "grid": grid,
                    "regions": regions,
                    "solution": solution
                })

                print(
                    f"{dataset[-1]['id']} | "
                    f"{variant} | {level} | PASS"
                )

    path = ROOT / "data" / "instances.json"

    with path.open("w") as f:
        json.dump(dataset, f, indent=2)

    print(f"\nTotal instancias: {len(dataset)}")
    print(f"Archivo generado: {path}")


if __name__ == "__main__":
    generate()
