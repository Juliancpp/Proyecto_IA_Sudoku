"""Translate partner Sudoku records without exposing the reference solution."""
import json
import sys
from pathlib import Path
import guided_sudoku

PARTNER = Path(__file__).resolve().parents[2] / "Yépez"
sys.path.insert(0, str(PARTNER / "code"))
from validator import validate_solution
from classical_solver import standard_regions


def key(r, c):
    return f"r{r+1}c{c+1}"


def instances(split):
    records = json.loads((PARTNER / "data/instances.json").read_text())
    if split == "dev":
        # Independent empty-board branching control, excluded from all estimates.
        records = [dict(id="dev_empty", grid=[[0]*9 for _ in range(9)],
                        regions=standard_regions(), difficulty="control", variant="standard")]
    for rec in records:
        grid, regions = rec["grid"], rec["regions"]
        blanks = {key(r,c): list(range(1,10)) for r in range(9) for c in range(9) if not grid[r][c]}
        item = dict(id=rec["id"], difficulty=rec["difficulty"], native=(grid, regions),
                    expected="SAT", public=dict(description="Sudoku 9x9 "+rec["variant"],
                    domains=blanks, constraints=[dict(grid=grid,regions=regions)]))
        if "solution" in rec:
            item["witness"] = {k:rec["solution"][int(k[1])-1][int(k[3])-1] for k in blanks}
        yield item


def solve(native, order, seed, timeout):
    grid, regions = native
    result = guided_sudoku.solve(grid, regions, [(int(k[1])-1,int(k[3])-1) for k in order])
    board = result["solution"]
    values = {key(r,c):board[r][c] for r in range(9) for c in range(9)
              if not grid[r][c]} if board else {}
    return dict(status="SAT" if board else "UNSAT", assignment=values), dict(
        nodes_explored=result["nodes"], backtracks=result["backtracks"],
        branch_trace=[key(*cell) for cell in result["branch_trace"]])


def validate(native, assignment):
    grid, regions = native
    board = [[v or assignment.get(key(r,c)) for c,v in enumerate(row)] for r,row in enumerate(grid)]
    return validate_solution(grid,board,regions)[0]
