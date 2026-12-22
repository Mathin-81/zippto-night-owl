"""
run_unit_economics.py
Runs the full unit economics pipeline, saves outputs, builds charts,
runs reconciliation tests, and prints the full report.
Run from project root:  python run_unit_economics.py
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import plotly.graph_objects as go
import duckdb

from src.config import PROCESSED_DIR, RAW_FILES, OUTPUTS_DIR, logger
from src.unit_economics import run_unit_economics

FIGURES = OUTPUTS_DIR / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)


# ── Load data ─────────────────────────────────────────────────────────────────

def load_data():
    orders  = pd.read_parquet(PROCESSED_DIR / "cleaned_orders.parquet")
    refunds = pd.read_parquet(PROCESSED_DIR / "cleaned_refunds.parquet")
    stores  = pd.read_csv(RAW_FILES["stores"])
    return orders, refunds, stores


# ── Waterfall chart ───────────────────────────────────────────────────────────

def chart_waterfall(wf: pd.DataFrame, night_wf: pd.DataFrame, day_wf: pd.DataFrame):
    def _plot_wf(df, title, fname):
        steps  = df["step"].tolist()
        values = df["value"].tolist()

        # Running total for bar base
        running = 0
        bases, heights, colors = [], [], []
        for i, (s, v) in enumerate(zip(steps, values)):
            if s.startswith("="):
                bases.append(0)
                heights.append(v)
                colors.append("#2c7bb6" if v >= 0 else "#d7191c")
            else:
                if v >= 0:
                    bases.append(running)
                    heights.append(v)
                    colors.append("#1a9641")
                else:
                    bases.append(running + v)
                    heights.append(-v)
                    colors.append("#d7191c")
            if not s.startswith("="):
                running += v

        fig, ax = plt.subplots(figsize=(13, 6))
        bars = ax.bar(steps, heights, bottom=bases, color=colors, edgecolor="white", linewidth=0.8)

        for bar, h, b, v in zip(bars, heights, bases, values):
            label = f"₹{v/1e6:.2f}M" if abs(v) >= 1e6 else f"₹{v:,.0f}"
            ax.text(bar.get_x() + bar.get_width()/2,
                    b + h + abs(max(heights))*0.01,
                    label, ha="center", va="bottom", fontsize=8.5, fontweight="bold")

        ax.set_title(title, fontsize=13, pad=14)
        ax.set_ylabel("INR")
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e6:.1f}M"))
        ax.axhline(0, color="black", linewidth=0.6)
        plt.xticks(rotation=30, ha="right", fontsize=9)
        plt.tight_layout()
        path = FIGURES / f"{fname}.png"
        plt.savefig(str(path), dpi=150, bbox_inches="tight")
        plt.close()
        logger.info("Saved %s", fname)

    _plot_wf(wf,       "Contribution Margin Waterfall — All Orders (since launch)", "15_waterfall_all")
    _plot_wf(night_wf, "Contribution Margin Waterfall — Night Orders (since launch)", "16_waterfall_night")
    _plot_wf(day_wf,   "Contribution Margin Waterfall — Day Orders (since launch)",  "17_waterfall_day")


def build_period_waterfall(orders: pd.DataFrame, period: str) -> pd.DataFrame:
    sub = orders[orders["is_since_launch"] & (orders["period"] == period)]
    steps = [
        ("GMV",                    sub["gmv"].sum()),
        ("- Discounts",           -sub["discount"].sum()),
        ("- Refunds",             -sub["refund_abs"].sum()),
        ("= Net GMV",              sub["net_gmv"].sum()),
        ("Net Revenue",            sub["net_revenue"].sum()),
        ("- Rider Cost",          -sub["rider_cost"].sum()),
        ("- Packaging",           -sub["packaging_cost"].sum()),
        ("- Night Store",         -sub["night_store_cost_per_order"].sum()),
        ("= Contribution Margin",  sub["contribution_margin"].sum()),
    ]
    df = pd.DataFrame(steps, columns=["step", "value"])
    df["value"] = df["value"].round(0)
    return df


# ── CM by week chart ──────────────────────────────────────────────────────────

def chart_cm_by_week(summary_week: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(14, 5))
    for period, color in [("Night", "#1f3a5f"), ("Day", "#f0a500")]:
        sub = summary_week[summary_week["period"] == period].sort_values("week_start")
        ax.plot(sub["week_start"].astype(str), sub["avg_cm"],
                marker="o", label=period, color=color, linewidth=2)
    ax.axvline(x=7, color="red", linestyle="--", linewidth=1, label="Night launch (W9)")
    ax.axhline(0, color="black", linewidth=0.6, linestyle=":")
    ax.set_title("Average Contribution Margin per Order by Week", fontsize=13)
    ax.set_ylabel("Avg CM per Order (INR)")
    ax.set_xlabel("Week")
    ax.legend()
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.tight_layout()
    plt.savefig(str(FIGURES / "18_cm_by_week.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 18_cm_by_week")


# ── CM by hour band chart ─────────────────────────────────────────────────────

def chart_cm_by_hour(summary_hour: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = ["#1f3a5f" if "Night" in b else "#f0a500" if "Shoulder" in b or "Late" in b
              else "#636EFA" for b in summary_hour["hour_band"]]
    bars = ax.bar(summary_hour["hour_band"], summary_hour["avg_cm"], color=colors, edgecolor="white")
    ax.axhline(0, color="black", linewidth=0.8)
    for bar, v in zip(bars, summary_hour["avg_cm"]):
        ax.text(bar.get_x() + bar.get_width()/2, v + 0.5,
                f"₹{v:.1f}", ha="center", va="bottom", fontsize=9)
    ax.set_title("Average Contribution Margin per Order by Hour Band", fontsize=13)
    ax.set_ylabel("Avg CM per Order (INR)")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    plt.savefig(str(FIGURES / "19_cm_by_hour_band.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 19_cm_by_hour_band")


# ── Sensitivity chart ─────────────────────────────────────────────────────────

def chart_sensitivity(sensitivity: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    axes[0].plot(sensitivity["volume_multiplier"], sensitivity["cm_per_order"],
                 marker="o", color="#1f3a5f", linewidth=2)
    axes[0].axhline(0, color="red", linestyle="--", linewidth=1)
    axes[0].axvline(1.0, color="gray", linestyle=":", linewidth=1)
    axes[0].set_title("Night CM per Order vs Volume Multiplier")
    axes[0].set_xlabel("Volume Multiplier (1.0 = actual)")
    axes[0].set_ylabel("CM per Order (INR)")
    for _, row in sensitivity.iterrows():
        axes[0].annotate(f"₹{row['cm_per_order']:.1f}",
                         (row["volume_multiplier"], row["cm_per_order"]),
                         textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)

    axes[1].bar(sensitivity["volume_multiplier"].astype(str),
                sensitivity["total_contribution_margin"] / 1e6,
                color=["#d7191c" if v < 0 else "#1a9641"
                       for v in sensitivity["total_contribution_margin"]],
                edgecolor="white")
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_title("Total Night CM vs Volume Multiplier")
    axes[1].set_xlabel("Volume Multiplier")
    axes[1].set_ylabel("Total CM (INR millions)")

    plt.suptitle("Sensitivity: Night Store Cost vs Order Volume", fontsize=13, y=1.01)
    plt.tight_layout()
    plt.savefig(str(FIGURES / "20_sensitivity.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 20_sensitivity")


# ── Reconciliation tests ──────────────────────────────────────────────────────

def run_reconciliation_tests(results: dict) -> list[dict]:
    orders  = results["orders"]
    grid    = results["grid"]
    since   = orders[orders["is_since_launch"]]
    night_s = since[since["is_night"]]

    tests = []

    def check(name, condition, detail=""):
        status = "PASS" if condition else "FAIL"
        tests.append({"test": name, "status": status, "detail": detail})
        if status == "FAIL":
            logger.warning("RECONCILIATION FAIL: %s — %s", name, detail)

    # T1: Night store cost total matches grid total
    allocated = night_s["night_store_cost_per_order"].sum()
    grid_total = grid["total_store_cost"].sum()
    diff = abs(allocated - grid_total)
    check("Night store cost: allocated == grid total",
          diff < 1.0,
          f"allocated={allocated:,.0f} grid={grid_total:,.0f} diff={diff:.2f}")

    # T2: No negative net_gmv on orders with zero refund
    bad = since[(since["net_gmv"] < -0.01) & (since["refund_abs"] == 0)]
    check("No negative net_gmv on non-refunded orders",
          len(bad) == 0, f"{len(bad)} failing rows")

    # T3: Rider cost matches cost_rider_by_hour for every row
    cost_rider = pd.read_csv(RAW_FILES["cost_rider"]).set_index("hour")["rider_cost_per_order"]
    expected_rider = since["hour"].map(cost_rider)
    mismatch = (since["rider_cost"] - expected_rider).abs() > 0.001
    check("Rider cost matches cost_rider_by_hour",
          mismatch.sum() == 0, f"{mismatch.sum()} mismatches")

    # T4: CM = net_revenue - rider - packaging - night_store
    recomputed = (since["net_revenue"] - since["rider_cost"]
                  - since["packaging_cost"] - since["night_store_cost_per_order"])
    cm_diff = (since["contribution_margin"] - recomputed).abs()
    check("CM = net_rev - rider - packaging - store_cost",
          (cm_diff > 0.01).sum() == 0,
          f"{(cm_diff > 0.01).sum()} rows with discrepancy > 0.01")

    # T5: Net revenue formula
    expected_nr = 0.22 * since["net_gmv"] + since["delivery_fee"]
    nr_diff = (since["net_revenue"] - expected_nr).abs()
    check("Net revenue = 0.22 * net_gmv + delivery_fee",
          (nr_diff > 0.01).sum() == 0,
          f"{(nr_diff > 0.01).sum()} rows with discrepancy > 0.01")

    # T6: Zero-order store-nights have null cost_per_order
    zero_nights = grid[grid["night_orders"] == 0]
    check("Zero-order store-nights have null cost_per_order",
          zero_nights["cost_per_order"].isna().all(),
          f"{zero_nights['cost_per_order'].notna().sum()} unexpected non-null values")

    # T7: Total orders in summary matches cleaned orders
    total_since = len(since)
    summary_total = results["summary_period"]["orders"].sum()
    check("Summary order count matches cleaned data",
          total_since == summary_total,
          f"cleaned={total_since} summary={summary_total}")

    # T8: Refund abs never exceeds original GMV
    ref_check = since[since["refund_abs"] > 0]
    bad_refund = ref_check[ref_check["refund_abs"] > ref_check["gmv"] + 0.01]
    check("Refund abs never exceeds original GMV",
          len(bad_refund) == 0, f"{len(bad_refund)} rows where refund > gmv")

    return tests


# ── Build DuckDB ──────────────────────────────────────────────────────────────

def build_duckdb(results: dict):
    db_path = str(PROCESSED_DIR / "zippto.duckdb")
    con = duckdb.connect(db_path)

    orders  = pd.read_parquet(PROCESSED_DIR / "cleaned_orders.parquet")
    refunds = pd.read_parquet(PROCESSED_DIR / "cleaned_refunds.parquet")
    stores  = pd.read_csv(RAW_FILES["stores"])
    cost_rider = pd.read_csv(RAW_FILES["cost_rider"])

    con.execute("CREATE OR REPLACE TABLE orders_clean AS SELECT * FROM orders")
    con.execute("CREATE OR REPLACE TABLE refunds_clean AS SELECT * FROM refunds")
    con.execute("CREATE OR REPLACE TABLE stores AS SELECT * FROM stores")
    con.execute("CREATE OR REPLACE TABLE cost_rider_by_hour AS SELECT * FROM cost_rider")
    con.execute("CREATE OR REPLACE TABLE order_economics AS SELECT * FROM results['orders']")
    con.execute("CREATE OR REPLACE TABLE store_night_grid AS SELECT * FROM results['grid']")

    con.close()
    logger.info("DuckDB written to %s", db_path)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    logger.info("=== Unit Economics Pipeline ===")

    orders, refunds, stores = load_data()
    results = run_unit_economics(orders, refunds, stores)

    oe      = results["orders"]
    since   = oe[oe["is_since_launch"]]

    # ── Save CSVs ─────────────────────────────────────────────────────────────
    results["summary_period"].to_csv(OUTPUTS_DIR / "unit_economics_summary.csv", index=False)
    results["summary_city"].to_csv(OUTPUTS_DIR / "unit_economics_by_city.csv", index=False)
    results["summary_hour"].to_csv(OUTPUTS_DIR / "unit_economics_by_hour.csv", index=False)
    results["summary_store"].to_csv(OUTPUTS_DIR / "unit_economics_by_store.csv", index=False)
    results["summary_week"].to_csv(OUTPUTS_DIR / "unit_economics_by_week.csv", index=False)
    results["grid"].to_csv(OUTPUTS_DIR / "store_night_grid.csv", index=False)
    results["sensitivity"].to_csv(OUTPUTS_DIR / "sensitivity_analysis.csv", index=False)
    logger.info("CSVs saved to outputs/")

    # ── Charts ────────────────────────────────────────────────────────────────
    night_wf = build_period_waterfall(oe, "Night")
    day_wf   = build_period_waterfall(oe, "Day")
    chart_waterfall(results["waterfall"], night_wf, day_wf)
    chart_cm_by_week(results["summary_week"])
    chart_cm_by_hour(results["summary_hour"])
    chart_sensitivity(results["sensitivity"])

    # ── Reconciliation tests ──────────────────────────────────────────────────
    tests = run_reconciliation_tests(results)
    passed = sum(1 for t in tests if t["status"] == "PASS")
    failed = sum(1 for t in tests if t["status"] == "FAIL")
    print(f"\n{'='*60}")
    print(f"RECONCILIATION TESTS: {passed} passed, {failed} failed")
    print(f"{'='*60}")
    for t in tests:
        icon = "OK" if t["status"] == "PASS" else "FAIL"
        print(f"  [{icon}] {t['test']}")
        if t["status"] == "FAIL":
            print(f"       {t['detail']}")

    # ── Print full report ─────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print("WATERFALL — ALL ORDERS SINCE LAUNCH")
    print(f"{'='*60}")
    for _, row in results["waterfall"].iterrows():
        print(f"  {row['step']:<30} INR {row['value']:>15,.0f}")

    print(f"\n{'='*60}")
    print("UNIT ECONOMICS BY PERIOD (since launch)")
    print(f"{'='*60}")
    print(results["summary_period"].to_string(index=False))

    print(f"\n{'='*60}")
    print("UNIT ECONOMICS BY CITY (since launch)")
    print(f"{'='*60}")
    print(results["summary_city"].to_string(index=False))

    print(f"\n{'='*60}")
    print("UNIT ECONOMICS BY HOUR BAND (since launch)")
    print(f"{'='*60}")
    print(results["summary_hour"].to_string(index=False))

    print(f"\n{'='*60}")
    print("BREAK-EVEN ANALYSIS")
    print(f"{'='*60}")
    for k, v in results["breakeven"].items():
        print(f"  {k:<50} {v}")

    print(f"\n{'='*60}")
    print("SENSITIVITY ANALYSIS — Night Store Cost vs Volume")
    print(f"{'='*60}")
    print(results["sensitivity"].to_string(index=False))

    # ── Save summary JSON ─────────────────────────────────────────────────────
    summary_json = {
        "waterfall":  results["waterfall"].to_dict(orient="records"),
        "by_period":  results["summary_period"].to_dict(orient="records"),
        "breakeven":  results["breakeven"],
        "sensitivity": results["sensitivity"].to_dict(orient="records"),
        "reconciliation_tests": tests,
    }
    with open(OUTPUTS_DIR / "unit_economics_report.json", "w") as f:
        json.dump(summary_json, f, indent=2, default=str)
    logger.info("Report JSON saved")


if __name__ == "__main__":
    main()
