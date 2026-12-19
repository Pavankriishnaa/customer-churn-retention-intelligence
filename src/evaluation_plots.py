"""Rebuild figures from aggregate Phase 8 outputs without rescoring the holdout."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1] / "reports"
FIG = ROOT / "figures"
NAVY, TEAL, RED = "#183554", "#007973", "#BD502B"


def read(name):
    return pd.read_csv(ROOT / "metrics" / f"{name}.csv")


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=155, bbox_inches="tight")
    plt.close(fig)


def run():
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "text.color": NAVY, "axes.labelcolor": NAVY})
    locked, ref = read("holdout_metrics").to_dict("records")
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))
    for ax, kind, x, y, title in zip(axes, ["roc", "pr", "calibration"],
            ["fpr", "recall", "predicted"], ["tpr", "precision", "observed"],
            ["ROC", "Precision and recall", "Calibration"]):
        if kind == "pr":
            ax.axhline((locked["tp"]+locked["fn"])/1409, ls=":", color="gray")
        else:
            ax.plot([0,1], [0,1], ls=":", color="gray")
        for cohort, color, label in [("validation", NAVY, "Development · out of fold"),
                                      ("holdout", TEAL, "Holdout")]:
            table = read(f"{cohort}_{kind}").query("model == 'XGBoost'")
            ax.plot(table[x], table[y], color=color, label=label, lw=1.6,
                    marker="o" if kind=="calibration" else None,
                    drawstyle="steps-post" if kind=="pr" else "default")
        ax.set(title=title, xlim=(0,1), ylim=(0,1.01))
        ax.grid(alpha=.14)
    for ax, labels in zip(axes, [("False positive rate","True positive rate"),
                                ("Recall","Precision"),("Mean predicted probability","Observed churn share")]):
        ax.set(xlabel=labels[0], ylabel=labels[1])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    fig.suptitle("XGBoost   /   Ranking and probability checks", weight="bold", fontsize=15)
    fig.tight_layout(rect=[0,.10,1,1])
    save(fig, "evaluation_curves")

    fig, axes = plt.subplots(1,2,figsize=(9,4))
    for ax, r in zip(axes,[ref,locked]):
        for i, k in enumerate(["tn","fp","fn","tp"]):
            a,b = divmod(i,2)
            ax.add_patch(plt.Rectangle((b,a),1,1,fc=RED if a!=b else TEAL,ec="white",lw=3))
            ax.text(b+.5,a+.5,f"{k.upper()}  {r[k]}",color="white",ha="center",va="center",weight="bold",fontsize=14)
        ax.set(xlim=(0,2),ylim=(2,0),xticks=[.5,1.5],yticks=[.5,1.5],
               xticklabels=["No contact","Contact"],yticklabels=["Stayed","Churned"],
               title=f"{r['policy'].capitalize()} threshold {r['threshold']:.2f}")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
    fig.suptitle("Holdout decisions   /   1,409 accounts", weight="bold", fontsize=15)
    fig.tight_layout()
    save(fig, "evaluation_confusion")

    grid = read("validation_thresholds")
    fig, axes = plt.subplots(1,2,figsize=(11,4))
    axes[0].plot(grid.threshold, grid.loss, color=NAVY)
    axes[0].set(ylabel="Weighted errors", title="One false alarm vs three units per miss")
    for field, color in [("precision", TEAL), ("recall", NAVY)]:
        values = grid[field].where(grid.contacts > 0) if field == "precision" else grid[field]
        axes[1].plot(grid.threshold, values, label=field.title(), color=color)
    axes[1].legend(frameon=False)
    axes[1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1].set(title="Contact accuracy and coverage", ylim=(0,1.05))
    for ax in axes:
        ax.axvline(locked["threshold"], ls="--", color=RED)
        ax.set(xlabel="Score threshold",xlim=(0,1))
        ax.grid(alpha=.14)
    fig.suptitle(f"Development predictions   /   Locked threshold {locked['threshold']:.2f}",weight="bold",fontsize=15)
    fig.tight_layout()
    save(fig,"evaluation_threshold")


if __name__ == "__main__":
    run()

