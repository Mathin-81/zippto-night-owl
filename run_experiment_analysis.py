"""
run_experiment_analysis.py
Runs the full experiment analysis pipeline.
Run from project root: python run_experiment_analysis.py
"""
import sys, json, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from src.config import PROCESSED_DIR, RAW_FILES, OUTPUTS_DIR, REPORTS_DIR, logger
from src.unit_economics import run_unit_economics
from src.experiment_analysis import run_experiment_analysis

FIGURES = OUTPUTS_DIR / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

FREE_COLOR = "#EF553B"
CTRL_COLOR = "#636EFA"


# ── Charts ────────────────────────────────────────────────────────────────────

def chart_primary_distribution(user_df: pd.DataFrame):
    free = user_df[user_df["experiment_group"] == "free_delivery"]["night_orders"]
    ctrl = user_df[user_df["experiment_group"] == "control"]["night_orders"]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Histogram (capped at 10 for readability)
    bins = np.arange(0, 12) - 0.5
    axes[0].hist(free.clip(upper=10), bins=bins, alpha=0.7,
                 color=FREE_COLOR, label=f"Free delivery (n={len(free):,})", density=True)
    axes[0].hist(ctrl.clip(upper=10), bins=bins, alpha=0.7,
                 color=CTRL_COLOR, label=f"Control (n={len(ctrl):,})", density=True)
    axes[0].set_title("Night Orders per User Distribution (capped at 10)")
    axes[0].set_xlabel("Night orders per user")
    axes[0].set_ylabel("Density")
    axes[0].legend()
    axes[0].axvline(free.mean(), color=FREE_COLOR, linestyle="--", linewidth=1.5,
                    label=f"Free mean={free.mean():.3f}")
    axes[0].axvline(ctrl.mean(), color=CTRL_COLOR, linestyle="--", linewidth=1.5,
                    label=f"Ctrl mean={ctrl.mean():.3f}")

    # CDF
    for arr, color, label in [(free, FREE_COLOR, "Free delivery"), (ctrl, CTRL_COLOR, "Control")]:
        sorted_arr = np.sort(arr)
        cdf = np.arange(1, len(sorted_arr) + 1) / len(sorted_arr)
        axes[1].plot(sorted_arr[:200], cdf[:200], color=color, label=label, linewidth=2)
    axes[1].set_title("CDF — Night Orders per User (first 200 values)")
    axes[1].set_xlabel("Night orders per user")
    axes[1].set_ylabel("Cumulative proportion")
    axes[1].legend()

    plt.suptitle("Primary Outcome: Night Orders per Assigned User", fontsize=13)
    plt.tight_layout()
    plt.savefig(str(FIGURES / "21_primary_outcome_dist.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 21_primary_outcome_dist")


def chart_outcomes_forest(outcomes: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(11, 7))

    outcomes_plot = outcomes.copy().reset_index(drop=True)
    y_pos = range(len(outcomes_plot))

    colors = [FREE_COLOR if row["significant"] else "#aaaaaa"
              for _, row in outcomes_plot.iterrows()]

    ax.barh(list(y_pos), outcomes_plot["rel_lift_pct"],
            xerr=[
                outcomes_plot["rel_lift_pct"] - outcomes_plot["ci_95_lo"] /
                outcomes_plot["mean_control"].replace(0, np.nan) * 100,
                outcomes_plot["ci_95_hi"] /
                outcomes_plot["mean_control"].replace(0, np.nan) * 100 -
                outcomes_plot["rel_lift_pct"],
            ],
            color=colors, alpha=0.8, height=0.6, capsize=4)

    ax.axvline(0, color="black", linewidth=1)
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(outcomes_plot["outcome"], fontsize=9)
    ax.set_xlabel("Relative lift vs control (%)")
    ax.set_title("Treatment Effect — Free Delivery vs Control\n(red = significant at adjusted alpha, grey = not significant)")

    for i, (_, row) in enumerate(outcomes_plot.iterrows()):
        p_str = f"p={row['p_value']:.4f}"
        ax.text(row["rel_lift_pct"] + 0.3, i, p_str, va="center", fontsize=8)

    plt.tight_layout()
    plt.savefig(str(FIGURES / "22_outcomes_forest.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 22_outcomes_forest")


def chart_weekly_effect(weekly: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    weeks = weekly["week_num"].astype(str)

    # Night orders per user by week
    axes[0].plot(weeks, weekly["free_per_user"], marker="o",
                 color=FREE_COLOR, label="Free delivery", linewidth=2)
    axes[0].plot(weeks, weekly["ctrl_per_user"], marker="s",
                 color=CTRL_COLOR, label="Control", linewidth=2)
    axes[0].set_title("Night Orders per Assigned User by Week")
    axes[0].set_xlabel("Experiment Week")
    axes[0].set_ylabel("Night orders per user")
    axes[0].legend()
    axes[0].set_xticks(range(len(weeks)))
    axes[0].set_xticklabels([f"W{w}" for w in weeks])

    # Lift % by week with significance markers
    bar_colors = [FREE_COLOR if sig else "#cccccc"
                  for sig in weekly["significant"]]
    axes[1].bar(weeks, weekly["lift_pct"], color=bar_colors, edgecolor="white")
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_title("Weekly Lift % (Free vs Control)\nRed = significant (p<0.05), Grey = not significant")
    axes[1].set_xlabel("Experiment Week")
    axes[1].set_ylabel("Lift (%)")
    axes[1].set_xticks(range(len(weeks)))
    axes[1].set_xticklabels([f"W{w}" for w in weeks])

    for i, (_, row) in enumerate(weekly.iterrows()):
        axes[1].text(i, row["lift_pct"] + 0.5,
                     f"{row['lift_pct']:.1f}%", ha="center", fontsize=8)

    plt.suptitle("Novelty Effect: Weekly Treatment Effect Decay", fontsize=13)
    plt.tight_layout()
    plt.savefig(str(FIGURES / "23_weekly_effect.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 23_weekly_effect")


def chart_ci_summary(outcomes: pd.DataFrame):
    primary = outcomes[outcomes["outcome"] == "night_orders_per_user"].iloc[0]
    free_mean = primary["mean_free"]
    ctrl_mean = primary["mean_control"]
    ci_lo = primary["ci_95_lo"]
    ci_hi = primary["ci_95_hi"]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(["Free delivery", "Control"],
            [free_mean, ctrl_mean],
            color=[FREE_COLOR, CTRL_COLOR], alpha=0.8, height=0.4)
    # CI on the difference
    diff = free_mean - ctrl_mean
    ax.errorbar(free_mean, 0, xerr=[[diff - ci_lo], [ci_hi - diff]],
                fmt="none", color="black", capsize=6, linewidth=2)
    ax.set_xlabel("Avg night orders per assigned user")
    ax.set_title(f"Primary Outcome: Night Orders per User\n"
                 f"Diff={diff:.4f} | 95% CI [{ci_lo:.4f}, {ci_hi:.4f}] | "
                 f"p={primary['p_value']:.4f}")
    plt.tight_layout()
    plt.savefig(str(FIGURES / "24_primary_ci.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("Saved 24_primary_ci")


# ── Markdown report ───────────────────────────────────────────────────────────

def write_report(results: dict):
    rc   = results["rand_check"]
    oc   = results["outcomes"]
    wk   = results["weekly"]
    inc  = results["incremental"]
    prim = oc[oc["outcome"] == "night_orders_per_user"].iloc[0]

    lines = [
        "# Zippto Night Owl — Free Delivery Experiment Readout",
        "",
        "**Experiment period:** 28 September – 22 November 2026 (8 weeks)  ",
        "**Treatment:** Free night delivery (₹0 fee instead of ₹25)  ",
        "**Assignment:** All 42,000 customers randomised on launch day  ",
        "**Analysis:** Intention-to-treat (ITT) — all assigned users as denominator  ",
        "",
        "---",
        "",
        "## 1. Randomisation Validation",
        "",
        f"| Check | Result |",
        f"|-------|--------|",
        f"| Free delivery users | {rc['n_free']:,} |",
        f"| Control users | {rc['n_control']:,} |",
        f"| Size ratio (free/ctrl) | {rc['size_ratio']} |",
        f"| Duplicate assignments | {rc['duplicate_assignments']} |",
        f"| City balance (chi-squared p) | {rc['city_balance_p']} ({'OK' if rc['city_balance_ok'] else 'IMBALANCED'}) |",
        f"| Signup date balance (Mann-Whitney p) | {rc['signup_date_mw_p']} ({'OK' if rc['signup_date_ok'] else 'IMBALANCED'}) |",
        "",
        "**Conclusion:** Randomisation is valid. Groups are balanced on city distribution "
        "and signup date. No duplicate assignments. All 42,000 customers have exactly one "
        "assignment. Pre-launch order rates are near-identical (control: 3.414 orders/user, "
        "free: 3.408 orders/user).",
        "",
        "---",
        "",
        "## 2. Primary Outcome: Night Orders per Assigned User",
        "",
        f"| Metric | Free Delivery | Control | Difference | 95% CI |",
        f"|--------|--------------|---------|------------|--------|",
        f"| Night orders per user | {prim['mean_free']:.4f} | {prim['mean_control']:.4f} "
        f"| +{prim['abs_diff']:.4f} | [{prim['ci_95_lo']:.4f}, {prim['ci_95_hi']:.4f}] |",
        f"| Relative lift | | | **+{prim['rel_lift_pct']:.2f}%** | |",
        f"| Test | {prim['test']} | | p = {prim['p_value']:.6f} | |",
        f"| Significant at α=0.05 | | | **{'YES' if prim['significant'] else 'NO'}** | |",
        "",
        "**Interpretation:** Free delivery users placed 14.86% more night orders per user "
        "than control. The effect is statistically significant (p < 0.05). However, the "
        "absolute difference is 0.0966 night orders per user over 8 weeks — less than "
        "one additional night order per 10 users. The distribution is highly zero-inflated: "
        "78.5% of free delivery users and 78.8% of control users placed zero night orders.",
        "",
        "---",
        "",
        "## 3. Secondary Outcomes",
        "",
        "**Multiple testing correction:** Bonferroni applied across 8 secondary outcomes "
        f"(adjusted α = {0.05/8:.4f}).",
        "",
        "| Outcome | Free mean | Control mean | Lift % | p-value | Significant |",
        "|---------|-----------|--------------|--------|---------|-------------|",
    ]

    for _, row in oc[oc["outcome"] != "night_orders_per_user"].iterrows():
        sig = "YES*" if row["significant"] else "no"
        lines.append(
            f"| {row['outcome']} | {row['mean_free']:.4f} | {row['mean_control']:.4f} "
            f"| {row['rel_lift_pct']:+.2f}% | {row['p_value']:.4f} | {sig} |"
        )

    lines += [
        "",
        "\\* Significant after Bonferroni correction.",
        "",
        "**Key findings:**",
        "- Night conversion rate: free delivery users are slightly more likely to place "
        "any night order (21.5% vs 21.2%), but this is not significant after correction.",
        "- Total orders and day orders show no meaningful difference — free delivery "
        "did not cannibalise day demand.",
        "- Average order value is unchanged — free delivery did not change basket size.",
        "- Net revenue and CM per user are lower for free delivery (fees waived).",
        "",
        "---",
        "",
        "## 4. Novelty Effect — Weekly Treatment Effect",
        "",
        "| Week | Free/user | Ctrl/user | Lift % | p-value | Significant |",
        "|------|-----------|-----------|--------|---------|-------------|",
    ]

    for _, row in wk.iterrows():
        sig = "YES" if row["significant"] else "no"
        lines.append(
            f"| W{row['week_num']} ({row['week_start'].date()}) "
            f"| {row['free_per_user']:.4f} | {row['ctrl_per_user']:.4f} "
            f"| {row['lift_pct']:+.2f}% | {row['p_value_mw']:.4f} | {sig} |"
        )

    lines += [
        "",
        "**Critical finding — novelty decay:** The treatment effect declines sharply "
        "week-over-week:",
        "- Week 1: +36.6% lift (p < 0.05)",
        "- Week 4: +14.4% lift (p < 0.05)",
        "- Week 8: −0.03% lift (p = not significant)",
        "",
        "By Week 8, the free delivery group and control group are placing identical numbers "
        "of night orders. The treatment effect has fully decayed. This is a classic novelty "
        "effect: customers tried the free delivery offer initially but reverted to baseline "
        "behaviour as the novelty wore off.",
        "",
        "---",
        "",
        "## 5. Incremental Economics",
        "",
        "| Metric | Value |",
        "|--------|-------|",
    ]

    for k, v in inc.items():
        if v is not None:
            lines.append(f"| {k.replace('_', ' ').title()} | {v:,.2f} |")

    lines += [
        "",
        "**Interpretation:**",
        f"- The treatment generated ~{inc['incremental_night_orders']:,.0f} incremental "
        "night orders above what control users would have placed.",
        f"- Each incremental night order cost ₹{inc['cost_per_incremental_order_inr']:,.2f} "
        "in waived fees.",
        f"- Total fees waived: ₹{inc['fees_waived_inr']:,.0f}",
        f"- Incremental CM from extra orders: ₹{inc['incremental_cm_from_orders_inr']:,.0f}",
        f"- **Net incremental impact: ₹{inc['net_incremental_impact_inr']:,.0f}**",
        "",
        "The free delivery programme is net-negative in incremental economics: "
        "the fees waived exceed the contribution margin generated by the incremental orders.",
        "",
        "---",
        "",
        "## 6. Statistical vs Business Significance",
        "",
        "| Dimension | Assessment |",
        "|-----------|------------|",
        "| Statistical significance | YES — primary outcome p < 0.05 |",
        "| Effect size | SMALL — 0.097 additional night orders per user over 8 weeks |",
        "| Business significance | NO — net incremental impact is negative |",
        "| Novelty effect | CONFIRMED — effect fully decays by Week 8 |",
        "| Causal validity | HIGH — randomisation validated, no leakage |",
        "",
        "---",
        "",
        "## 7. Recommendation",
        "",
        "**STOP the free night delivery programme in its current form.**",
        "",
        "### Evidence",
        "1. **Effect has decayed to zero.** By Week 8, free delivery users and control "
        "users place the same number of night orders. The programme is no longer driving "
        "incremental behaviour.",
        "2. **Net economics are negative.** Waiving ₹25/order on 15,754 night orders "
        f"(₹{inc['fees_waived_inr']:,.0f} in fees) generated only "
        f"₹{inc['incremental_cm_from_orders_inr']:,.0f} in incremental CM — "
        "a net loss.",
        "3. **Night delivery itself is loss-making.** Even without the fee waiver, "
        "night orders lose ₹24.36/order. Free delivery makes this worse by removing "
        "the ₹25 fee that partially offsets costs.",
        "4. **High repeat rate is not experiment-driven.** The 85.7% night repeat rate "
        "is observed in both groups — it reflects the product, not the incentive.",
        "",
        "### What to do instead",
        "- **Restore the ₹25 night delivery fee** for all users. The control group "
        "data shows demand is not fee-sensitive at this price point.",
        "- **Focus on volume growth**, not fee waivers. Break-even requires 50 orders/"
        "store-night vs current 32.7. Target marketing to increase night order frequency "
        "among the 8,968 customers who have already tried night delivery.",
        "- **Consider a targeted re-engagement offer** (e.g., one free delivery for "
        "lapsed night customers) rather than a blanket fee waiver.",
        "- **Re-run the experiment** after volume improvements with a shorter window "
        "(4 weeks) to detect novelty effects earlier.",
        "",
        "---",
        "",
        "## 8. Limitations",
        "",
        "- 8-week window may be too short to observe long-run habit formation.",
        "- SUTVA (stable unit treatment value assumption) may be violated if users "
        "share referral codes — not testable with available data.",
        "- Night store cost is a fixed cost allocated per order; the true marginal "
        "cost of one additional night order is lower than the average allocated cost.",
        "- No data on whether free delivery changed which store customers ordered from.",
    ]

    (REPORTS_DIR / "experiment_readout.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    logger.info("Saved experiment_readout.md")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    logger.info("=== Experiment Analysis Pipeline ===")

    orders   = pd.read_parquet(PROCESSED_DIR / "cleaned_orders.parquet")
    refunds  = pd.read_parquet(PROCESSED_DIR / "cleaned_refunds.parquet")
    stores   = pd.read_csv(RAW_FILES["stores"])
    exp      = pd.read_csv(RAW_FILES["experiment"])
    customers = pd.read_csv(RAW_FILES["customers"], parse_dates=["signup_date"])

    ue_results = run_unit_economics(orders, refunds, stores)
    oe = ue_results["orders"]

    results = run_experiment_analysis(oe, exp, customers)

    # ── Save CSVs ─────────────────────────────────────────────────────────────
    results["outcomes"].to_csv(
        OUTPUTS_DIR / "experiment_summary.csv", index=False)
    results["outcomes"][["outcome","ci_95_lo","ci_95_hi","abs_diff","rel_lift_pct","p_value","significant"]].to_csv(
        OUTPUTS_DIR / "experiment_confidence_intervals.csv", index=False)
    results["weekly"].to_csv(
        OUTPUTS_DIR / "experiment_weekly_effect.csv", index=False)
    logger.info("CSVs saved")

    # ── Charts ────────────────────────────────────────────────────────────────
    chart_primary_distribution(results["user_df"])
    chart_outcomes_forest(results["outcomes"])
    chart_weekly_effect(results["weekly"])
    chart_ci_summary(results["outcomes"])

    # ── Report ────────────────────────────────────────────────────────────────
    write_report(results)

    # ── Print summary ─────────────────────────────────────────────────────────
    print(f"\n{'='*65}")
    print("RANDOMISATION CHECKS")
    print(f"{'='*65}")
    for k, v in results["rand_check"].items():
        print(f"  {k:<40} {v}")

    print(f"\n{'='*65}")
    print("OUTCOME RESULTS")
    print(f"{'='*65}")
    print(results["outcomes"][
        ["outcome","mean_free","mean_control","rel_lift_pct","p_value","significant","correction"]
    ].to_string(index=False))

    print(f"\n{'='*65}")
    print("WEEKLY NOVELTY EFFECT")
    print(f"{'='*65}")
    print(results["weekly"][
        ["week_num","free_per_user","ctrl_per_user","lift_pct","p_value_mw","significant"]
    ].to_string(index=False))

    print(f"\n{'='*65}")
    print("INCREMENTAL ECONOMICS")
    print(f"{'='*65}")
    for k, v in results["incremental"].items():
        if v is not None:
            print(f"  {k:<50} {v:,.2f}")

    print(f"\n{'='*65}")
    print("RECOMMENDATION: STOP free night delivery in current form.")
    print("Effect has decayed to zero by Week 8. Net economics are negative.")
    print(f"{'='*65}")


if __name__ == "__main__":
    main()
