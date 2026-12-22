import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "figures.json").read_text(encoding="utf-8"))

# Palette shared by all repos. OURS = our result; STOCK = baseline.
OURS, OURS_LIGHT, OURS_PALE = "#f47230", "#f9a77e", "#fcd3be"
STOCK, STOCK_DARK = "#8c8c8c", "#555555"
BLUE, SKY, GREEN, PURPLE = "#0072b2", "#56b4e9", "#009e73", "#cc79a7"
INK, MUTED = "#222222", "#666666"

plt.rcParams.update({
    "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
    "axes.edgecolor": "#cccccc", "axes.labelcolor": MUTED, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": INK, "figure.dpi": 150, "savefig.dpi": 150,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "font.family": "DejaVu Sans",
})


def clean(ax, grid="x"):
    ax.grid(axis=grid, color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def finish(fig, name, source, y=-0.06):
    fig.text(0.01, y, source, fontsize=8.5, color=MUTED, ha="left", va="top")
    fig.savefig(HERE / name, bbox_inches="tight", pad_inches=0.2, facecolor="white")
    plt.close(fig)


def hourly():
    d = D["hourly"]
    fig, ax = plt.subplots(figsize=(9.0, 3.8))
    x = range(24)
    ax.bar([i - 0.2 for i in x], d["dynamic_p95"], width=0.4, color=OURS, label="dynamic IP")
    ax.bar([i + 0.2 for i in x], d["static_p95"], width=0.4, color=BLUE, label="static IP")
    clean(ax, grid="y")
    ax.set_xticks(list(x), [f"{i:02d}" for i in x])
    ax.set_xlabel("hour of day (UTC+8)")
    ax.set_ylabel("p95 round trip, ms")
    for h in (20, 21, 22, 23):
        ax.text(h - 0.2, d["dynamic_p95"][h] + 3, f"{d['dynamic_p95'][h]:.0f}", ha="center", fontsize=9, color=INK)
    ax.set_ylim(0, 240)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("To Cloudflare, the dynamic IP's slow tail is an evening problem", loc="left")
    finish(fig, "cf-by-hour.png", "Source: data/paired-scrubbed.csv, 106,748 samples, 2026-08-26 to 2026-09-21. Static p95 is 3-4 ms at every hour.", y=-0.04)


hourly()
