import json
from pathlib import Path
from collections import Counter

from validator import validate_solution
from classical_solver import build_peers

ROOT = Path(__file__).resolve().parents[1]
DIGITS = set(range(1, 10))


def count_solutions(grid, regions, limit=2):
    peers = build_peers(regions)
    board = {
        (r, c): grid[r][c]
        for r in range(9)
        for c in range(9)
    }

    for cell, value in board.items():
        if value and any(
            board[p] == value for p in peers[cell]
        ):
            return 0

    def search():
        best = None
        candidates = None

        for cell, value in board.items():
            if value == 0:
                options = DIGITS - {
                    board[p] for p in peers[cell]
                }

                if not options:
                    return 0

                if candidates is None or len(options) < len(candidates):
                    best = cell
                    candidates = options

        if best is None:
            return 1

        total = 0

        for value in sorted(candidates):
            board[best] = value
            total += search()
            board[best] = 0

            if total >= limit:
                return limit

        return total

    return search()


def connected(regions, label):
    cells = {
        (r, c)
        for r in range(9)
        for c in range(9)
        if regions[r][c] == label
    }

    if len(cells) != 9:
        return False

    pending = [next(iter(cells))]
    visited = set()

    while pending:
        r, c = pending.pop()

        if (r, c) in visited:
            continue

        visited.add((r, c))

        for p in [(r-1,c), (r+1,c), (r,c-1), (r,c+1)]:
            if p in cells and p not in visited:
                pending.append(p)

    return visited == cells


def main():
    path = ROOT / "data" / "instances.json"
    dataset = json.loads(path.read_text())

    counts = Counter()
    distribution = Counter()
    uniqueness = Counter()

    ids = set()
    seen = set()

    for item in dataset:
        grid = item["grid"]
        regions = item["regions"]

        valid, reason = validate_solution(
            grid, item["solution"], regions
        )

        assert valid, (item["id"], reason)
        assert item["id"] not in ids

        ids.add(item["id"])

        key = (
            tuple(map(tuple, grid)),
            tuple(map(tuple, regions))
        )

        assert key not in seen
        seen.add(key)

        clues = sum(x != 0 for row in grid for x in row)
        assert clues == item["clues"]

        labels = set(x for row in regions for x in row)
        assert len(labels) == 9
        assert all(connected(regions, x) for x in labels)

        n = count_solutions(grid, regions)

        assert n > 0, item["id"]

        status = "unique" if n == 1 else "multiple"

        counts[status] += 1
        distribution[item["variant"]] += 1
        uniqueness[(item["difficulty"], status)] += 1

        print(f"{item['id']} | {status} | PASS")

    print("\n=== DATASET VALIDATION ===")
    print("Total:", len(dataset))
    print("Valid solutions:", len(dataset))
    print("Duplicate instances:", len(dataset) - len(seen))
    print("Unique solutions:", counts["unique"])
    print("Multiple solutions:", counts["multiple"])
    print("Variants:", dict(distribution))

    print("\n=== BY DIFFICULTY ===")

    for level in ["easy", "medium", "hard", "expert"]:
        print(
            level,
            "| unique:", uniqueness[(level, "unique")],
            "| multiple:", uniqueness[(level, "multiple")]
        )

    print("\nDATASET VALIDATION: PASS")


if __name__ == "__main__":
    main()
