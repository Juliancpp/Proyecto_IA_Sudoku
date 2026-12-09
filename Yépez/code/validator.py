DIGITS = set(range(1, 10))


def validate_solution(grid, solution, regions=None):

    if regions is None:
        regions = [
            [(r // 3) * 3 + c // 3 for c in range(9)]
            for r in range(9)
        ]

    if not isinstance(solution, list) or len(solution) != 9:
        return False, "invalid_dimensions"

    if any(
        not isinstance(row, list) or len(row) != 9
        for row in solution
    ):
        return False, "invalid_dimensions"

    if any(
        type(x) is not int or x not in DIGITS
        for row in solution for x in row
    ):
        return False, "invalid_values"

    for r in range(9):
        for c in range(9):
            if grid[r][c] != 0:
                if solution[r][c] != grid[r][c]:
                    return False, "modified_clue"

    for row in solution:
        if set(row) != DIGITS:
            return False, "row_violation"

    for c in range(9):
        column = [solution[r][c] for r in range(9)]
        if set(column) != DIGITS:
            return False, "column_violation"

    groups = {}

    for r in range(9):
        for c in range(9):
            label = regions[r][c]
            groups.setdefault(label, []).append(
                solution[r][c]
            )

    if len(groups) != 9:
        return False, "invalid_regions"

    for values in groups.values():
        if len(values) != 9 or set(values) != DIGITS:
            return False, "region_violation"

    return True, "valid"
