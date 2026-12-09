from pathlib import Path
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "fig"
FIG.mkdir(exist_ok=True)

df = pd.read_csv(ROOT / "results" / "classical.csv")

levels = ["easy", "medium", "hard", "expert"]
labels = ["Easy", "Medium", "Hard", "Expert"]

plt.rcParams.update({
    "figure.figsize": (9, 5),
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "figure.facecolor": "white"
})

BLUE = "#2563EB"
GREEN = "#059669"
ORANGE = "#EA580C"
PURPLE = "#7C3AED"

def save(name):
    plt.tight_layout()
    plt.savefig(FIG / name, dpi=300, bbox_inches="tight")
    plt.close()
    print("Generated:", name)

def wilson(successes, n):
    z = 1.96
    p = successes / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    margin = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return max(0, center-margin), min(1, center+margin)

def stats(column):
    grouped = df.groupby("difficulty")[column]
    means = grouped.mean().reindex(levels)
    sd = grouped.std().reindex(levels)
    return means, sd

# Figure 1: Accuracy with Wilson 95% intervals
accuracy = []
lower = []
upper = []

for level in levels:
    subset = df[df["difficulty"] == level]
    n = len(subset)
    successes = subset["correct"].sum()
    p = successes / n
    lo, hi = wilson(successes, n)
    accuracy.append(p*100)
    lower.append(max(0, (p-lo)*100))
    upper.append(max(0, (hi-p)*100))

plt.figure()
plt.bar(labels, accuracy, color=GREEN, width=0.6,
        yerr=[lower, upper], capsize=5)
plt.ylim(0, 110)
plt.ylabel("Accuracy (%)")
plt.title("Classical Solver Accuracy by Difficulty")
plt.grid(axis="y", alpha=0.2)
for i, value in enumerate(accuracy):
    plt.text(i, value+2, f"{value:.0f}%", ha="center")
plt.figtext(0.5, 0.01, "Error bars: 95% Wilson intervals",
            ha="center", fontsize=9)
plt.subplots_adjust(bottom=0.15)
save("01_classical_accuracy.png")

# Figure 2: Runtime
means, sd = stats("runtime_ms")

plt.figure()
plt.bar(labels, means, yerr=sd, capsize=5,
        color=BLUE, width=0.6)
plt.ylabel("Runtime (ms)")
plt.title("Classical Solver Runtime by Difficulty")
plt.grid(axis="y", alpha=0.2)
plt.xlabel("Difficulty | Error bars: +/- 1 SD")
save("02_classical_runtime.png")

# Figure 3: Search nodes
means, sd = stats("nodes")

plt.figure()
plt.errorbar(labels, means, yerr=sd,
             marker="o", linewidth=2.5,
             capsize=5, color=PURPLE)
plt.ylabel("Mean search nodes")
plt.title("Search Complexity by Difficulty")
plt.grid(alpha=0.2)
plt.xlabel("Difficulty | Error bars: +/- 1 SD")
save("03_classical_nodes.png")

# Figure 4: Backtracking
means, sd = stats("backtracks")

plt.figure()
plt.bar(labels, means, yerr=sd, capsize=5,
        color=ORANGE, width=0.6)
plt.ylabel("Mean backtracks per instance")
plt.title("Backtracking Effort by Difficulty")
plt.grid(axis="y", alpha=0.2)
plt.xlabel("Difficulty | Error bars: +/- 1 SD")
save("04_classical_backtracks.png")

# Figure 5: Standard vs Jigsaw runtime
plt.figure()
x = np.arange(len(levels))
width = 0.35

for variant, offset, color, name in [
    ("standard", -width/2, BLUE, "Standard"),
    ("jigsaw", width/2, ORANGE, "Jigsaw")
]:
    subset = df[df["variant"] == variant]
    grouped = subset.groupby("difficulty")["runtime_ms"]
    means = grouped.mean().reindex(levels)
    sd = grouped.std().reindex(levels)

    plt.bar(x+offset, means, width,
            yerr=sd, capsize=4,
            color=color, label=name)

plt.xticks(x, labels)
plt.ylabel("Runtime (ms)")
plt.title("Standard vs Jigsaw Sudoku Performance")
plt.legend()
plt.grid(axis="y", alpha=0.2)
plt.xlabel("Difficulty | Error bars: +/- 1 SD")
save("05_variant_comparison.png")

print("\n=== FIGURES GENERATED ===")
print("Total PNG files:", len(list(FIG.glob("*.png"))))
print("Directory:", FIG)
