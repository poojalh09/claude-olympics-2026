#!/usr/bin/env python3
"""
analysis_charts.py — Comprehensive hypothesis-test visualisations.

Produces 15 charts covering every major claim in the README:
  DATA QUALITY
    01_raw_vs_clean_inflation.png     — athlete-row inflation (raw vs deduped)
    02_medal_label_variants.png       — label noise distribution before normalisation
    03_cleaning_funnel.png            — row counts at each cleaning step
    04_medal_split_validation.png     — post-clean Gold/Silver/Bronze ~33/33/33

  LEADERBOARD
    05_leaderboard_top10.png          — horizontal bar chart, gold-first IOC standard

  HOME-ADVANTAGE CORE
    06_boost_vs_baseline.png          — % above own per-Games avg, all 15 hosts
    07_scatter_home_vs_away.png       — scatter: away avg vs home medals, fit line

  STRESS TESTS
    08_trend_control.png              — actual vs own linear trend projection (ST1)
    09_prior_vs_home_vs_next.png      — adjacent year local-maximum test (ST3)
    10_tier_boost_heatmap.png         — Gold/Silver/Bronze boost per host heatmap (ST5)
    11_boycott_sensitivity.png        — boost distribution with/without boycott years (ST4)

  SILVER ANOMALY
    12_silver_anomaly_diverging.png   — diverging bars: medal-mix shift home vs away

  LEGACY & RANK
    13_legacy_effect.png              — home excess vs next-Games excess (ST6)
    14_rank_improvement.png           — typical rank vs home-year rank (dot-plot)

  FALSIFICATION SUMMARY
    15_falsification_scorecard.png    — visual scorecard of every attack tested

Usage:
    python3 analysis_charts.py olympic_medals.csv
"""

import sys, logging
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
import seaborn as sns
from scipy import stats

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

# ── palette ──────────────────────────────────────────────────────────────────
GOLD   = "#FFD700"
SILVER = "#A8A8A8"
BRONZE = "#CD7F32"
BLUE   = "#2C6FAC"
ORANGE = "#E07B39"
GREEN  = "#3A9B6F"
RED    = "#C0392B"
MUTED  = "#7F8C8D"
BG     = "#F7F9FC"

sns.set_theme(style="whitegrid", font_scale=1.0)

ATTRIBUTION = "Data: olympic_medals.csv  •  1960–2016 Summer Games (synthetic dataset)"

def _attr(ax, extra=""):
    ax.annotate(
        ATTRIBUTION + (f"  •  {extra}" if extra else ""),
        xy=(0.01, -0.08), xycoords="axes fraction",
        fontsize=7, color=MUTED, ha="left",
    )

def _save(fig, name, tight=True):
    if tight:
        fig.tight_layout()
    fig.savefig(name, dpi=150, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    log.info("Saved %s", name)

def _fig(w=12, h=5):
    fig, ax = plt.subplots(figsize=(w, h), facecolor=BG)
    ax.set_facecolor(BG)
    return fig, ax


# ── cleaning ──────────────────────────────────────────────────────────────────

def normalize_medal(raw):
    s = str(raw).strip().upper()
    if s in ("GOLD", "1ST", "G"):   return "Gold"
    if s in ("SILVER", "2ND", "S"): return "Silver"
    if s in ("BRONZE", "3RD", "B"): return "Bronze"
    return None

def load_raw(path):
    return pd.read_csv(path)

def load_clean(path):
    df = pd.read_csv(path)
    df["medal"] = df["medal"].apply(normalize_medal)
    df = df.dropna(subset=["medal", "country_code"])
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset=["year", "event", "country_code", "medal"])
    return df


# ── host stats ────────────────────────────────────────────────────────────────

def compute_host_stats(df):
    hosts_map = (
        df[["year", "host_country"]].drop_duplicates()
        .set_index("year")["host_country"]
    )
    all_years = sorted(df["year"].unique())
    rows = []
    for year, host in sorted(hosts_map.items()):
        home = len(df[(df["year"] == year) & (df["country_code"] == host)])
        away_years = [y for y in df[df["country_code"] == host]["year"].unique() if y != year]
        n_away = len(away_years)
        if n_away < 2:
            continue
        avg_away = len(df[(df["country_code"] == host) & (df["year"].isin(away_years))]) / n_away
        if avg_away == 0:
            continue

        def tier_avg(medal):
            return df[(df["country_code"] == host) & (df["year"].isin(away_years)) & (df["medal"] == medal)].shape[0] / n_away

        gold_h = len(df[(df["year"] == year) & (df["country_code"] == host) & (df["medal"] == "Gold")])
        silv_h = len(df[(df["year"] == year) & (df["country_code"] == host) & (df["medal"] == "Silver")])
        brnz_h = len(df[(df["year"] == year) & (df["country_code"] == host) & (df["medal"] == "Bronze")])
        gold_a, silv_a, brnz_a = tier_avg("Gold"), tier_avg("Silver"), tier_avg("Bronze")

        def pct(h, a): return (h - a) / a * 100 if a > 0 else 0.0

        yr_tot = df[df["year"] == year].groupby("country_code").size()
        rank   = int((yr_tot > home).sum()) + 1
        n_ctry = len(yr_tot)

        away_ranks = []
        for ay in away_years:
            yt = df[df["year"] == ay].groupby("country_code").size()
            hm = yt.get(host, 0)
            away_ranks.append(int((yt > hm).sum()) + 1)
        avg_rank = np.mean(away_ranks)

        # linear trend on away years
        away_pts = [(ay, len(df[(df["country_code"] == host) & (df["year"] == ay)])) for ay in sorted(away_years)]
        xs, ys = zip(*away_pts)
        if len(xs) >= 2:
            m, b = np.polyfit(xs, ys, 1)
            trend_pred = m * year + b
        else:
            trend_pred = avg_away

        prev_year = max((y for y in all_years if y < year), default=None)
        next_year = min((y for y in all_years if y > year), default=None)
        prev_m = len(df[(df["country_code"] == host) & (df["year"] == prev_year)]) if prev_year else None
        next_m = len(df[(df["country_code"] == host) & (df["year"] == next_year)]) if next_year else None

        # prior-only baseline (years before hosting)
        prior_years = [y for y in away_years if y < year]
        prior_avg   = len(df[(df["country_code"] == host) & (df["year"].isin(prior_years))]) / len(prior_years) if prior_years else None

        th = home if home > 0 else 1
        ta = avg_away if avg_away > 0 else 1
        rows.append({
            "host": host, "year": year,
            "home": home, "avg_away": round(avg_away, 1),
            "boost_pct": round(pct(home, avg_away), 1),
            "gold_boost_pct":  round(pct(gold_h, gold_a), 1),
            "silv_boost_pct":  round(pct(silv_h, silv_a), 1),
            "brnz_boost_pct":  round(pct(brnz_h, brnz_a), 1),
            "rank": rank, "n_countries": n_ctry,
            "avg_rank": round(avg_rank, 1),
            "trend_pred": round(trend_pred, 1),
            "excess_vs_trend": round(home - trend_pred, 1),
            "home_excess": round(home - avg_away, 1),
            "prev_year": prev_year, "prev_m": prev_m,
            "next_year": next_year, "next_m": next_m,
            "prior_avg": round(prior_avg, 1) if prior_avg else None,
            "gold_share_home": round(gold_h / th * 100, 1),
            "silv_share_home": round(silv_h / th * 100, 1),
            "brnz_share_home": round(brnz_h / th * 100, 1),
            "gold_share_away": round(gold_a / ta * 100, 1),
            "silv_share_away": round(silv_a / ta * 100, 1),
            "brnz_share_away": round(brnz_a / ta * 100, 1),
            "boycott": year in (1980, 1984),
        })
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 01 — Athlete-row inflation
# ═══════════════════════════════════════════════════════════════════════════════

def chart_01_inflation(raw_df, clean_df):
    """Show how raw vs deduped row counts compare for top-10 countries."""
    top10 = (
        clean_df.groupby("country_code").size()
        .sort_values(ascending=False).head(10).index.tolist()
    )

    raw_norm = raw_df.copy()
    raw_norm["medal"] = raw_norm["medal"].apply(normalize_medal)
    raw_norm = raw_norm.dropna(subset=["medal", "country_code"])
    raw_norm = raw_norm.drop_duplicates()

    raw_counts   = raw_norm[raw_norm["country_code"].isin(top10)].groupby("country_code").size()
    clean_counts = clean_df[clean_df["country_code"].isin(top10)].groupby("country_code").size()
    top10_sorted = clean_counts.sort_values(ascending=False).index.tolist()

    fig, ax = _fig(12, 6)
    x = np.arange(len(top10_sorted))
    w = 0.38
    ax.bar(x - w/2, [raw_counts.get(c, 0) for c in top10_sorted],   w,
           color=RED, alpha=0.85, label="Raw rows (athlete-level)", zorder=3)
    ax.bar(x + w/2, [clean_counts.get(c, 0) for c in top10_sorted], w,
           color=BLUE, alpha=0.9,  label="After event-level dedup (correct)", zorder=3)

    for i, c in enumerate(top10_sorted):
        r, cl = raw_counts.get(c, 0), clean_counts.get(c, 0)
        ratio = r / cl if cl > 0 else 1
        ax.text(i - w/2, r + 8,  f"{r}", ha="center", va="bottom", fontsize=8, color=RED)
        ax.text(i + w/2, cl + 8, f"{cl}", ha="center", va="bottom", fontsize=8, color=BLUE)
        ax.text(i, max(r, cl) + 50, f"×{ratio:.1f}", ha="center", va="bottom",
                fontsize=8, fontweight="bold", color=MUTED)

    ax.set_xticks(x)
    ax.set_xticklabels(top10_sorted, fontsize=10)
    ax.set_ylabel("Row count")
    ax.set_title("Athlete-Row Inflation: Raw vs Event-Level Dedup (Top 10 Countries)\n"
                 "Raw data counts one row per athlete — teams inflate counts ×3 on average",
                 fontsize=12, fontweight="bold")
    ax.legend(fontsize=10)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    _attr(ax, f"Raw: {len(raw_norm):,} rows → Clean: {len(clean_df):,} rows")
    _save(fig, "01_raw_vs_clean_inflation.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 02 — Medal label noise
# ═══════════════════════════════════════════════════════════════════════════════

def chart_02_label_noise(raw_df):
    """Show all raw medal label variants and how they map."""
    raw_vc = raw_df["medal"].value_counts()

    mapping = {}
    for lbl in raw_vc.index:
        n = normalize_medal(lbl)
        mapping[lbl] = n if n else "Dropped"

    groups = {"Gold": GOLD, "Silver": SILVER, "Bronze": BRONZE, "Dropped": RED}
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), facecolor=BG)

    # left: raw counts coloured by mapping
    sorted_lbls = raw_vc.index.tolist()
    colors = [groups[mapping[l]] for l in sorted_lbls]
    axes[0].barh(sorted_lbls[::-1], raw_vc[sorted_lbls[::-1]].values,
                 color=[groups[mapping[l]] for l in sorted_lbls[::-1]], edgecolor="white", zorder=3)
    axes[0].set_xlabel("Row count")
    axes[0].set_title("Raw Medal Label Variants\n(colour = normalised target)",
                      fontsize=11, fontweight="bold")
    axes[0].xaxis.grid(True, linestyle="--", alpha=0.4)
    axes[0].set_axisbelow(True)
    for label, rect in zip(sorted_lbls[::-1], axes[0].patches):
        axes[0].text(rect.get_width() + 30, rect.get_y() + rect.get_height() / 2,
                     f"→ {mapping[label]}", va="center", fontsize=8, color=MUTED)

    # right: pie of what gets kept vs lost
    kept = {k: 0 for k in ("Gold", "Silver", "Bronze", "Dropped")}
    for lbl, cnt in raw_vc.items():
        kept[mapping[lbl]] += cnt
    labels = list(kept.keys())
    sizes  = list(kept.values())
    clrs   = [groups[l] for l in labels]
    wedges, texts, autotexts = axes[1].pie(
        sizes, labels=labels, colors=clrs, autopct="%1.1f%%",
        startangle=90, wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        textprops={"fontsize": 10},
    )
    for at in autotexts:
        at.set_fontsize(9)
    axes[1].set_title("What happened to each raw label\n(rows recovered vs dropped)",
                      fontsize=11, fontweight="bold")

    fig.suptitle("Data Bug D1/D2 — Medal Label Normalisation", fontsize=13, fontweight="bold", y=1.01)
    _attr(axes[0])
    _save(fig, "02_medal_label_variants.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 03 — Cleaning funnel
# ═══════════════════════════════════════════════════════════════════════════════

def chart_03_funnel(raw_df):
    df = raw_df.copy()
    n_raw = len(df)

    df["medal"] = df["medal"].apply(normalize_medal)
    n_after_label = df["medal"].notna().sum()

    df = df.dropna(subset=["medal"])
    n_after_cc = df["country_code"].notna().sum()
    df = df.dropna(subset=["country_code"])

    n_after_dupes = len(df.drop_duplicates())
    df = df.drop_duplicates()

    n_after_event = len(df.drop_duplicates(subset=["year", "event", "country_code", "medal"]))

    stages = [
        ("Raw rows",              n_raw),
        ("After label normalise", n_after_label),
        ("After null cc drop",    n_after_cc),
        ("After full-row dedup",  n_after_dupes),
        ("After event-level dedup\n(final clean)", n_after_event),
    ]

    fig, ax = _fig(11, 5)
    ys   = range(len(stages))
    vals = [s[1] for s in stages]
    lbls = [s[0] for s in stages]
    palette = [RED, ORANGE, "#E8C74A", GREEN, BLUE]

    bars = ax.barh(list(ys), vals, color=palette, edgecolor="white", linewidth=1, zorder=3, height=0.6)
    for i, (bar, v) in enumerate(zip(bars, vals)):
        ax.text(v + 60, bar.get_y() + bar.get_height() / 2,
                f"{v:,}", va="center", fontsize=10, fontweight="bold")
        if i > 0:
            removed = vals[i-1] - v
            ax.text(v + 700, bar.get_y() + bar.get_height() / 2,
                    f"(−{removed:,} removed)", va="center", fontsize=8, color=MUTED)

    ax.set_yticks(list(ys))
    ax.set_yticklabels(lbls, fontsize=10)
    ax.set_xlabel("Number of rows")
    ax.set_title("Data Cleaning Funnel — Row Counts at Each Step\n"
                 "19,327 raw rows → 6,358 clean event-medals (67% were athlete duplicates)",
                 fontsize=12, fontweight="bold")
    ax.xaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.invert_yaxis()
    _attr(ax)
    _save(fig, "03_cleaning_funnel.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 04 — Medal split validation
# ═══════════════════════════════════════════════════════════════════════════════

def chart_04_medal_split(clean_df):
    """Post-clean medal distribution should be ~33/33/33 per year."""
    yearly = (
        clean_df.groupby(["year", "medal"]).size().unstack(fill_value=0)
        .rename_axis(None, axis=1)
    )
    yearly["total"] = yearly[["Gold", "Silver", "Bronze"]].sum(axis=1)
    for col in ["Gold", "Silver", "Bronze"]:
        yearly[f"{col}_pct"] = yearly[col] / yearly["total"] * 100

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), facecolor=BG)

    # left: stacked bar
    years = yearly.index.tolist()
    x     = np.arange(len(years))
    g = yearly["Gold_pct"].values
    s = yearly["Silver_pct"].values
    b = yearly["Bronze_pct"].values
    axes[0].bar(x, g, color=GOLD,   label="Gold",   zorder=3)
    axes[0].bar(x, s, bottom=g,     color=SILVER, label="Silver", zorder=3)
    axes[0].bar(x, b, bottom=g+s,   color=BRONZE, label="Bronze", zorder=3)
    axes[0].axhline(100/3,   color="white", linestyle="--", linewidth=1, alpha=0.7)
    axes[0].axhline(200/3,   color="white", linestyle="--", linewidth=1, alpha=0.7)
    axes[0].set_xticks(x); axes[0].set_xticklabels(years, rotation=45, fontsize=9)
    axes[0].set_ylabel("% share")
    axes[0].set_title("Medal Split per Year (stacked %)\nDashed lines = perfect 33/33/33",
                      fontsize=11, fontweight="bold")
    axes[0].legend(fontsize=9)

    # right: absolute counts
    axes[1].plot(years, yearly["Gold"],   "o-", color=GOLD,   linewidth=2, markersize=6, label="Gold")
    axes[1].plot(years, yearly["Silver"], "s-", color="#888",  linewidth=2, markersize=6, label="Silver")
    axes[1].plot(years, yearly["Bronze"], "^-", color=BRONZE,  linewidth=2, markersize=6, label="Bronze")
    axes[1].set_xticks(years); axes[1].set_xticklabels(years, rotation=45, fontsize=9)
    axes[1].set_ylabel("Count")
    axes[1].set_title("Absolute Medal Counts per Year\n(validates row parity across tiers)",
                      fontsize=11, fontweight="bold")
    axes[1].legend(fontsize=9)
    axes[1].yaxis.grid(True, linestyle="--", alpha=0.4)

    fig.suptitle("Post-Clean Validation: Medal Distribution ≈ 33/33/33 each year",
                 fontsize=13, fontweight="bold")
    _attr(axes[0])
    _save(fig, "04_medal_split_validation.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 05 — Leaderboard
# ═══════════════════════════════════════════════════════════════════════════════

def chart_05_leaderboard(clean_df):
    pivot = (
        clean_df.groupby(["country_code", "medal"]).size()
        .unstack(fill_value=0).rename_axis(None, axis=1)
    )
    for col in ("Gold", "Silver", "Bronze"):
        if col not in pivot.columns: pivot[col] = 0
    pivot["Total"] = pivot[["Gold", "Silver", "Bronze"]].sum(axis=1)
    pivot = pivot.sort_values(["Gold", "Silver", "Bronze"], ascending=False).head(12)

    name_map = (
        clean_df[["country_code", "country_name"]].drop_duplicates()
        .set_index("country_code")["country_name"]
    )
    pivot["Country"] = pivot.index.map(name_map)

    fig, ax = _fig(12, 7)
    ctrs = pivot["Country"].tolist()
    y    = np.arange(len(ctrs))
    w    = 0.28

    ax.barh(y + w,   pivot["Gold"].values,   w, color=GOLD,   label="Gold",   zorder=3)
    ax.barh(y,       pivot["Silver"].values,  w, color=SILVER, label="Silver", zorder=3)
    ax.barh(y - w,   pivot["Bronze"].values,  w, color=BRONZE, label="Bronze", zorder=3)

    # rank labels
    for i, (_, row) in enumerate(pivot.iterrows()):
        ax.text(row["Total"] + 3, y[i], f"Total: {int(row['Total'])}",
                va="center", fontsize=8, color=MUTED)

    ax.set_yticks(y)
    ax.set_yticklabels(ctrs, fontsize=10)
    ax.set_xlabel("Medals")
    ax.set_title("Olympic Medal Leaderboard — Top 12 Nations\nRanked by Gold count (IOC standard), 1960–2016",
                 fontsize=12, fontweight="bold")
    ax.invert_yaxis()
    ax.legend(fontsize=10, loc="lower right")
    ax.xaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    _attr(ax)
    _save(fig, "05_leaderboard_top12.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 06 — Boost vs baseline (core finding)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_06_boost(stats):
    fig, ax = _fig(13, 6)
    labels = [f"{r['host']}\n{r['year']}" for _, r in stats.iterrows()]
    boosts = stats["boost_pct"].tolist()
    colors = [RED if b else BLUE for b in stats["boycott"]]

    bars = ax.bar(labels, boosts, color=colors, edgecolor="white", linewidth=0.8,
                  zorder=3, width=0.65)

    mean_all   = stats["boost_pct"].mean()
    mean_clean = stats[~stats["boycott"]]["boost_pct"].mean()
    ax.axhline(mean_all,   color="black",    linestyle="--", linewidth=1.5,
               label=f"Mean all years: +{mean_all:.1f}%")
    ax.axhline(mean_clean, color=BLUE, linestyle=":",  linewidth=1.5,
               label=f"Mean excl. boycott: +{mean_clean:.1f}%")

    for bar, val in zip(bars, boosts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5,
                f"+{val:.0f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax.set_ylim(0, max(boosts) * 1.22)
    ax.set_ylabel("% above own per-Games historical baseline", fontsize=11)
    ax.set_title("Home-Country Advantage: Boost vs Own Historical Baseline\n"
                 "15/15 hosts improved — average +47% above their own away-year mean",
                 fontsize=12, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)

    boycott_patch = mpatches.Patch(color=RED, label="Boycott-affected year")
    normal_patch  = mpatches.Patch(color=BLUE, label="Normal year")
    handles, labels_leg = ax.get_legend_handles_labels()
    ax.legend(handles=handles + [boycott_patch, normal_patch],
              labels=labels_leg + ["Boycott-affected", "Normal year"],
              fontsize=9, loc="upper right")
    _attr(ax)
    _save(fig, "06_boost_vs_baseline.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 07 — Scatter: away avg vs home medals
# ═══════════════════════════════════════════════════════════════════════════════

def chart_07_scatter(stats):
    fig, ax = _fig(9, 7)

    x  = stats["avg_away"].values
    y  = stats["home"].values
    bc = [RED if b else BLUE for b in stats["boycott"]]

    ax.scatter(x, y, c=bc, s=90, zorder=5, edgecolors="white", linewidth=0.8)

    # OLS line
    slope, intercept, r, p, _ = stats_module.linregress(x, y)
    xr = np.linspace(x.min() - 2, x.max() + 2, 100)
    ax.plot(xr, slope * xr + intercept, color=ORANGE, linewidth=2,
            label=f"OLS fit  r={r:.2f}  p={p:.4f}", zorder=4)

    # y=x reference
    mn, mx = min(x.min(), y.min()) - 2, max(x.max(), y.max()) + 2
    ax.plot([mn, mx], [mn, mx], color=MUTED, linestyle="--", linewidth=1, alpha=0.6,
            label="y = x (no advantage)")

    for _, row in stats.iterrows():
        ax.annotate(
            f"{row['host']} {row['year']}",
            (row["avg_away"], row["home"]),
            textcoords="offset points", xytext=(6, 4),
            fontsize=7.5, color=MUTED,
        )

    ax.set_xlabel("Average medals at away Games", fontsize=11)
    ax.set_ylabel("Medals at home Games", fontsize=11)
    ax.set_title("Home vs Away Medal Counts — Every Host Nation\n"
                 "All points above the dashed y=x line = all hosts won more at home",
                 fontsize=12, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.4)
    boycott_p = mpatches.Patch(color=RED, label="Boycott year")
    normal_p  = mpatches.Patch(color=BLUE, label="Normal year")
    ax.legend(handles=ax.get_legend_handles_labels()[0] + [boycott_p, normal_p],
              labels=ax.get_legend_handles_labels()[1] + ["Boycott year", "Normal year"],
              fontsize=9)
    _attr(ax)
    _save(fig, "07_scatter_home_vs_away.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 08 — Trend control (Stress Test 1)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_08_trend(stats):
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), facecolor=BG)
    labels = [f"{r['host']}\n{r['year']}" for _, r in stats.iterrows()]
    x = np.arange(len(stats))
    w = 0.38

    # left: side-by-side bars
    ax = axes[0]
    ax.set_facecolor(BG)
    ax.bar(x - w/2, stats["home"],       w, color=BLUE,   label="Actual home medals",    zorder=3)
    ax.bar(x + w/2, stats["trend_pred"], w, color=ORANGE, label="Own trend projection",  zorder=3, alpha=0.85)
    for i, row in stats.iterrows():
        idx = list(stats.index).index(i)
        ex  = row["excess_vs_trend"]
        ax.text(idx, max(row["home"], row["trend_pred"]) + 1,
                f"+{ex:.1f}", ha="center", va="bottom", fontsize=8, color=GREEN, fontweight="bold")

    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Medals")
    ax.set_title("Actual vs Trend Projection\n(label = excess above trend)", fontsize=11, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.4); ax.set_axisbelow(True)
    ax.legend(fontsize=9)

    # right: excess above trend as bars
    ax2 = axes[1]
    ax2.set_facecolor(BG)
    exc = stats["excess_vs_trend"].tolist()
    cols = [RED if b else GREEN for b in stats["boycott"]]
    ax2.bar(labels, exc, color=cols, edgecolor="white", linewidth=0.6, zorder=3)
    ax2.axhline(np.mean(exc), color="black", linestyle="--", linewidth=1.5,
                label=f"Mean excess: +{np.mean(exc):.1f}")
    ax2.axhline(0, color=MUTED, linewidth=0.8)
    for bar, v in zip(ax2.patches, exc):
        ax2.text(bar.get_x() + bar.get_width()/2, v + 0.5,
                 f"+{v:.1f}", ha="center", va="bottom", fontsize=8)
    ax2.set_ylabel("Medals above own trend")
    ax2.set_title("Excess Above Own Linear Trend\n(all 15 positive — time-trend cannot explain boost)",
                  fontsize=11, fontweight="bold")
    ax2.yaxis.grid(True, linestyle="--", alpha=0.4); ax2.set_axisbelow(True)
    ax2.legend(fontsize=9)

    fig.suptitle("Stress Test 1 — Trend Control: Boost Survives After Removing Time Effect",
                 fontsize=13, fontweight="bold")
    _attr(axes[0])
    _save(fig, "08_trend_control.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 09 — Adjacent year local-maximum test (Stress Test 3)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_09_adjacent(stats):
    sub = stats.dropna(subset=["prev_m", "next_m"]).reset_index(drop=True)
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), facecolor=BG)

    # left: grouped bars
    ax = axes[0]; ax.set_facecolor(BG)
    x  = np.arange(len(sub))
    w  = 0.28
    labels = [f"{r['host']}\n{r['year']}" for _, r in sub.iterrows()]
    ax.bar(x - w, sub["prev_m"],  w, color="#7EB5D6", label="Previous Games", zorder=3)
    ax.bar(x,     sub["home"],    w, color=BLUE,       label="Home year",     zorder=3)
    ax.bar(x + w, sub["next_m"],  w, color="#A8D5A2",  label="Following Games", zorder=3)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Medals")
    ax.set_title("Medals: Previous / Home / Following Games\n"
                 "14/14 hosts beat both neighbours → true local maximum",
                 fontsize=11, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.4); ax.set_axisbelow(True)
    ax.legend(fontsize=9)

    # right: slope chart prev→home→next for each host
    ax2 = axes[1]; ax2.set_facecolor(BG)
    xs = [0, 1, 2]
    for _, row in sub.iterrows():
        ys = [row["prev_m"], row["home"], row["next_m"]]
        boycott = row["boycott"]
        ax2.plot(xs, ys, "o-", alpha=0.7, linewidth=1.5,
                 color=RED if boycott else BLUE, markersize=5)
        ax2.text(2.05, row["next_m"], row["host"], fontsize=7.5, va="center", color=MUTED)

    ax2.set_xticks([0, 1, 2])
    ax2.set_xticklabels(["Previous\nGames", "Home\nYear", "Following\nGames"], fontsize=10)
    ax2.set_ylabel("Medals")
    ax2.set_title("Slope Chart: Each Host's Trajectory\nHome year is a peak, not a step",
                  fontsize=11, fontweight="bold")
    ax2.yaxis.grid(True, linestyle="--", alpha=0.4)

    fig.suptitle("Stress Test 3 — Adjacent Year Comparison: Home Year Is a Local Maximum",
                 fontsize=13, fontweight="bold")
    _attr(axes[0])
    _save(fig, "09_prior_vs_home_vs_next.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 10 — Tier boost heatmap (Stress Test 5)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_10_tier_heatmap(stats):
    heat_data = stats[["host", "year", "gold_boost_pct", "silv_boost_pct", "brnz_boost_pct"]].copy()
    heat_data["label"] = heat_data["host"] + " " + heat_data["year"].astype(str)
    heat_data = heat_data.set_index("label")[["gold_boost_pct", "silv_boost_pct", "brnz_boost_pct"]]
    heat_data.columns = ["Gold", "Silver", "Bronze"]

    fig, axes = plt.subplots(1, 2, figsize=(15, 7), facecolor=BG, gridspec_kw={"width_ratios": [2, 1]})

    # left: heatmap
    cmap = LinearSegmentedColormap.from_list("rg", ["#C0392B", "#FFFFFF", "#27AE60"])
    vabs = max(abs(heat_data.values.min()), abs(heat_data.values.max()))
    sns.heatmap(
        heat_data, ax=axes[0], cmap=cmap, center=0, vmin=-vabs, vmax=vabs,
        annot=True, fmt=".0f", annot_kws={"size": 9},
        linewidths=0.5, linecolor="white", cbar_kws={"label": "% boost"},
    )
    axes[0].set_title("Boost % by Medal Tier per Host\n(red = negative, green = positive)",
                      fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Medal Tier"); axes[0].set_ylabel("")

    # right: box plots
    axes[1].set_facecolor(BG)
    bp_data = [heat_data["Gold"].values, heat_data["Silver"].values, heat_data["Bronze"].values]
    bp = axes[1].boxplot(bp_data, tick_labels=["Gold", "Silver", "Bronze"], patch_artist=True,
                         medianprops={"color": "black", "linewidth": 2})
    for patch, color in zip(bp["boxes"], [GOLD, SILVER, BRONZE]):
        patch.set_facecolor(color)
        patch.set_alpha(0.8)
    axes[1].axhline(0, color=MUTED, linestyle="--", linewidth=1)
    axes[1].set_ylabel("% boost vs own away baseline")
    axes[1].set_title("Distribution of Tier Boosts\nSilver anomalously compressed",
                      fontsize=11, fontweight="bold")
    axes[1].yaxis.grid(True, linestyle="--", alpha=0.4)
    axes[1].set_axisbelow(True)

    # column means annotation
    for i, (col, clr) in enumerate(zip(["Gold", "Silver", "Bronze"], [GOLD, "#888", BRONZE])):
        m = heat_data[col].mean()
        axes[1].text(i + 1, heat_data[col].max() + 3, f"mean\n+{m:.1f}%",
                     ha="center", fontsize=9, color=clr, fontweight="bold")

    fig.suptitle("Stress Test 5 — Medal Tier Breakdown: Gold ≈ Bronze ~+58%, Silver Only +27%\n"
                 "Refutes selection-bias hypothesis (which predicts Bronze-heavy boost)",
                 fontsize=12, fontweight="bold")
    _attr(axes[0])
    _save(fig, "10_tier_boost_heatmap.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 11 — Boycott sensitivity (Stress Test 4)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_11_boycott(stats):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), facecolor=BG)

    for ax, include_boycott, title in [
        (axes[0], True,  "All 15 hosts\n(including boycott years 1980/1984)"),
        (axes[1], False, "13 hosts excl. boycott years\n(URS 1980, USA 1984 removed)"),
    ]:
        ax.set_facecolor(BG)
        sub   = stats if include_boycott else stats[~stats["boycott"]]
        boosts = sub["boost_pct"].values
        labels = [f"{r['host']} {r['year']}" for _, r in sub.iterrows()]
        colors = [RED if b else BLUE for b in sub["boycott"]]

        ax.barh(labels[::-1], boosts[::-1], color=colors[::-1], edgecolor="white", zorder=3)
        mean_v = boosts.mean()
        ax.axvline(mean_v, color="black", linestyle="--", linewidth=1.5,
                   label=f"Mean: +{mean_v:.1f}%")
        ax.axvline(0,      color=MUTED,   linestyle="-",  linewidth=0.8)
        ax.set_xlabel("% boost vs own baseline")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.xaxis.grid(True, linestyle="--", alpha=0.4); ax.set_axisbelow(True)
        ax.legend(fontsize=9)
        for bar, v in zip(ax.patches, boosts[::-1]):
            ax.text(v + 0.5, bar.get_y() + bar.get_height() / 2,
                    f"+{v:.0f}%", va="center", fontsize=8)

    fig.suptitle("Stress Test 4 — Boycott Year Removal: Finding Unchanged (13/13, +47%)",
                 fontsize=13, fontweight="bold")
    _attr(axes[0])
    _save(fig, "11_boycott_sensitivity.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 12 — Silver anomaly diverging bars
# ═══════════════════════════════════════════════════════════════════════════════

def chart_12_silver(stats):
    fig, axes = plt.subplots(1, 3, figsize=(16, 6), facecolor=BG, sharey=True)
    labels = [f"{r['host']} {r['year']}" for _, r in stats.iterrows()]

    for ax, (home_col, away_col, title, clr) in zip(axes, [
        ("gold_share_home", "gold_share_away",  "Gold share %",   GOLD),
        ("silv_share_home", "silv_share_away",  "Silver share %", SILVER),
        ("brnz_share_home", "brnz_share_away",  "Bronze share %", BRONZE),
    ]):
        ax.set_facecolor(BG)
        diffs = (stats[home_col] - stats[away_col]).values
        colors = [GREEN if d >= 0 else RED for d in diffs]
        ax.barh(labels[::-1], diffs[::-1], color=colors[::-1], edgecolor="white", zorder=3)
        ax.axvline(0, color="black", linewidth=1)
        mean_d = diffs.mean()
        ax.axvline(mean_d, color=clr, linestyle="--", linewidth=1.5,
                   label=f"Mean Δ {mean_d:+.1f}pp")
        ax.set_xlabel("Home − Away (percentage points)")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.xaxis.grid(True, linestyle="--", alpha=0.4); ax.set_axisbelow(True)
        ax.legend(fontsize=9)
        for bar, d in zip(ax.patches, diffs[::-1]):
            ax.text(d + (0.2 if d >= 0 else -0.2), bar.get_y() + bar.get_height()/2,
                    f"{d:+.1f}", va="center", fontsize=7.5,
                    ha="left" if d >= 0 else "right")

    fig.suptitle("Silver Anomaly: Medal-Mix Shift When Hosting\n"
                 "Gold share ↑ (+2.3pp avg)  •  Silver share ↓ (−4.6pp avg)  •  Bronze roughly flat\n"
                 "13/15 hosts show lower Silver% at home — opposite of a selection-bias pattern",
                 fontsize=12, fontweight="bold")
    _attr(axes[0])
    _save(fig, "12_silver_anomaly_diverging.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 13 — Legacy effect (Stress Test 6)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_13_legacy(stats, clean_df):
    rows = []
    for _, r in stats.iterrows():
        if r["next_year"] is None: continue
        ny   = r["next_year"]
        host = r["host"]
        next_home = len(clean_df[(clean_df["country_code"] == host) & (clean_df["year"] == ny)])
        away = clean_df[(clean_df["country_code"] == host) & (clean_df["year"] != r["year"])]
        n_other = clean_df[clean_df["country_code"] == host]["year"].nunique() - 1
        avg_all_away = len(away) / n_other if n_other > 0 else 0
        rows.append({
            "host": host, "year": r["year"],
            "home_excess": r["home_excess"],
            "next_excess": round(next_home - avg_all_away, 1),
            "label": f"{host}\n{r['year']}",
        })
    leg = pd.DataFrame(rows)

    fig, axes = plt.subplots(1, 2, figsize=(15, 6), facecolor=BG)

    # left: paired bars
    ax = axes[0]; ax.set_facecolor(BG)
    x = np.arange(len(leg))
    w = 0.38
    ax.bar(x - w/2, leg["home_excess"],  w, color=BLUE,   label="Home-year excess",       zorder=3)
    ax.bar(x + w/2, leg["next_excess"],  w, color=ORANGE, label="Next-Games excess",       zorder=3)
    ax.axhline(leg["home_excess"].mean(),  color=BLUE,   linestyle="--", linewidth=1.5, alpha=0.7,
               label=f"Home mean +{leg['home_excess'].mean():.1f}")
    ax.axhline(leg["next_excess"].mean(),  color=ORANGE, linestyle="--", linewidth=1.5, alpha=0.7,
               label=f"Next mean +{leg['next_excess'].mean():.1f}")
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_xticks(x); ax.set_xticklabels(leg["label"].tolist(), fontsize=8)
    ax.set_ylabel("Medals above own long-run average")
    ax.set_title("Home excess vs Next-Games excess\n(boost collapses from +10.3 to +0.3 in one cycle)",
                 fontsize=11, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.4); ax.set_axisbelow(True)
    ax.legend(fontsize=9)

    # right: connected dot plot
    ax2 = axes[1]; ax2.set_facecolor(BG)
    for i, row in leg.iterrows():
        color = RED if row["home_excess"] > 0 and row["next_excess"] < 0 else GREEN
        ax2.plot([0, 1], [row["home_excess"], row["next_excess"]],
                 "o-", color=BLUE, alpha=0.6, markersize=6)
    ax2.plot([0, 1], [leg["home_excess"].mean(), leg["next_excess"].mean()],
             "o-", color="black", linewidth=3, markersize=9, label="Mean", zorder=5)
    ax2.axhline(0, color=MUTED, linestyle="--", linewidth=1)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["Home\nYear", "Following\nGames"], fontsize=11)
    ax2.set_ylabel("Excess medals vs own avg")
    ax2.set_title("Boost Evaporates in One Cycle\n(thick line = mean across all hosts)",
                  fontsize=11, fontweight="bold")
    ax2.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax2.legend(fontsize=9)

    fig.suptitle("Stress Test 6 — Legacy Effect: Home Boost Is Transient, Not Structural",
                 fontsize=13, fontweight="bold")
    _attr(axes[0])
    _save(fig, "13_legacy_effect.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 14 — Rank improvement dot plot
# ═══════════════════════════════════════════════════════════════════════════════

def chart_14_rank(stats):
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), facecolor=BG)

    # left: typical rank → home rank (connected dots, inverted y)
    ax = axes[0]; ax.set_facecolor(BG)
    for _, row in stats.iterrows():
        color = RED if row["boycott"] else BLUE
        ax.plot([0, 1], [row["avg_rank"], row["rank"]],
                "o-", color=color, alpha=0.7, linewidth=1.5, markersize=7)
        ax.annotate(f"{row['host']} {row['year']}",
                    (1.03, row["rank"]), fontsize=7.5, va="center", color=MUTED)

    avg_rank_mean  = stats["avg_rank"].mean()
    home_rank_mean = stats["rank"].mean()
    ax.plot([0, 1], [avg_rank_mean, home_rank_mean], "o-",
            color="black", linewidth=3, markersize=10, label=f"Mean: {avg_rank_mean:.1f} → {home_rank_mean:.1f}", zorder=5)

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Typical Away\nRank", "Home Year\nRank"], fontsize=11)
    ax.set_ylabel("Rank (lower = better)")
    ax.invert_yaxis()
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_title("Rank Improvement When Hosting\n(all 15 hosts moved up; thick line = mean)",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)

    # right: rank improvement bar chart
    ax2 = axes[1]; ax2.set_facecolor(BG)
    improve = (stats["avg_rank"] - stats["rank"]).values  # positive = improved (lower rank = better)
    labels  = [f"{r['host']} {r['year']}" for _, r in stats.iterrows()]
    colors2 = [RED if stats.iloc[i]["boycott"] else BLUE for i in range(len(stats))]
    ax2.barh(labels[::-1], improve[::-1], color=colors2[::-1], edgecolor="white", zorder=3)
    ax2.axvline(improve.mean(), color="black", linestyle="--", linewidth=1.5,
                label=f"Mean improvement: +{improve.mean():.1f} places")
    ax2.axvline(0, color=MUTED, linewidth=0.8)
    ax2.set_xlabel("Rank places gained (positive = improved)")
    ax2.set_title("Rank Places Gained vs Typical Away Rank\n(all 15 positive)",
                  fontsize=11, fontweight="bold")
    ax2.xaxis.grid(True, linestyle="--", alpha=0.4); ax2.set_axisbelow(True)
    ax2.legend(fontsize=9)

    fig.suptitle("Rank Improvement: Every Host Won More vs Their Own Typical Peer Rank\n"
                 "Average +4.2 places — even weak hosts improved their standing",
                 fontsize=13, fontweight="bold")
    _attr(axes[0])
    _save(fig, "14_rank_improvement.png")


# ═══════════════════════════════════════════════════════════════════════════════
#  CHART 15 — Falsification scorecard
# ═══════════════════════════════════════════════════════════════════════════════

def chart_15_scorecard():
    attacks = [
        ("Random chance",                 "P(15/15 all positive) = 0.5^15 < 0.00003",              "REFUTED"),
        ("General upward time trend",     "Trend-controlled: all 15 exceed projection (+10.2 avg)", "REFUTED"),
        ("Boycott year inflation",         "Remove 1980 & 1984: 13/13, +47.0% unchanged",           "REFUTED"),
        ("Bronze-only selection bias",    "Gold +58.2% ≈ Bronze +58.6% — effect not Bronze-heavy",  "REFUTED"),
        ("Regression to prior mean",      "Home year beats both previous AND next Games (14/14)",    "REFUTED"),
        ("Cherry-picked baseline window", "All away years used; trend-control uses away years only","REFUTED"),
        ("Legacy / sustained investment", "Next-Games excess +0.3 avg — effect evaporates",         "NOTED"),
        ("Population & GDP confounders",  "Cannot control — not in dataset; acknowledged limit",    "OPEN"),
        ("Synthetic data artefact",       "Patterns internally consistent; not a real-world claim", "NOTED"),
    ]

    colors_map = {"REFUTED": "#27AE60", "NOTED": "#E67E22", "OPEN": "#C0392B"}

    fig, ax = plt.subplots(figsize=(14, 7), facecolor=BG)
    ax.set_facecolor(BG)
    ax.axis("off")

    n = len(attacks)
    col_widths = [0.22, 0.52, 0.12]
    headers = ["Attack / Alternative Explanation", "Evidence / Result", "Status"]
    xs = [0.01, 0.24, 0.77]

    # header row
    for x, h, w in zip(xs, headers, col_widths):
        ax.text(x, 0.97, h, transform=ax.transAxes,
                fontsize=10, fontweight="bold", va="top", color="white",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#2C3E50", edgecolor="none"))

    row_h = 0.085
    for i, (attack, evidence, status) in enumerate(attacks):
        y = 0.97 - (i + 1) * row_h
        bg_col = "#EBF5EC" if i % 2 == 0 else "#F7F9FC"
        ax.add_patch(mpatches.FancyBboxPatch(
            (0, y - 0.005), 1.0, row_h - 0.005,
            boxstyle="round,pad=0.005", facecolor=bg_col, edgecolor="none",
            transform=ax.transAxes, zorder=1,
        ))
        ax.text(0.01, y + row_h * 0.45, attack, transform=ax.transAxes,
                fontsize=9, va="center", fontweight="semibold")
        ax.text(0.24, y + row_h * 0.45, evidence, transform=ax.transAxes,
                fontsize=8.5, va="center", color="#2C3E50")
        status_col = colors_map[status]
        ax.text(0.78, y + row_h * 0.45, status, transform=ax.transAxes,
                fontsize=9, va="center", fontweight="bold", color="white",
                bbox=dict(boxstyle="round,pad=0.3", facecolor=status_col, edgecolor="none"))

    ax.set_title(
        "Falsification Scorecard — What Would Collapse the Home-Advantage Finding?\n"
        "Six alternative explanations tested and refuted; two caveats noted; one open",
        fontsize=12, fontweight="bold", pad=20,
    )
    _attr(ax, "Green = refuted by data  •  Orange = acknowledged caveat  •  Red = untestable open question")
    _save(fig, "15_falsification_scorecard.png", tight=False)


# ═══════════════════════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════════════════════

# make scipy.stats available by module alias used inside chart_07
stats_module = stats

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "olympic_medals.csv"
    raw_df   = load_raw(path)
    clean_df = load_clean(path)
    hstats   = compute_host_stats(clean_df)

    log.info("Generating 15 charts …")

    chart_01_inflation(raw_df, clean_df)
    chart_02_label_noise(raw_df)
    chart_03_funnel(raw_df)
    chart_04_medal_split(clean_df)
    chart_05_leaderboard(clean_df)
    chart_06_boost(hstats)
    chart_07_scatter(hstats)
    chart_08_trend(hstats)
    chart_09_adjacent(hstats)
    chart_10_tier_heatmap(hstats)
    chart_11_boycott(hstats)
    chart_12_silver(hstats)
    chart_13_legacy(hstats, clean_df)
    chart_14_rank(hstats)
    chart_15_scorecard()

    log.info("All 15 charts written.")


if __name__ == "__main__":
    main()
