"""Plot daily total-return paths provided in a date,VTI,TQQQ,switch CSV."""
import argparse
import csv
import math
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D

SERIES = {
    "VTI": ("VTI", "#4c6b83"),
    "TQQQ": ("TQQQ", "#b25419"),
    "switch": ("200-day switch", "#007768"),
}


def draw(csv_path, png_path):
    with csv_path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    dates = [date.fromisoformat(row["date"]) for row in rows]
    if len(dates) < 2 or dates != sorted(set(dates)):
        raise ValueError("Expected a unique ascending date series")
    start, end = dates[0], dates[-1]
    paths = {key: [float(row[key]) for row in rows] for key in SERIES}
    if not all(math.isfinite(v) and v > 0 for values in paths.values() for v in values):
        raise ValueError("All daily wealth values must be finite and positive")
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10,
                         "axes.unicode_minus":True, "savefig.facecolor":"#ffffff"})
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(10, 6.3),
                                      gridspec_kw={"height_ratios": [1.6, 1]})
    fig.subplots_adjust(left=.085, right=.82, top=.755, bottom=.135, hspace=.40)
    fig.text(.085, .942, "What $1 earned, and how far it fell", size=19,
             weight="bold", color="#182a35", va="center")
    fig.text(.085, .89, f"{start:%b %d, %Y} – {end:%b %d, %Y}   ·   Dividends reinvested",
             color="#465864", va="center")
    handles = [Line2D([], [], color=c, linewidth=2, label=n) for n, c in SERIES.values()]
    fig.legend(handles=handles, loc="center left", bbox_to_anchor=(.082, .831),
               ncol=3, frameon=False, handlelength=2.4, borderaxespad=0., columnspacing=2.1)
    for ax in (top, bottom):
        ax.tick_params(axis="both", colors="#475965", length=0, labelsize=9, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.grid(axis="y", color="#dce2e5", linewidth=.75)
        ax.set_axisbelow(True)
    top.set_title("Value of $1   ·   logarithmic scale", loc="left", fontsize=10,
                  fontweight="bold", color="#293b46", pad=7)
    bottom.set_title("Drawdown from each strategy’s prior peak", loc="left", fontsize=10,
                     fontweight="bold", color="#293b46", pad=7)
    top.set_yscale("log")
    top.yaxis.set_major_locator(mticker.FixedLocator([1, 3, 10, 30, 100, 300]))
    top.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:g}"))
    top.yaxis.set_minor_locator(mticker.NullLocator())
    bottom.yaxis.set_major_locator(mticker.MultipleLocator(25))
    bottom.yaxis.set_major_formatter(mticker.PercentFormatter(100, decimals=0))
    bottom.xaxis.set_major_locator(mdates.YearLocator(base=2))
    bottom.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    top.set_xlim(start, end)
    top.set_ylim(.65, max(max(v) / v[0] for v in paths.values())*1.35)
    minima = []
    for key, (label, color) in SERIES.items():
        values = [v / paths[key][0] for v in paths[key]]
        peak = values[0]
        underwater = []
        for v in values:
            peak = max(peak, v)
            underwater.append(100 * (v/peak - 1))
        low = min(underwater)
        minima.append(low)
        trough = dates[underwater.index(low)]
        top.plot(dates, values, color=color, linewidth=1.15)
        bottom.plot(dates, underwater, color=color, linewidth=.9, alpha=.92)
        bottom.scatter(trough, low, color=color, edgecolors="white", linewidth=.6, s=22, zorder=5)
        top.text(1.014, values[-1], f"${values[-1]:,.2f}", transform=top.get_yaxis_transform(),
                 va="center", color=color, weight="bold", fontsize=10)
        bottom.text(1.014, low, f"{low:.1f}%", transform=bottom.get_yaxis_transform(),
                    va="center", color=color, weight="bold", fontsize=10)
    bottom.set_ylim(min(minima)-6, 5)
    top.text(1.014, 1.037, "Ending value", transform=top.transAxes, color="#475965", fontsize=8)
    bottom.text(1.014, 1.047, "Max. drawdown", transform=bottom.transAxes, color="#475965", fontsize=8)
    fig.text(.085, .041, "The switch trades at the next open after the Nasdaq-100 crosses its 200-session average. "
             "Before trading costs and taxes.", fontsize=8.1, color="#465864")
    fig.savefig(png_path, dpi=155, metadata={"Software":"matplotlib"})
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("png",type=Path)
    args=parser.parse_args()
    draw(args.csv,args.png)
