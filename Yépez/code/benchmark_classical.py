import csv
import json
from pathlib import Path
from collections import defaultdict
from statistics import mean, stdev

from classical_solver import solve
from validator import validate_solution

ROOT = Path(__file__).resolve().parents[1]

dataset = json.loads(
    (ROOT / "data" / "instances.json").read_text()
)

results = []

for item in dataset:

    result = solve(
        item["grid"],
        item["regions"]
    )

    valid, reason = validate_solution(
        item["grid"],
        result["solution"],
        item["regions"]
    )

    row = {
        "instance_id": item["id"],
        "arm": "classical",
        "variant": item["variant"],
        "difficulty": item["difficulty"],
        "clues": item["clues"],
        "seed": item["seed"],
        "correct": int(valid),
        "status": result["status"],
        "runtime_ms": result["runtime_ms"],
        "nodes": result["nodes"],
        "backtracks": result["backtracks"],
        "propagations": result["propagations"],
        "failure_type": "" if valid else reason
    }

    results.append(row)

    print(
        f"{item['id']} | "
        f"{item['variant']} | "
        f"{item['difficulty']} | "
        f"{'PASS' if valid else 'FAIL'} | "
        f"{result['runtime_ms']:.3f} ms"
    )

output = ROOT / "results" / "classical.csv"

with output.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0])
    )
    writer.writeheader()
    writer.writerows(results)

groups = defaultdict(list)

for row in results:
    groups[row["difficulty"]].append(row)

print("\n=== CLASSICAL BENCHMARK ===")
print("Total:", len(results))
print("Correct:", sum(r["correct"] for r in results))
print("Accuracy:", mean(r["correct"] for r in results)*100)
print("Mean runtime (ms):", round(mean(
    r["runtime_ms"] for r in results
), 4))
print("Total nodes:", sum(r["nodes"] for r in results))
print("Total backtracks:", sum(
    r["backtracks"] for r in results
))

print("\n=== BY DIFFICULTY ===")

for level in ["easy", "medium", "hard", "expert"]:
    rows = groups[level]
    times = [r["runtime_ms"] for r in rows]

    print(
        level,
        "| N:", len(rows),
        "| Accuracy:", round(mean(
            r["correct"] for r in rows
        )*100, 2),
        "| Mean ms:", round(mean(times), 4),
        "| SD ms:", round(stdev(times), 4),
        "| Mean nodes:", round(mean(
            r["nodes"] for r in rows
        ), 2),
        "| Backtracks:", sum(
            r["backtracks"] for r in rows
        )
    )

print("\nResults saved:", output)
