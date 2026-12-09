# Sudoku Variants: Classical AI, LLM and Hybrid Approaches

**Course:** CMP-4004 - Artificial Intelligence

**Authors:** Mateo Yepez and Julian Diaz

## 1. Problem and Motivation

Sudoku is a constraint satisfaction problem in which
the objective is to complete a partially filled grid
while satisfying a set of mathematical constraints.

This project compares classical artificial intelligence,
large language models and hybrid approaches using
Standard and Jigsaw Sudoku.

Both variants require each row, column and region to
contain the digits from 1 to 9 without repetition.
The main difference is that Jigsaw Sudoku uses
irregular regions instead of conventional 3x3 boxes.

Sudoku provides an appropriate benchmark because
solutions can be independently verified without
requiring human judgment or another language model.

Our objective is to evaluate correctness, computational
performance, scalability and failure patterns.

## 2. Classical Approach

The classical implementation represents Sudoku as
a Constraint Satisfaction Problem (CSP).

Each of the 81 cells is a variable with a domain
containing the integers from 1 to 9.

The constraints require that cells sharing a row,
column or region have different values.

The implementation combines three techniques:

- Backtracking search.
- Minimum Remaining Values (MRV).
- Singleton constraint propagation.

MRV selects the unassigned variable with the smallest
remaining domain, prioritizing the most constrained
variables.

Constraint propagation removes assigned values from
neighboring domains. When a domain becomes a singleton,
its remaining value is propagated recursively.

If a domain becomes empty, the current assignment
cannot produce a valid solution and the algorithm
backtracks.

Variable ties are resolved deterministically using
row and column order. Candidate values are explored
in ascending order.

### 2.1 Correctness Guarantees

The algorithm is sound because every returned solution
satisfies the encoded Sudoku constraints.

It is complete for well-formed finite instances because
backtracking explores the remaining candidate assignments
without eliminating any feasible solution through
constraint propagation.

These guarantees assume correctly encoded constraints
and sufficient computational resources.

The solver can return a valid completion even when
multiple solutions exist.

## 3. Direct LLM Approach

Pending contribution from Julian.

Document model, backend, prompts, model size,
configuration and alternatives considered.

## 4. Hybrid Approach

Pending contribution from Julian.

Document the division of responsibilities between
the language model and the classical solver.

Include the hybrid architecture diagram and explain
the independent verification mechanism.

## 5. Experimental Design

### 5.1 Dataset

The benchmark contains 100 Sudoku instances,
distributed equally between Standard and Jigsaw Sudoku.

Four difficulty levels were defined using clue counts.

| Difficulty | Clues | Standard | Jigsaw | Total |
|---|---:|---:|---:|---:|
| Easy | 45 | 13 | 12 | 25 |
| Medium | 38 | 12 | 13 | 25 |
| Hard | 32 | 13 | 12 | 25 |
| Expert | 28 | 12 | 13 | 25 |

Dataset generation uses seeds 42, 123 and 2026.

All instances were independently validated before
the experiments. No duplicate puzzles were detected.

The benchmark contains 33 uniquely solvable puzzles
and 67 puzzles with multiple valid solutions.

Any valid completion is accepted. The stored reference
solution is not used as the sole correctness criterion
and must not be exposed to the language model.

### 5.2 Evaluation Metrics

The main evaluation metrics are:

- Accuracy: proportion of valid solutions.
- Runtime: execution time in milliseconds.
- Search nodes: recursive search states explored.
- Backtracks: unsuccessful candidate assignments.
- Propagations: domain value eliminations.
- Failure type: reason for an invalid solution.

Search-specific metrics apply to solver-based methods.

The independent validator verifies grid dimensions,
values, original clues, rows, columns and regions.

### 5.3 Reproducibility

The classical solver is deterministic and was executed
once per benchmark instance.

Stochastic approaches require at least three run seeds.
These seeds are recorded separately from dataset seeds.

All main approaches must use the same benchmark.

Raw classical results are stored in results/classical.csv.

Accuracy plots use 95% Wilson intervals. Runtime and
search effort plots use standard deviation error bars.

Because the dataset contains related puzzle structures,
the Wilson intervals should be interpreted descriptively,
rather than as guarantees of population-level accuracy.

## 6. Results

### 6.1 Classical Results

The classical solver successfully completed all
100 benchmark instances.

| Difficulty | Instances | Accuracy | Mean runtime (ms) | Runtime SD (ms) | Mean nodes | Total backtracks |
|---|---:|---:|---:|---:|---:|---:|
| Easy | 25 | 100% | 0.9338 | 0.3177 | 1.40 | 0 |
| Medium | 25 | 100% | 0.7678 | 0.1225 | 2.32 | 5 |
| Hard | 25 | 100% | 0.8310 | 0.1843 | 5.28 | 39 |
| Expert | 25 | 100% | 1.2592 | 0.9798 | 24.32 | 789 |

The overall observed mean runtime was 0.948 ms.
The solver explored 833 search nodes and performed
833 backtracks across the benchmark.

Although accuracy remained constant, search effort
increased substantially as the number of clues decreased.

Expert instances required approximately 17.4 times
more search nodes on average than Easy instances.

The Expert category accounted for approximately
94.7% of all backtracks.

Runtime did not increase monotonically with difficulty.
This indicates that clue count alone does not fully
describe computational difficulty. Timing variability
and puzzle structure also affect the measurements.

### 6.2 Classical Figures

![Accuracy](fig/01_classical_accuracy.png)

![Runtime](fig/02_classical_runtime.png)

![Search nodes](fig/03_classical_nodes.png)

![Backtracks](fig/04_classical_backtracks.png)

![Variant comparison](fig/05_variant_comparison.png)

### 6.3 Duel Scorecard

Pending comparative results from all three approaches.

### 6.4 Hybrid Ablation

Pending hybrid ablation experiments.

## 7. Failure Taxonomy

### 7.1 Classical Approach

No invalid classical solutions were observed in
the 100 benchmark instances.

Potential failure categories include:

- Contradictory input clues.
- Incorrectly encoded region constraints.
- Malformed puzzle inputs.
- Excessive search effort.
- Implementation errors.

These are potential failure modes, not observed
benchmark failures.

The independent validator can detect invalid completions,
modified clues and violations of Sudoku constraints.

However, a solution could satisfy incorrectly supplied
region constraints while failing to represent the
original intended puzzle. Verification against the
original region specification is therefore necessary.

### 7.2 LLM and Hybrid Failures

Pending experimental results from Julian.

## 8. Experimental Fairness and Limitations

The benchmark controls difficulty using the number
of clues rather than independently measured puzzle
complexity.

Multiple valid solutions may make some instances
easier to complete than uniquely solvable puzzles.

Instances within each variant share an underlying
solution structure, and only one irregular region
layout is evaluated.

These characteristics limit the generalization
of the experimental results.

The comparison must also consider that classical
methods receive formal constraints, while language
models may need to interpret natural-language rules.

Runtime comparisons should include model inference,
parsing and solver execution when applicable.

Cached LLM responses must be distinguished from
live inference measurements.

## 9. Deployment Recommendation

Based on the classical results alone, a deterministic
constraint solver is a strong candidate for Sudoku
instances with known formal constraints.

It provides independently verifiable solutions and
achieved high performance on the evaluated benchmark.

A final deployment recommendation requires comparison
with the direct LLM and hybrid approaches.

Monitoring should include invalid outputs, constraint
interpretation errors, runtime and search effort.

## 10. Future Work

With three additional months, we would:

- Generate more diverse Sudoku solution structures.
- Introduce additional Jigsaw region layouts.
- Evaluate uniquely solvable puzzles separately.
- Introduce more Sudoku variants.
- Develop difficulty metrics based on search complexity.
- Expand the benchmark to larger instance collections.
- Evaluate robustness to ambiguous natural-language rules.
- Compare additional classical and hybrid techniques.

