"""Static PNGs for LinkedIn, 2160 x 2700 px. Every number comes from results/summary.json.

(a) safe vs contested: share of races and favorite accuracy per group
(b) reliability diagram at T-0: all contracts vs contested-race contracts
(c) convergence from T-30 to T-0: the eventual winner's price, contested vs safe races
(d) post-hoc, descriptive: the favorite's implied win rate (mean T-0 price) against how often it won, by band

Palette (validated with the dataviz validator, light surface): teal #008573 marks
contested races; neutral gray marks everything else. No red, blue or purple.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from mm import fetch  # noqa: E402
from mm.snapshots import DAY, SNAPSHOTS, T0  # noqa: E402

RESULTS = fetch.ROOT / "results"
OUT = RESULTS / "figures"
TEAL = "#008573"
TEAL_LIGHT = "#7fc2b9"
GRAY = "#7a7a7a"
INK = "#1d1d1b"
INK2 = "#5c5c58"
GRID = "#e4e2dc"
PAPER = "#fbfaf7"
W_IN, H_IN, DPI = 7.2, 9.0, 300  # 2160 x 2700 px

plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Helvetica", "DejaVu Sans"],
    "font.size": 11, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": PAPER, "axes.facecolor": PAPER,
    "savefig.facecolor": PAPER,
})


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def frame(fig, title, subtitle, source):
    """Title block at the top, source block at the bottom. Titles are at most two lines."""
    n_title = title.count("\n") + 1
    assert n_title <= 2 and subtitle.count("\n") <= 3
    fig.text(0.07, 0.955, title, fontsize=19, fontweight="bold", color=INK, va="top", linespacing=1.15)
    fig.text(0.07, 0.955 - n_title * 0.037 - 0.018, subtitle, fontsize=11.5, color=INK2, va="top", linespacing=1.4)
    fig.text(0.07, 0.022, source, fontsize=8.2, color=INK2, va="bottom", linespacing=1.5)


def source_line(s, post_hoc=False):
    m = s["meta"]
    status = ("Post-hoc, descriptive, not pre-registered"
              if post_hoc else "Pre-registered (tag prereg-v1)")
    return ("Source: Polymarket public API, international exchange only. Kalshi and Polymarket US not covered.\n"
            f"Data pulled {m['data_pulled_at'][:10]}. Price: last trade at or before T-0 (2026-11-03 18:00 ET).\n"
            "Outcomes: contract settlement; a random 20-race sample matched AP-attributed reports.\n"
            f"{status}, analysis commit {m['analysis_commit'][:7]}. Ilia Duda, iliaduda.com")


def fig_a(s):
    h = s["primary_t0"]["h1"]
    rows = [("All races", h["accuracy_all"], GRAY),
            ("Safe: favorite at 0.90 or higher", h["accuracy_safe"], GRAY),
            ("In between: 0.85 to 0.90", h["accuracy_between"], GRAY),
            ("Contested: favorite below 0.85", h["accuracy_contested"], TEAL)]
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    n_all = h["share_safe"]["n"]
    frame(fig,
          f"Favorites won {pct(h['accuracy_all']['value'], 0)} of races.\nIn contested races, {pct(h['accuracy_contested']['value'], 0)}.",
          f"{h['share_safe']['k']} of {n_all} races ({pct(h['share_safe']['value'], 0)}) were safe at T-0, and their favorites won "
          f"{h['accuracy_safe']['k']}.\n"
          f"In the {h['accuracy_contested']['n']} contested races, the favorite won {h['accuracy_contested']['k']}.\n"
          "Senate, House and governor, 2026 US midterms, Polymarket.",
          source_line(s))
    ax = fig.add_axes([0.07, 0.45, 0.86, 0.32])
    y = np.arange(len(rows))[::-1]
    for yi, (label, a, col) in zip(y, rows):
        ax.barh(yi, a["value"], height=0.42, color=col, zorder=2)
        ax.plot(a["ci"], [yi, yi], color=INK, lw=1.4, zorder=3, solid_capstyle="butt")
        for x in a["ci"]:
            ax.plot([x, x], [yi - 0.08, yi + 0.08], color=INK, lw=1.4, zorder=3)
        ax.text(0, yi + 0.36, label, fontsize=11.5, color=INK, va="bottom")
        ax.text(1.0, yi + 0.36, f"{pct(a['value'])}   {a['k']} of {a['n']}", fontsize=11.5, color=INK, va="bottom",
                ha="right", fontweight="bold" if col == TEAL else "normal")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(-0.5, len(rows) - 0.2)
    ax.set_yticks([])
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Share of races the T-0 favorite won (bars), 95% Wilson interval (whiskers)", fontsize=10, color=INK2)
    # share-of-races strip
    ax2 = fig.add_axes([0.07, 0.235, 0.86, 0.055])
    left = 0
    parts = [("safe", h["accuracy_safe"]["n"], GRAY), ("between", h["accuracy_between"]["n"], "#b8b6b0"),
             ("contested", h["accuracy_contested"]["n"], TEAL)]
    for name, n, col in parts:
        ax2.barh(0, n / n_all, left=left, color=col, height=1, edgecolor=PAPER, lw=2)
        left += n / n_all
    ax2.set_xlim(0, 1)
    ax2.axis("off")
    fig.text(0.07, 0.305, f"What the {n_all} races were made of at T-0", fontsize=11.5, color=INK, fontweight="bold")
    fig.text(0.07, 0.222, f"Safe {h['accuracy_safe']['n']}", fontsize=10.5, color=INK2, va="top")
    fig.text(0.93, 0.222, f"Contested {h['accuracy_contested']['n']}", fontsize=10.5, color=TEAL, va="top", ha="right")
    fig.text(0.93 - 0.86 * h["accuracy_contested"]["n"] / n_all, 0.222, f"Between {h['accuracy_between']['n']}  ",
             fontsize=10.5, color=INK2, va="top", ha="right")
    fig.text(0.07, 0.175, f"Difference, contested minus all: {100 * h['diff_contested_minus_all']['value']:.1f} points "
             f"(95% bootstrap interval {100 * h['diff_contested_minus_all']['ci'][0]:.1f} to "
             f"{100 * h['diff_contested_minus_all']['ci'][1]:.1f}).\nOne race (Iowa Senate) was an exact tie at T-0 "
             f"and is left out, as pre-registered.", fontsize=10, color=INK2, va="top", linespacing=1.45)
    return fig


def fig_b(s):
    p = s["primary_t0"]
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    h2 = p["h2"]
    frame(fig, "No significant miscalibration in\ncontested races, at low power.",
          f"Each point is a price bin at T-0: average price against how often those contracts won.\n"
          f"All {p['contracts_all']['n']} contracts in gray; the {p['contracts_contested']['n']} contracts in contested races in teal.\n"
          f"Spiegelhalter test on contested contracts: p = {h2['p_value']:.2f}. Smallest detectable\n"
          f"overconfidence at 80% power: {h2['mde']:.3f}, above the pre-registered 0.10 bar.",
          source_line(s))
    ax = fig.add_axes([0.13, 0.245, 0.80, 0.49])
    ax.plot([0, 1], [0, 1], color=INK2, lw=1, ls=(0, (4, 3)), zorder=1, label="Perfect calibration")
    for key, col, off, lab in (("contracts_all", GRAY, -0.006, "All contracts"), ("contracts_contested", TEAL, 0.006, "Contested races")):
        bins = [b for b in p[key]["bins"] if b["n"] > 0]
        x = np.array([b["mean_price"] for b in bins]) + off
        yv = np.array([b["hit_rate"] for b in bins])
        lo = np.array([b["ci"][0] for b in bins])
        hi = np.array([b["ci"][1] for b in bins])
        ax.vlines(x, lo, hi, color=col, lw=1.6, zorder=2, alpha=0.9)
        sizes = 18 + 3.2 * np.sqrt([b["n"] for b in bins]) ** 2 / 4
        ax.scatter(x, yv, s=sizes, color=col, zorder=3, edgecolor=PAPER, linewidth=1.5)
        ax.scatter([], [], s=60, color=col, label=lab)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ticks = [0, 0.2, 0.4, 0.6, 0.8, 1.0]
    ax.set_xticks(ticks, [f"{t:.1f}" for t in ticks])
    ax.set_yticks(ticks, [f"{int(t * 100)}%" for t in ticks])
    ax.grid(color=GRID, lw=0.8, zorder=0)
    ax.set_xlabel("Average market price in the bin (T-0)", fontsize=11)
    ax.set_ylabel("Share of those contracts that won", fontsize=11)
    leg = ax.legend(loc="upper left", frameon=False, fontsize=10.5, handletextpad=0.5)
    for t in leg.get_texts():
        t.set_color(INK)
    fig.text(0.13, 0.178, "Ten equal-width bins; whiskers are 95% Wilson intervals; dot area grows with the number of contracts.\n"
             "Bins with no contracts are not drawn.", fontsize=9.2, color=INK2, va="top", linespacing=1.45)
    return fig


def fig_c(s):
    races = {r["race_id"]: r for r in s["races"]}
    con = [rid for rid, r in races.items() if r["contested_t0"] is True]
    safe = [rid for rid, r in races.items() if r["band_t0"] == "safe"]
    grid_t = sorted({t for rid in s["series"] for t, _ in s["series"][rid]["polymarket"]})
    days = (np.array(grid_t) - T0) / DAY

    def matrix(ids):
        m = np.full((len(ids), len(grid_t)), np.nan)
        pos = {t: i for i, t in enumerate(grid_t)}
        for i, rid in enumerate(ids):
            for t, p in s["series"][rid]["polymarket"]:
                m[i, pos[t]] = p
        return m

    mc, ms = matrix(con), matrix(safe)
    med_c, med_s = np.nanmedian(mc, axis=0), np.nanmedian(ms, axis=0)
    snaps = s["by_snapshot"]
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    frame(fig, "Safe seats were settled a month out.\nContested races stayed open.",
          f"The eventual winner's price, every 6 hours, from Polymarket's own 5-minute series.\n"
          f"Thin teal lines: the {len(con)} races contested at T-0, one each. Bold lines: medians.\n"
          f"Favorite accuracy, all races: {pct(snaps['t30']['accuracy_all']['value'])} at T-30, "
          f"{pct(snaps['t0']['accuracy_all']['value'])} at T-0.\n"
          f"Contested races: {pct(snaps['t30']['accuracy_contested']['value'])} at T-30, "
          f"{pct(snaps['t0']['accuracy_contested']['value'])} at T-0 (the set of contested races changes).",
          source_line(s))
    ax = fig.add_axes([0.11, 0.20, 0.70, 0.49])
    for row in mc:
        ax.plot(days, row, color=TEAL_LIGHT, lw=0.6, alpha=0.55, zorder=1)
    ax.plot(days, med_s, color=GRAY, lw=2.4, zorder=3)
    ax.plot(days, med_c, color=TEAL, lw=2.4, zorder=4)
    ax.axhline(0.5, color=INK2, lw=0.9, ls=(0, (4, 3)), zorder=2)
    ax.text(days[-1] + 0.4, med_s[-1], f"Safe races,\nmedian ({len(safe)})", fontsize=10, color=INK, va="center")
    ax.text(days[-1] + 0.4, med_c[-1], f"Contested\nraces,\nmedian ({len(con)})", fontsize=10, color=TEAL, va="center")
    for name, lab, ha in (("t30", "T-30", "center"), ("t7", "T-7", "center"), ("t1", "T-1 ", "right"), ("t0", " T-0", "left")):
        d = (SNAPSHOTS[name] - T0) / DAY
        ax.axvline(d, color=GRID, lw=1, zorder=0)
        ax.text(d, 1.025, lab, fontsize=9.5, color=INK2, ha=ha)
    ax.set_xlim(days[0] - 0.3, days[-1] + 0.3)
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.50", "0.75", "1.00"])
    ax.set_xticks([-30, -21, -14, -7, 0], ["30", "21", "14", "7", "0"])
    ax.set_xlabel("Days before T-0 (2026-11-03, 18:00 ET)", fontsize=11)
    ax.set_ylabel("Price of the contract that went on to win", fontsize=11)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    return fig


def fig_d(s):
    iv = s["post_hoc"]["implied_vs_actual"]
    rows = [("Safe: favorite at 0.90 or higher", iv["safe"], GRAY),
            ("In between: 0.85 to 0.90", iv["between"], GRAY),
            ("Contested: favorite below 0.85", iv["contested"], TEAL)]
    c, sf = iv["contested"], iv["safe"]
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    frame(fig, "In contested races, favorites won\nabout as often as their prices said.",
          f"For each group of races: the favorite's average price at T-0 (the win rate the market\n"
          f"implied) against how often the favorite actually won. Contested: priced at {pct(c['mean_favorite_price'])},\n"
          f"won {pct(c['win_rate'])}. Safe: priced at {pct(sf['mean_favorite_price'])}, won {pct(sf['win_rate'], 2)}.\n"
          "Post-hoc and descriptive: not part of the pre-registered analysis, and not tested.",
          source_line(s, post_hoc=True))
    ax = fig.add_axes([0.07, 0.30, 0.86, 0.42])
    lo_x = 0.5
    y = np.arange(len(rows))[::-1]
    for yi, (label, r, col) in zip(y, rows):
        ax.plot(r["ci"], [yi, yi], color=col, lw=2.2, zorder=2, solid_capstyle="butt")
        for x in r["ci"]:
            ax.plot([x, x], [yi - 0.07, yi + 0.07], color=col, lw=2.2, zorder=2)
        ax.scatter([r["win_rate"]], [yi], s=150, color=col, zorder=4, edgecolor=PAPER, linewidth=2)
        ax.plot([r["mean_favorite_price"]] * 2, [yi - 0.2, yi + 0.2], color=INK, lw=2.4, zorder=3, solid_capstyle="butt")
        ax.text(lo_x, yi + 0.34, f"{label}  ({r['n']} races)", fontsize=11.5, color=INK, va="bottom")
        won = f"{pct(r['win_rate'], 2 if r['win_rate'] > 0.99 else 1)}"
        ax.text(1.012, yi + 0.34, f"implied {pct(r['mean_favorite_price'])}   won {won}", fontsize=11.5, color=INK,
                va="bottom", ha="right", fontweight="bold" if col == TEAL else "normal")
    ax.set_xlim(lo_x, 1.012)
    ax.set_ylim(-0.6, len(rows) - 0.25)
    ax.set_yticks([])
    ticks = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    ax.set_xticks(ticks, [f"{int(round(t * 100))}%" for t in ticks])
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Favorite's win rate", fontsize=11)
    ax.plot([], [], color=INK, lw=2.4, label="Implied: favorite's average T-0 price")
    ax.scatter([], [], s=90, color=GRAY, label="Actual: share of favorites that won, with 95% Wilson interval")
    leg = ax.legend(loc="upper left", bbox_to_anchor=(0, -0.13), frameon=False, fontsize=10, handletextpad=0.6)
    for t in leg.get_texts():
        t.set_color(INK)
    fig.text(0.07, 0.175, f"Races are grouped by their favorite's T-0 price. The axis starts at 50%. Safe favorites won\n"
             f"{sf['wins']} of {sf['n']}; the interval ({pct(sf['ci'][0], 2)} to {pct(sf['ci'][1], 2)}) lies above their "
             f"{pct(sf['mean_favorite_price'])} average price.", fontsize=10, color=INK2, va="top", linespacing=1.45)
    return fig


def main():
    s = json.loads((RESULTS / "summary.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("a-safe-vs-contested", fig_a), ("b-reliability-t0", fig_b), ("c-convergence", fig_c),
                     ("d-implied-vs-actual", fig_d)):
        fig = fn(s)
        path = OUT / f"{name}.png"
        fig.savefig(path, dpi=DPI)
        plt.close(fig)
        print("wrote", path.relative_to(fetch.ROOT))


if __name__ == "__main__":
    main()
