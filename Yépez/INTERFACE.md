# Shared Sudoku Interface

## Dataset

File: data/instances.json

100 instances:
- 50 standard Sudoku
- 50 Jigsaw Sudoku
- 4 difficulty levels
- 25 instances per difficulty

Fields:
- id
- variant
- difficulty
- clues
- seed
- grid
- regions
- solution

Zero represents an empty cell.

IMPORTANT:
Never include the solution field in LLM prompts.
It is reference data, not model input.

Multiple valid solutions are accepted.

## Classical solver

from classical_solver import solve

result = solve(grid, regions)

Returns:
- status
- solution
- runtime_ms
- nodes
- backtracks
- propagations

## Independent validator

from validator import validate_solution

valid, reason = validate_solution(grid, solution, regions)

## Results CSV

Required shared columns:

instance_id,arm,variant,difficulty,clues,seed,correct,status,runtime_ms,failure_type

The seed column identifies the dataset generation seed.
For stochastic LLM runs add a separate run_seed column.

Additional metrics:
- input_tokens
- output_tokens
- llm_time_ms
- solver_time_ms
- model

Arm names:
- classical
- llm
- hybrid
- hybrid_ablation

Output files:
- results/classical.csv
- results/llm.csv
- results/hybrid.csv
- results/hybrid_ablation.csv

Use at least three run seeds for stochastic methods.
Use the same 100 instances for all main arms.
Measure end-to-end runtime consistently.
Do not discard failed runs.
