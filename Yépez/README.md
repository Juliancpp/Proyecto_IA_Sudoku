# Sudoku Variants: Classical AI, LLM and Hybrid Approaches

## CMP-4004 - Artificial Intelligence

### Authors

- Mateo Yepez
- Julian Diaz

## Project Overview

This project evaluates three approaches to solving
Standard and Jigsaw Sudoku puzzles:

1. Classical AI using Constraint Satisfaction Problems.
2. Direct Large Language Model solving.
3. A hybrid approach combining LLMs and classical AI.

All approaches are evaluated using a shared benchmark
and an independent solution validator.

## Dataset

The benchmark contains 100 Sudoku instances:

- 50 Standard Sudoku puzzles.
- 50 Jigsaw Sudoku puzzles.
- Four difficulty levels.
- 25 instances per difficulty level.

Difficulty is controlled through the number of clues:

| Difficulty | Clues |
|---|---:|
| Easy | 45 |
| Medium | 38 |
| Hard | 32 |
| Expert | 28 |

The dataset uses generation seeds 42, 123 and 2026.

Difficulty labels represent clue-based difficulty,
not independently measured human difficulty.

The dataset contains 33 uniquely solvable puzzles and
67 puzzles with multiple valid solutions.

Any valid solution is accepted by the validator.

## Classical Approach

The classical solver implements:

- Constraint Satisfaction Problems (CSP).
- Backtracking search.
- Minimum Remaining Values (MRV).
- Singleton constraint propagation.
- Deterministic variable and value ordering.

The solver supports both Standard and Jigsaw Sudoku
through configurable region constraints.

## Requirements

Tested environment:

- Python 3.13.5
- Matplotlib 3.10.0
- Pandas 2.2.3
- NumPy 2.1.3

Install plotting dependencies:

    python3 -m pip install matplotlib pandas numpy

## Reproducing Classical Experiments

Run the following commands from the repository root.

Generate the dataset:

    python3 code/generate_dataset.py

Validate the dataset:

    python3 code/check_dataset.py

Run the classical benchmark:

    python3 code/benchmark_classical.py

Generate figures:

    python3 code/plot_classical.py

## Classical Results

The initial benchmark obtained:

- Instances evaluated: 100
- Correct solutions: 100
- Accuracy: 100%
- Mean runtime: 0.948 ms
- Total search nodes: 833
- Total backtracks: 833

Runtime measurements may vary depending on hardware
and system conditions.

## Project Structure

    code/       Implementation and experiment scripts
    data/       Shared Sudoku benchmark
    results/    Raw experimental results
    fig/        Experimental figures
    .llm_cache/ Cached LLM responses
    REPORT.md   Final project report
    AI_LOG.md   AI usage documentation
    slides.md   Project presentation
    INTERFACE.md Shared integration specifications

## Evaluation

The independent validator checks:

- Grid dimensions and values.
- Preservation of original clues.
- Row constraints.
- Column constraints.
- Region constraints.

Reference solutions must never be included in LLM
prompts.

Accuracy figures use Wilson 95% confidence intervals.
Runtime and search effort figures use standard
deviation error bars.

## Current Limitations

- Difficulty is approximated using clue counts.
- Multiple valid solutions are accepted.
- Instances share underlying solution structures.
- Only one Jigsaw region layout is currently evaluated.
- LLM, hybrid and ablation results are pending integration.

