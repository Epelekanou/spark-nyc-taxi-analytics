"""
NYC Yellow Taxi — Chart Generator (v2)
Polished, publication-quality charts from Spark CSV results.
Usage: python charts.py --results ./results
"""

import argparse
import glob
import os
import sys

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd

# ── Global style ──────────────────────────────────────────────────────────────
DARK_BG     = "#0f1117"
CARD_BG     = "#1a1d27"
GRID_COLOR  = "#2a2d3a"
TEXT_PRIMARY   = "#f0f2f8"
TEXT_SECONDARY = "#8b90a8"
ACCENT_BLUE  = "#4f9cf9"
ACCENT_TEAL  = "#38d9a9"
ACCENT_AMBER = "#fcc419"
ACCENT_CORAL = "#ff6b6b"
ACCENT_PURPLE= "#9775fa"

OUT_DIR = "charts"
os.makedirs(OUT_DIR, exist_ok=True)

def setup_dark_style():
    plt.rcParams.update({
        "figure.facecolor":  DARK_BG,
        "axes.facecolor":    CARD_BG,
        "axes.edgecolor":    GRID_COLOR,
        "axes.labelcolor":   TEXT_SECONDARY,
        "axes.titlecolor":   TEXT_PRIMARY,
        "axes.titlesize":    15,
        "axes.titleweight":  "bold",
        "axes.titlepad":     18,
        "axes.labelsize":    11,
        "axes.labelpad":     10,
        "axes.grid":         True,
        "grid.color":        GRID_COLOR,
        "grid.linewidth":    0.6,
        "grid.alpha":        1.0,
        "xtick.color":       TEXT_SECONDARY,
        "ytick.color":       TEXT_SECONDARY,
        "xtick.labelsize":   9,
        "ytick.labelsize":   9,
        "text.color":        TEXT_PRIMARY,
        "figure.dpi":        150,
        "savefig.dpi":       150,
        "savefig.facecolor": DARK_BG,
        "savefig.bbox":      "tight",
        "font.family":       "DejaVu Sans",
    })

def load(results_dir, name):
    pattern = os.path.join(results_dir, name, "part-*.csv")
    files = glob.glob(pattern)
    if not files:
        sys.exit(f"ERROR: No CSV found at {pattern}")
    return pd.read_csv(files[0])

def add_subtitle(fig, text):
    fig.text(0.5, 0.96, text, ha="center", va="top",
             fontsize=10, color=TEXT_SECONDARY, style="italic")

def save(name):
    path = f"{OUT_DIR}/{name}"
    plt.savefig(path)
    plt.close()
    print(f"  ✓ {name}")


# ── 1. Busiest hours ──────────────────────────────────────────────────────────
def chart_busiest_hours(df):
    setup_dark_style()
    fig, ax = plt.subplots(figsize=(14, 6))
    fig.suptitle("Busiest Hours of the Day", fontsize=18, fontweight="bold",
                 color=TEXT_PRIMARY, y=1.01)
    add_subtitle(fig, "NYC Yellow Taxi · January 2023 · 3,066,766 trips")

    hours = df["hour"].values
    trips = df["trips"].values / 1000

    # Color bars by time period
    colors = []
    for h in hours:
        if 0 <= h < 6:    colors.append("#4a5568")   # night - dark gray
        elif 6 <= h < 12: colors.append(ACCENT_TEAL)  # morning - teal
        elif 12 <= h < 18:colors.append(ACCENT_BLUE)  # afternoon - blue
        else:             colors.append(ACCENT_CORAL) # evening - coral

    bars = ax.bar(hours, trips, color=colors, width=0.75,
                  edgecolor=DARK_BG, linewidth=0.5, zorder=3)

    # Highlight peak bar with a glow effect
    peak_idx = df["trips"].idxmax()
    peak_h   = df.loc[peak_idx, "hour"]
    peak_t   = df.loc[peak_idx, "trips"] / 1000
    bars[peak_idx].set_edgecolor(ACCENT_AMBER)
    bars[peak_idx].set_linewidth(2)

    # Peak annotation
    ax.annotate(
        f"Peak\n{int(peak_h):02d}:00\n{peak_t:.0f}k trips",
        xy=(peak_h, peak_t),
        xytext=(peak_h - 4, peak_t - 30),
        color=ACCENT_AMBER,
        fontsize=9, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=ACCENT_AMBER, lw=1.5),
        bbox=dict(boxstyle="round,pad=0.4", facecolor=CARD_BG,
                  edgecolor=ACCENT_AMBER, linewidth=1)
    )

    # Period annotations on x-axis
    for label, x, color in [("Night", 3, "#4a5568"), ("Morning", 9, ACCENT_TEAL),
                              ("Afternoon", 15, ACCENT_BLUE), ("Evening", 21, ACCENT_CORAL)]:
        ax.text(x, -18, label, ha="center", fontsize=8,
                color=color, fontweight="bold", transform=ax.transData)

    # Legend
    legend_items = [
        mpatches.Patch(color="#4a5568",   label="Night (00–06)"),
        mpatches.Patch(color=ACCENT_TEAL, label="Morning (06–12)"),
        mpatches.Patch(color=ACCENT_BLUE, label="Afternoon (12–18)"),
        mpatches.Patch(color=ACCENT_CORAL,label="Evening (18–24)"),
    ]
    ax.legend(handles=legend_items, loc="upper left", framealpha=0.2,
              facecolor=CARD_BG, edgecolor=GRID_COLOR, labelcolor=TEXT_PRIMARY,
              fontsize=9)

    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(24)],
                       rotation=45, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k"))
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Trips (thousands)")
    ax.set_xlim(-0.6, 23.6)
    ax.set_ylim(0, trips.max() * 1.2)
    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    save("1_busiest_hours.png")


# ── 2. Trips by day of week ───────────────────────────────────────────────────
def chart_trips_by_day(df):
    setup_dark_style()
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.suptitle("Trips by Day of Week", fontsize=18, fontweight="bold",
                 color=TEXT_PRIMARY, y=1.01)
    add_subtitle(fig, "NYC Yellow Taxi · January 2023")

    order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    df["day_of_week"] = pd.Categorical(df["day_of_week"], categories=order, ordered=True)
    df = df.sort_values("day_of_week")

    trips = df["trips"].values / 1000
    days  = df["day_of_week"].values

    weekend = ["Saturday", "Sunday"]
    colors  = [ACCENT_PURPLE if d in weekend else ACCENT_BLUE for d in days]

    bars = ax.bar(days, trips, color=colors, width=0.6,
                  edgecolor=DARK_BG, linewidth=0.5, zorder=3)

    # Value labels on top of each bar
    for bar, val in zip(bars, trips):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.5,
                f"{val:.0f}k", ha="center", va="bottom",
                fontsize=9, color=TEXT_PRIMARY, fontweight="bold")

    # Zoom y-axis to show differences clearly
    ymin = trips.min() * 0.92
    ymax = trips.max() * 1.1
    ax.set_ylim(ymin, ymax)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k"))

    legend_items = [
        mpatches.Patch(color=ACCENT_BLUE,   label="Weekday"),
        mpatches.Patch(color=ACCENT_PURPLE, label="Weekend"),
    ]
    ax.legend(handles=legend_items, framealpha=0.2,
              facecolor=CARD_BG, edgecolor=GRID_COLOR,
              labelcolor=TEXT_PRIMARY, fontsize=9)

    ax.set_xlabel("Day of week")
    ax.set_ylabel("Trips (thousands)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="x", rotation=0)

    fig.tight_layout()
    save("2_trips_by_day.png")


# ── 3. Fare vs distance scatter ───────────────────────────────────────────────
def chart_fare_vs_distance(df):
    setup_dark_style()
    fig, ax = plt.subplots(figsize=(11, 7))
    fig.suptitle("Fare Amount vs Trip Distance", fontsize=18, fontweight="bold",
                 color=TEXT_PRIMARY, y=1.01)
    add_subtitle(fig, "NYC Yellow Taxi · January 2023 · 5% sample · JFK flat-rate ($70) highlighted")

    # Separate JFK flat-rate trips (~$70 fixed fare)
    jfk  = df[(df["fare_amount"] >= 68) & (df["fare_amount"] <= 72)]
    rest = df[~((df["fare_amount"] >= 68) & (df["fare_amount"] <= 72))]

    ax.scatter(rest["distance_miles"], rest["fare_amount"],
               alpha=0.12, s=6, color=ACCENT_BLUE, rasterized=True, label="Regular trips",
               zorder=2)
    ax.scatter(jfk["distance_miles"], jfk["fare_amount"],
               alpha=0.4, s=8, color=ACCENT_AMBER, rasterized=True, label="JFK flat-rate (~$70)",
               zorder=3)

    # Trend line on regular trips only
    z = np.polyfit(rest["distance_miles"], rest["fare_amount"], 1)
    p = np.poly1d(z)
    x_line = np.linspace(0, rest["distance_miles"].max(), 200)
    ax.plot(x_line, p(x_line), color=ACCENT_CORAL, linewidth=2.5,
            label=f"Trend: ${z[0]:.2f}/mile + ${z[1]:.2f} base", zorder=4)

    # JFK annotation
    ax.annotate("JFK Airport\nflat-rate fare",
                xy=(18, 70), xytext=(25, 55),
                color=ACCENT_AMBER, fontsize=9, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=ACCENT_AMBER, lw=1.5),
                bbox=dict(boxstyle="round,pad=0.4", facecolor=CARD_BG,
                          edgecolor=ACCENT_AMBER, linewidth=1))

    ax.set_xlabel("Trip distance (miles)")
    ax.set_ylabel("Fare amount ($)")
    ax.set_xlim(-0.5, 41)
    ax.set_ylim(-2, 155)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}"))
    ax.legend(framealpha=0.2, facecolor=CARD_BG, edgecolor=GRID_COLOR,
              labelcolor=TEXT_PRIMARY, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    save("3_fare_vs_distance.png")


# ── 4. Avg tip % by hour ──────────────────────────────────────────────────────
def chart_tip_by_hour(df):
    setup_dark_style()
    fig, ax = plt.subplots(figsize=(14, 6))
    fig.suptitle("Average Tip % by Hour  (card payments only)", fontsize=18,
                 fontweight="bold", color=TEXT_PRIMARY, y=1.01)
    add_subtitle(fig, "NYC Yellow Taxi · January 2023 · Cash tips not recorded by TLC")

    hours = df["hour"].values
    tips  = df["avg_tip_pct"].values

    # Remove the 7am outlier spike — cap at 35%
    tips_clean = np.where(tips > 35, np.nan, tips)

    ax.fill_between(hours, tips_clean, alpha=0.15, color=ACCENT_TEAL, zorder=2)
    ax.plot(hours, tips_clean, color=ACCENT_TEAL, linewidth=2.5,
            marker="o", markersize=6, markerfacecolor=CARD_BG,
            markeredgecolor=ACCENT_TEAL, markeredgewidth=2, zorder=3)

    # Mark the outlier separately
    outlier_mask = tips > 35
    if outlier_mask.any():
        ax.scatter(hours[outlier_mask], [33] * outlier_mask.sum(),
                   color=ACCENT_CORAL, s=80, zorder=4, marker="^")
        ax.annotate("Outlier spike\n(few high-tip rides\nat low-volume hour)",
                    xy=(hours[outlier_mask][0], 33),
                    xytext=(hours[outlier_mask][0] + 2, 31),
                    color=ACCENT_CORAL, fontsize=8,
                    arrowprops=dict(arrowstyle="->", color=ACCENT_CORAL, lw=1.5),
                    bbox=dict(boxstyle="round,pad=0.4", facecolor=CARD_BG,
                              edgecolor=ACCENT_CORAL, linewidth=1))

    # Average line
    mean_tip = np.nanmean(tips_clean)
    ax.axhline(mean_tip, color=ACCENT_AMBER, linewidth=1.2,
               linestyle="--", alpha=0.8, zorder=2)
    ax.text(23.5, mean_tip + 0.3, f"Avg {mean_tip:.1f}%",
            color=ACCENT_AMBER, fontsize=8, ha="right", va="bottom")

    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(24)],
                       rotation=45, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Average tip %")
    ax.set_xlim(-0.5, 23.5)
    ax.set_ylim(18, 36)
    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    save("4_tip_by_hour.png")


# ── 5. Payment type donut ─────────────────────────────────────────────────────
def chart_payment_types(df):
    setup_dark_style()
    fig, (ax_pie, ax_bar) = plt.subplots(1, 2, figsize=(13, 6),
                                          gridspec_kw={"width_ratios": [1, 1.2]})
    fig.suptitle("Payment Type Breakdown", fontsize=18, fontweight="bold",
                 color=TEXT_PRIMARY, y=1.01)
    add_subtitle(fig, "NYC Yellow Taxi · January 2023")

    df = df.dropna(subset=["payment_label"])
    df = df[df["payment_label"] != "NULL"].copy()
    df = df.sort_values("trips", ascending=False)

    colors = [ACCENT_BLUE, ACCENT_TEAL, ACCENT_AMBER, ACCENT_CORAL, ACCENT_PURPLE][:len(df)]

    # ── Donut chart ───────────────────────────────────────────────────────────
    wedges, texts, autotexts = ax_pie.pie(
        df["trips"],
        labels=None,
        autopct=lambda p: f"{p:.1f}%" if p > 2 else "",
        colors=colors,
        startangle=90,
        wedgeprops=dict(edgecolor=DARK_BG, linewidth=2, width=0.55),
        pctdistance=0.75,
    )
    for at in autotexts:
        at.set_color(DARK_BG)
        at.set_fontsize(10)
        at.set_fontweight("bold")

    # Centre label
    ax_pie.text(0, 0, f"{df['trips'].sum()/1e6:.2f}M\ntrips",
                ha="center", va="center", fontsize=13,
                fontweight="bold", color=TEXT_PRIMARY)
    ax_pie.set_title("Share of trips", color=TEXT_SECONDARY, fontsize=11, pad=12)

    # ── Horizontal bar chart ──────────────────────────────────────────────────
    df_sorted = df.sort_values("trips")
    bars = ax_bar.barh(df_sorted["payment_label"],
                       df_sorted["trips"] / 1000,
                       color=colors[::-1], edgecolor=DARK_BG,
                       linewidth=0.5, height=0.5)

    for bar, val in zip(bars, df_sorted["trips"] / 1000):
        ax_bar.text(val + 5, bar.get_y() + bar.get_height() / 2,
                    f"{val:,.0f}k", va="center", fontsize=9,
                    color=TEXT_PRIMARY, fontweight="bold")

    ax_bar.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}k"))
    ax_bar.set_xlabel("Number of trips (thousands)")
    ax_bar.set_title("Trip count by payment type", color=TEXT_SECONDARY, fontsize=11, pad=12)
    ax_bar.spines[["top", "right"]].set_visible(False)
    ax_bar.tick_params(axis="y", labelcolor=TEXT_PRIMARY)
    ax_bar.set_xlim(0, df_sorted["trips"].max() / 1000 * 1.2)

    fig.tight_layout()
    save("5_payment_types.png")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="./results")
    args = parser.parse_args()

    print(f"\nReading results from: {args.results}")
    print("Generating charts...\n")

    chart_busiest_hours(load(args.results, "busiest_hours"))
    chart_trips_by_day(load(args.results, "trips_by_day"))
    chart_fare_vs_distance(load(args.results, "fare_vs_distance"))
    chart_tip_by_hour(load(args.results, "tip_by_hour"))
    chart_payment_types(load(args.results, "payment_types"))

    print(f"\nAll 5 charts saved to ./{OUT_DIR}/")
    print("Open with:  explorer charts")

if __name__ == "__main__":
    main()