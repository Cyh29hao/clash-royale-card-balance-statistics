"""Reproduce the card-balance statistics used in the report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = PROJECT_ROOT / "data" / "card_balance_summary.csv"
DEFAULT_FIGURE = PROJECT_ROOT / "paper" / "figures" / "cr_analysis_plot.png"
SUMMARY_JSON = PROJECT_ROOT / "data" / "analysis_summary.json"
CATEGORIES_CSV = PROJECT_ROOT / "data" / "card_balance_categories.csv"

REQUIRED_COLUMNS = ["Card", "Xi_AvgWinRate", "Yi_Variance", "Total_Battles"]


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    return float(np.sum(weights * values) / np.sum(weights))


def weighted_pearson(x: np.ndarray, y: np.ndarray, weights: np.ndarray) -> float:
    mean_x = weighted_mean(x, weights)
    mean_y = weighted_mean(y, weights)
    numerator = np.sum(weights * (x - mean_x) * (y - mean_y))
    denominator = np.sqrt(
        np.sum(weights * (x - mean_x) ** 2) * np.sum(weights * (y - mean_y) ** 2)
    )
    return float(numerator / denominator)


def one_sided_permutation_p_value(
    x: np.ndarray,
    y: np.ndarray,
    weights: np.ndarray,
    observed: float,
    permutations: int,
    seed: int,
) -> float:
    rng = np.random.default_rng(seed)
    exceedances = 0
    for _ in range(permutations):
        shuffled_y = rng.permutation(y)
        if weighted_pearson(x, shuffled_y, weights) >= observed:
            exceedances += 1
    return float((exceedances + 1) / (permutations + 1))


def load_summary(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    df = pd.read_csv(path, encoding="utf-8-sig")
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df[REQUIRED_COLUMNS].dropna().copy()


def classify_cards(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    weights = df["Total_Battles"].to_numpy(float)
    variance = df["Yi_Variance"].to_numpy(float)
    mean_variance = weighted_mean(variance, weights)

    def category(row: pd.Series) -> str:
        high_strength = row["Xi_AvgWinRate"] >= 0.5
        high_variance = row["Yi_Variance"] >= mean_variance
        if high_strength and high_variance:
            return "High Risk Power"
        if high_strength and not high_variance:
            return "Stable Performer"
        if not high_strength and high_variance:
            return "Volatile Underdog"
        return "Stable Underperformer"

    categorized = df.copy()
    categorized["Category"] = categorized.apply(category, axis=1)
    return categorized, mean_variance


def plot_strength_vs_volatility(df: pd.DataFrame, mean_variance: float, output: Path) -> None:
    colors = {
        "High Risk Power": "#FF8C00",
        "Stable Performer": "#4CAF50",
        "Volatile Underdog": "#1E90FF",
        "Stable Underperformer": "#9E9EFF",
    }
    weights = df["Total_Battles"].to_numpy(float)
    sizes = weights / weights.max() * 300

    output.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(10, 6))
    plt.scatter(
        df["Xi_AvgWinRate"],
        df["Yi_Variance"],
        s=sizes,
        c=[colors[item] for item in df["Category"]],
        alpha=0.72,
        edgecolors="black",
        linewidth=0.5,
    )
    plt.axvline(0.5, color="gray", linestyle="--", alpha=0.65, label="X = 0.5")
    plt.axhline(
        mean_variance,
        color="gray",
        linestyle=":",
        alpha=0.65,
        label=f"weighted mean Y = {mean_variance:.6f}",
    )
    plt.xlabel("Average win rate $X_i$")
    plt.ylabel("Variance of win rate $Y_i$")
    plt.title("Clash Royale: Card Strength vs. Performance Volatility")
    plt.grid(True, alpha=0.28)

    legend_handles = [
        plt.Line2D(
            [0],
            [0],
            marker="o",
            color="white",
            label=label,
            markerfacecolor=color,
            markeredgecolor="black",
            markersize=8,
        )
        for label, color in colors.items()
    ]
    plt.legend(handles=legend_handles, loc="upper left", frameon=True)
    plt.tight_layout()
    plt.savefig(output, dpi=200, bbox_inches="tight")
    plt.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--figure", type=Path, default=DEFAULT_FIGURE)
    parser.add_argument(
        "--permutations",
        type=int,
        default=0,
        help="Optional one-sided permutation test count. Defaults to 0 for fast reproduction.",
    )
    parser.add_argument("--seed", type=int, default=20251225)
    args = parser.parse_args()

    df = load_summary(args.data)
    categorized, mean_variance = classify_cards(df)

    x = categorized["Xi_AvgWinRate"].to_numpy(float)
    y = categorized["Yi_Variance"].to_numpy(float)
    weights = categorized["Total_Battles"].to_numpy(float)
    rho = weighted_pearson(x, y, weights)
    p_value = None
    if args.permutations > 0:
        p_value = one_sided_permutation_p_value(
            x,
            y,
            weights,
            observed=rho,
            permutations=args.permutations,
            seed=args.seed,
        )

    plot_strength_vs_volatility(categorized, mean_variance, args.figure)
    categorized.sort_values("Total_Battles", ascending=False).to_csv(
        CATEGORIES_CSV, index=False, encoding="utf-8-sig"
    )

    summary = {
        "cards": int(len(categorized)),
        "total_battles_weight": int(weights.sum()),
        "weighted_mean_win_rate": weighted_mean(x, weights),
        "weighted_mean_variance": mean_variance,
        "weighted_pearson_r": rho,
    }
    if p_value is not None:
        summary["permutation_test"] = {
            "alternative": "positive correlation",
            "permutations": args.permutations,
            "seed": args.seed,
            "p_value": p_value,
        }
    SUMMARY_JSON.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Cards analyzed: {summary['cards']}")
    print(f"Total battle weight: {summary['total_battles_weight']:,}")
    print(f"Weighted Pearson r: {rho:.6f}")
    if p_value is not None:
        print(f"One-sided permutation p-value: {p_value:.6f}")
    print(f"Figure saved to: {args.figure}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
