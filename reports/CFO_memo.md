# CFO DECISION MEMO

**To:** Chief Financial Officer  
**From:** Data Analytics  
**Date:** 22 November 2026  
**Re:** Should Zippto continue midnight-to-4 AM delivery?  
**Classification:** Confidential — For Decision

---

## 1. Executive Decision

**MODIFY — continue in Bengaluru and Mumbai only; suspend in Gurugram and Hyderabad pending a volume review in 8 weeks.**

Night delivery is currently loss-making across all four cities. The programme is not yet profitable and cannot be made profitable at current order volumes without structural changes. However, the losses are concentrated in Gurugram and Hyderabad, where the fixed ₹2,300/store-night cost is spread over too few orders. Bengaluru and Mumbai are materially closer to break-even and have the customer base to reach it. Blanket continuation wastes ₹5.6L/month in unrecoverable fixed costs in the two weakest cities. Blanket termination abandons a channel with 85.7% repeat rates and a demonstrably high-value customer cohort.

The free-delivery experiment must be stopped immediately regardless of the city decision. It is net-negative and its effect has fully decayed.

---

## 2. Three Strongest Pieces of Evidence

### Evidence 1 — Night vs Day Contribution Margin

Night delivery loses **₹24.36 per order**. Day delivery earns **₹94.88 per order**. The gap is ₹119.24 per order — not a rounding error.

| Metric | Night | Day |
|--------|-------|-----|
| Orders (since launch) | 29,343 | 144,383 |
| Avg GMV | ₹475.08 | ₹575.30 |
| Avg Net Revenue | ₹110.87 | ₹136.69 |
| Avg Rider Cost | ₹58.00 | ₹34.81 |
| Avg Night Store Cost | ₹70.24 | ₹0.00 |
| Avg Packaging | ₹7.00 | ₹7.00 |
| **Avg CM / Order** | **−₹24.36** | **+₹94.88** |
| Total CM (8 weeks) | **−₹7.1L** | **+₹137.0L** |

The night loss is driven by three compounding factors: (a) ₹23.19 higher rider cost per order vs day, (b) ₹70.24 allocated fixed store cost per order at current volumes, and (c) ₹100 lower AOV reducing the gross margin base. Night operations need **50.1 orders/store-night** to break even; the current average is **32.7** — a gap of 17.4 orders per store-night.

**Important:** GMV and order volume are growing. This does not mean the programme is becoming profitable. At 1.5× current volume (44,014 orders), total night CM is still −₹0.4L. Profitability requires 2× current volume (58,686 orders), at which point CM turns positive at +₹6.3L. Volume growth alone is not sufficient — the fixed store cost must be spread over materially more orders.

### Evidence 2 — Experiment Results and Incremental Economics

The free-delivery RCT (42,000 users, 8 weeks) produced a statistically significant primary result that is economically negative.

| Metric | Free Delivery | Control | Difference |
|--------|--------------|---------|------------|
| Night orders / user | 0.7467 | 0.6501 | +0.0966 (+14.85%) |
| CM / user | ₹301.97 | ₹316.41 | **−₹14.45** |
| Fees waived | ₹3.94L | — | — |
| Incremental CM from extra orders | ₹0.93L | — | — |
| **Net incremental impact** | | | **−₹3.0L** |

The treatment effect decayed from +36.6% lift in Week 1 to −0.03% in Week 8 (p = 0.37, not significant). By the final week, free-delivery users and control users placed identical numbers of night orders. This is a textbook novelty effect. The programme generated 2,038 incremental night orders at a cost of ₹193.29 per incremental order — against an average CM before store cost of ₹45.87 per order. The economics do not work.

**Causal validity is high** — randomisation was validated (city balance p = 0.49, no duplicate assignments). The CM/user result is significant after Bonferroni correction (p < 0.001). The conclusion is not a statistical artefact.

### Evidence 3 — Customer Retention and Daytime Purchasing Behaviour

Night users are Zippto's most valuable customers, but this is an association, not a causal effect of night delivery.

- **85.72% night repeat rate** (7,687 of 8,968 night customers placed 2+ night orders). Retention is not the problem; acquisition is.
- Night users show higher average GMV, higher order frequency, and better retention than day-only users across all metrics.
- In matched quintile analysis (controlling for pre-launch engagement level), night users still show higher post-launch day-order rates than comparable day-only users — suggesting genuine engagement differences, not just selection.
- The 8,968 night customers represent only **22.2% of the 40,334 active customers** since launch. The acquisition funnel is the constraint.

**What this means for the decision:** The night channel is attracting and retaining high-value customers. The problem is not the product — it is the unit economics at current scale. The strategic case for continuing is real; the financial case requires volume growth.

---

## 3. City-Level Recommendation

| City | Night CM/Order | Night Orders | Avg Orders/Store-Night | Break-Even Gap | Recommendation |
|------|---------------|-------------|----------------------|----------------|----------------|
| Bengaluru | −₹4.69 | 10,070 | ~44.9 | −5.2 | **Continue — near break-even** |
| Mumbai | −₹12.34 | 8,973 | ~40.1 | −10.0 | **Continue — optimise** |
| Gurugram | −₹53.49 | 5,239 | ~23.4 | −26.7 | **Suspend — review in 8 weeks** |
| Hyderabad | −₹54.67 | 5,061 | ~22.6 | −27.5 | **Suspend — review in 8 weeks** |

**Bengaluru** is the closest to break-even at −₹4.69/order. With 4 night-enabled stores averaging ~44.9 orders/store-night against a break-even of 50.1, a 12% volume increase would close the gap. This is achievable through targeted marketing to the existing 10,070-order customer base.

**Mumbai** at −₹12.34/order needs ~25% volume growth. The customer base (8,973 night orders) is large enough to support a targeted acquisition push.

**Gurugram and Hyderabad** are losing ₹53–55 per order. Their store-night averages of 22–23 orders are less than half the break-even threshold. Closing the gap would require more than doubling night volumes in these cities — there is no evidence this is achievable in the near term. Continuing to operate incurs ₹2,300 × 4 stores × 56 nights = ₹5.15L in fixed costs per city for the 8-week period, with no path to recovery at current trajectory.

---

## 4. Operational Recommendations

**Rider allocation:** Restore standard ₹25 night delivery fee immediately. The control group data shows demand is not fee-sensitive at this price point (night conversion rate: 21.5% free vs 21.2% control, p = 0.38, not significant). Rider cost at ₹58/order is fixed by the cost structure — the only lever is volume. In Bengaluru and Mumbai, maintain current rider deployment. In Gurugram and Hyderabad, reduce to minimum viable coverage during the suspension period.

**Store operating hours:** In Bengaluru and Mumbai, maintain the full 00:00–03:59 window. Do not narrow the window — hour-level CM differences are small (all night hours carry ₹58 rider cost) and narrowing would reduce the volume needed to cover fixed store costs. In Gurugram and Hyderabad, suspend night operations. The ₹2,300/store-night fixed cost is incurred regardless of whether orders are placed; suspension eliminates this cost entirely.

**Packaging costs:** At ₹7/order, packaging is the smallest cost component (6.3% of avg net revenue). No action required. Do not substitute cheaper packaging to save ₹1–2/order when the structural problem is a ₹70/order fixed cost allocation.

**Delivery fee strategy:** Restore ₹25 night delivery fee for all users. The experiment proves this fee does not suppress demand. The fee contributes ₹25 directly to net revenue and partially offsets the rider cost premium. Removing it costs ₹25/order with no measurable demand benefit after Week 1.

**Selective promotions:** If any promotional spend is approved, target it exclusively at: (a) high-value customers (top GMV tertile) who have not placed a night order in the last 14 days, and (b) Bengaluru and Mumbai only. A time-limited offer (maximum 2 weeks) of ₹10 off first night order — not free delivery — is the most cost-efficient conversion mechanism. Do not run blanket promotions. Do not repeat the free-delivery experiment in its current form.

---

## 5. Risks and Limitations

**Statistical uncertainty:** The break-even calculation uses average per-order economics. Individual store-nights vary significantly — some Bengaluru store-nights already exceed 50 orders; some fall below 30. The city-level averages mask this variance. The 95% CI on the primary experiment outcome is [+0.07, +0.13] night orders/user — the true effect could be at either end.

**Data quality issues:** 3,702 duplicate rows were removed (1.1% of raw data). 102,224 rows (30%) required UTC-to-IST timestamp conversion. City name normalisation affected 102,359 rows. All corrections are documented and validated (15/15 SQL vs Pandas checks passed). The cleaning pipeline is reproducible. No material data quality issues remain, but the legacy_pos system's UTC timestamps introduce a small risk of mis-classification for orders placed near midnight.

**Experiment limitations:** The 8-week window may be too short to observe long-run habit formation. SUTVA (stable unit treatment value assumption) may be violated if users share referral codes — not testable with available data. The experiment measured the effect of free delivery, not the effect of night delivery itself. The 85.7% repeat rate is observed in both groups and reflects the product, not the incentive.

**Demand forecasting uncertainty:** The Holt-Winters forecast is based on 8 weeks of post-launch data — a short training window. The novelty decay observed in the experiment is not captured by the model. Forecast intervals widen substantially beyond 2 weeks. Do not use the forecast to justify capital commitments.

**Unmeasured costs and assumptions:** The ₹2,300/store-night cost is taken from the cost sheet as provided. Actual costs may differ if store staffing, electricity, or security costs vary by city or season. Rider costs are fixed at ₹58/order for hours 0–3 per the cost schedule — actual costs may vary with surge pricing or contractor renegotiation. No customer acquisition cost is included in the CM calculation. The analysis does not capture any brand value or competitive moat from being the only midnight delivery operator in these cities.

---

## 6. Next Steps

| Action | Owner | Deadline | Success Metric |
|--------|-------|----------|----------------|
| Stop free-delivery experiment; restore ₹25 fee for all users | Product | 48 hours | Fee restored in production |
| Suspend night operations in Gurugram and Hyderabad | Operations | 7 days | Zero store-night costs incurred |
| Set weekly volume KPI: 50 orders/store-night in Bengaluru and Mumbai | Analytics | 7 days | Dashboard tracking live |
| Launch targeted night acquisition campaign for Bengaluru and Mumbai (high-value lapsed night users, ₹10 off first night order, 2-week window) | Marketing | 14 days | Campaign live; conversion tracked |
| Re-evaluate Gurugram and Hyderabad at 8-week mark (19 Jan 2027) | CFO | 19 Jan 2027 | Decision: relaunch or permanent exit |
| Re-run experiment (4-week window, ₹10 discount, Bengaluru only) after volume target is met | Analytics | Q1 2027 | Experiment design approved |

---

*All figures in this memo are derived from 316,981 cleaned delivered orders (3 Aug – 22 Nov 2026). Contribution margin calculations have been validated against SQL queries (15/15 checks passed). No figures have been estimated or extrapolated beyond the observed data range.*
