"""Static figures for docs/RESULTS.md from the latest harness run of each model (silver labels, test split).
python3 -m eval.charts  ->  docs/figures/field_f1.png, docs/figures/drop_vs_miss.png"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "docs" / "figures"
ORDER = ["regex", "rules_v2", "student", "base_zeroshot"]
NAMES = {"regex": "Regex v1", "rules_v2": "Rules v2", "student": "Student (LoRA)", "base_zeroshot": "Base model, no tuning"}
COLOR = {"regex": "#257de0", "rules_v2": "#f47230", "student": "#00b894", "base_zeroshot": "#9c9c9c"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def latest_runs():
    runs = {}
    for p in sorted((ROOT / "runs").glob("*.json"), key=lambda p: p.stat().st_mtime):
        r = json.loads(p.read_text())
        if r.get("params", {}).get("split") == "test" and r.get("n") == 300:
            runs[r["model"]] = r
    return {m: runs[m] for m in ORDER if m in runs}


def style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def field_f1(runs):
    fields = [f for f, v in next(iter(runs.values()))["fields"].items() if v["benchmarked"]]
    fields.sort(key=lambda f: -next(iter(runs.values()))["fields"][f]["support"])
    n, h = len(runs), 0.8 / len(runs)
    fig, ax = plt.subplots(figsize=(8, 0.55 * len(fields) * max(n, 2) / 2 + 1.4), dpi=160)
    for i, (m, r) in enumerate(runs.items()):
        ys = [k + (i - (n - 1) / 2) * h for k in range(len(fields))]
        f1 = [r["fields"][f]["f1"] for f in fields]
        ci = [r["fields"][f].get("ci95") or [v, v] for f, v in zip(fields, f1)]
        ax.barh(ys, f1, height=h * 0.86, color=COLOR[m], label=NAMES[m], edgecolor="white", linewidth=1)
        ax.errorbar(f1, ys, xerr=[[v - c[0] for v, c in zip(f1, ci)], [c[1] - v for v, c in zip(f1, ci)]],
                    fmt="none", ecolor=TEXT, elinewidth=0.8, capsize=2)
    ax.set_yticks(range(len(fields)))
    ax.set_yticklabels([f"{f.replace('_', ' ')}  (n={next(iter(runs.values()))['fields'][f]['support']})" for f in fields],
                       color=TEXT, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("F1 on the 300-posting test split (bars: 95% bootstrap CI)", color=MUTED, fontsize=9)
    ax.set_title("Per-field extraction F1", loc="left", color=TEXT, fontsize=12)
    style(ax)
    ax.legend(frameon=False, fontsize=9, loc="lower right", labelcolor=TEXT)
    fig.text(0.01, 0.01, "Labels: Claude-written silver labels, not yet checked by a person.", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "field_f1.png")
    plt.close(fig)


def drop_vs_miss(runs):
    fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=160)
    place = {"regex": (60, 30, "left"), "rules_v2": (40, 75, "left"), "student": (12, 0, "left"),
             "base_zeroshot": (-12, 14, "right")}
    for m, r in runs.items():
        x, y = r["miss_rate"], r["false_drop_rate"]
        dx, dy, ha = place.get(m, (12, 0, "left"))
        lo, hi = r.get("false_drop_ci95") or [y, y]
        ax.errorbar([x], [y], yerr=[[y - lo], [hi - y]], fmt="o", color=COLOR[m], markersize=9,
                    markeredgecolor="white", markeredgewidth=2, elinewidth=1.2, capsize=3)
        ax.annotate(f"{NAMES[m]}\n{y:.0%} hidden, {x:.0%} missed", (x, y), xytext=(dx, dy), textcoords="offset points",
                    ha=ha, va="center", color=TEXT, fontsize=8.5,
                    arrowprops=dict(arrowstyle="-", color=MUTED, linewidth=0.8, shrinkA=2, shrinkB=6)
                    if abs(dx) > 20 else None)
    ax.set_xlim(0, max(0.5, max(r["miss_rate"] for r in runs.values()) + 0.15))
    ax.set_ylim(0, max(0.5, max(r["false_drop_rate"] for r in runs.values()) + 0.15))
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.set_xlabel("Ineligible jobs let through (miss rate)", color=MUTED, fontsize=9)
    ax.set_ylabel("Eligible jobs wrongly hidden (false-drop)", color=MUTED, fontsize=9)
    ax.set_title("Both errors, lower-left is better", loc="left", color=TEXT, fontsize=12)
    style(ax)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    fig.text(0.01, 0.01, "42 eligible / 258 ineligible test postings; whiskers: 95% CI on false-drop. Silver labels.",
             color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "drop_vs_miss.png")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = latest_runs()
    field_f1({m: r for m, r in runs.items() if r.get("macro_f1_benchmarked")})
    drop_vs_miss(runs)
    print("wrote", ", ".join(str(p.relative_to(ROOT.parent)) for p in sorted(OUT.glob("*.png"))), "for", ", ".join(runs))


if __name__ == "__main__":
    main()
