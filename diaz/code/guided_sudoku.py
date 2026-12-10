"""Derived from Yépez/code/classical_solver.py. Priorities break MRV ties."""
from time import perf_counter

DIGITS = set(range(1, 10))


def standard_regions():
    return [
        [(r // 3) * 3 + c // 3 for c in range(9)]
        for r in range(9)
    ]


def build_peers(regions):
    peers = {}

    for r in range(9):
        for c in range(9):
            peers[(r, c)] = {
                (i, j)
                for i in range(9)
                for j in range(9)
                if (i, j) != (r, c)
                and (
                    i == r
                    or j == c
                    or regions[i][j] == regions[r][c]
                )
            }

    return peers


def solve(grid, regions=None, order=()):
    rank = {cell: i for i, cell in enumerate(order)}
    branch_trace = []
    start = perf_counter()

    if regions is None:
        regions = standard_regions()

    if len(grid) != 9 or any(len(row) != 9 for row in grid):
        raise ValueError("Invalid grid dimensions")

    if len(regions) != 9 or any(len(row) != 9 for row in regions):
        raise ValueError("Invalid region dimensions")

    labels = [x for row in regions for x in row]

    if len(set(labels)) != 9 or any(
        labels.count(x) != 9 for x in set(labels)
    ):
        raise ValueError("Invalid region sizes")

    if any(
        type(x) is not int or not 0 <= x <= 9
        for row in grid for x in row
    ):
        raise ValueError("Invalid cell value")

    peers = build_peers(regions)

    domains = {
        (r, c): set(DIGITS)
        for r in range(9)
        for c in range(9)
    }

    stats = {
        "nodes": 0,
        "backtracks": 0,
        "propagations": 0
    }

    def propagate(dom, cell, value):
        if value not in dom[cell]:
            return False

        dom[cell] = {value}
        pending = [cell]
        processed = set()

        while pending:
            current = pending.pop()

            if current in processed:
                continue

            processed.add(current)
            current_value = next(iter(dom[current]))

            for peer in sorted(peers[current]):
                if current_value in dom[peer]:
                    dom[peer].remove(current_value)
                    stats["propagations"] += 1

                    if not dom[peer]:
                        return False

                    if len(dom[peer]) == 1:
                        pending.append(peer)

        return True

    def search(dom):
        stats["nodes"] += 1

        unassigned = [
            cell for cell in dom
            if len(dom[cell]) > 1
        ]

        if not unassigned:
            return dom

        cell = min(
            unassigned,
            key=lambda x: (len(dom[x]), rank.get(x, len(rank)), x)
        )

        branch_trace.append(cell)
        for value in sorted(dom[cell]):
            copied = {
                k: set(v) for k, v in dom.items()
            }

            if propagate(copied, cell, value):
                result = search(copied)

                if result is not None:
                    return result

            stats["backtracks"] += 1

        return None

    valid = True

    for r in range(9):
        for c in range(9):
            if grid[r][c] != 0:
                if not propagate(
                    domains, (r, c), grid[r][c]
                ):
                    valid = False
                    break

        if not valid:
            break

    result = search(domains) if valid else None

    solution = None

    if result is not None:
        solution = [
            [next(iter(result[(r, c)])) for c in range(9)]
            for r in range(9)
        ]

    return {
        "status": "solved" if solution else "unsatisfiable",
        "solution": solution,
        "runtime_ms": (perf_counter() - start) * 1000,
        "branch_trace": branch_trace,
        **stats
    }
