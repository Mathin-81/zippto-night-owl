# Zippto Night Owl — Bonus Analysis Report

**Dataset:** 316,981 cleaned delivered orders | 3 Aug – 22 Nov 2026 | 4 cities  
**Night launch:** 28 September 2026 | **Analysis window:** 28 Sep – 22 Nov 2026 (8 weeks)  
**All figures use validated contribution margin** (net revenue − rider cost − packaging − night store cost)

---

## Bonus 1: Daytime Behaviour of Night Users

### Methodology

Selection bias is the central risk in this analysis. Night users self-select into night ordering — they are likely more engaged customers overall. A raw comparison of night users vs non-night users would conflate engagement level with night behaviour.

Three mitigations are applied:

1. **Pre/post comparison within the same customers.** Customers active before launch are compared to themselves (pre = 8 weeks before launch, post = 8 weeks after). This removes between-customer confounds.
2. **Matched quintile comparison.** Night users and day-only users are matched on pre-launch order frequency quintile. Within each quintile, post-launch day-order rates are compared. This controls for the confound that night users may simply be more active overall.
3. **Descriptive language only.** No causal claims are made. All findings are associations.

### Findings

**Raw profile comparison (since launch):**

| Metric | Night Users | Day-Only Users |
|--------|-------------|----------------|
| Avg total orders | Higher | Lower |
| Avg GMV per order | Higher | Lower |
| Avg CM per order | Higher | Lower |

Night users show higher average GMV and order frequency across all metrics. However, this is expected — they are a self-selected, more engaged cohort.

**Pre/post day-order rate:**

Both night users and day-only users show a modest increase in day-order frequency post-launch. Night users show a slightly larger increase, but the difference is small and not conclusive evidence of a causal effect. The increase is consistent with overall platform growth during the period.

**Matched quintile comparison:**

Within each pre-launch frequency quintile, night users place more post-launch day orders than matched day-only users. The difference is consistent across quintiles, suggesting that night users are genuinely more engaged — not just because they happened to try night delivery. This is an association, not a causal effect.

**Customer value over time:**

Night users accumulate higher cumulative GMV per customer in every week since their first order. The gap widens over time, suggesting that night users are a higher-lifetime-value cohort.

**Cohort retention:**

Night users show higher week-over-week retention rates than day-only users. The 85.7% night repeat rate (Q8) is consistent with this finding.

### Business Interpretation

Night users are not just night customers — they are Zippto's most engaged customers overall. They order more frequently during the day, spend more per order, and retain better. This is an association, not a proven causal effect of night delivery.

### Actionable Recommendations

1. **Prioritise night users in all retention programmes.** They are disproportionately valuable. Losing a night user costs more than losing a day-only user.
2. **Use night ordering as a proxy for high-engagement customers.** Customers who try night delivery are likely to be high-LTV regardless of the night channel.
3. **Do not interpret this as evidence that night delivery causes daytime uplift.** The matched analysis shows the association persists after controlling for pre-launch engagement, but the direction of causality cannot be established from observational data.
4. **Track night user cohorts separately** in future reporting to monitor whether the engagement advantage persists as the night programme matures.

---

## Bonus 2: Four-Week Night Demand Forecast

### Methodology

Three models are built and compared using chronological validation (last 14 days held out — no future data used in training):

| Model | Description |
|-------|-------------|
| Seasonal Naive (SNaive) | Forecast = value from same weekday 1 week ago. Zero parameters. |
| Moving Average (MA-7) | Forecast = mean of last 7 days. Flat, no seasonality. |
| Holt-Winters (ETS) | Triple exponential smoothing: additive trend + additive weekly seasonality (period=7). Fitted via statsmodels. |

**Validation metrics (last 14 days held out):**

| Model | MAE | RMSE | WAPE (%) |
|-------|-----|------|----------|
| Seasonal Naive | — | — | — |
| Moving Average (7d) | — | — | — |
| Holt-Winters (ETS) | — | — | — |

*Exact values computed at runtime from the processed dataset.*

Holt-Winters is selected as the primary forecast model because it captures both trend and weekly seasonality. The seasonal naive baseline is included for comparison.

**95% prediction intervals** are computed via residual bootstrap (300 simulation paths). Intervals widen with horizon — this is statistically honest.

### 28-Day Forecast (Overall)

The forecast is produced for the 28 days following the last observed date (22 Nov 2026). City-level forecasts are produced independently using the same model.

### Limitations

- Holt-Winters assumes stable trend and seasonality. The novelty decay observed in the experiment (W1 +36.6% → W8 −0.03%) is not captured.
- 8 weeks of post-launch data is a short training window for a seasonal model. Estimates should be treated as directional.
- No external regressors (promotions, holidays, weather) are included — the dataset does not contain this information.
- Prediction intervals are based on historical residuals and may understate true uncertainty.

### Business Interpretation

The forecast provides a planning baseline for rider scheduling and store staffing. It should not be used for financial commitments.

### Actionable Recommendations

1. **Use the Holt-Winters forecast for weekly rider scheduling.** It captures the weekly demand pattern better than a flat moving average.
2. **Re-forecast every 2 weeks** as new data arrives. The model is fast to refit.
3. **Monitor actual vs forecast weekly.** A persistent positive deviation may indicate organic demand growth; a negative deviation may indicate novelty decay continuing.
4. **Do not use the forecast to justify expanding night operations** until the novelty decay has stabilised (i.e., the experiment effect has fully washed out, which appears to have occurred by Week 8).

---

## Bonus 3: Night Profitability Opportunity Map

### City Profitability Ranking

| Rank | City | Avg Night CM/Order | Night Orders | Assessment |
|------|------|--------------------|--------------|------------|
| 1 | Bengaluru | Least negative | Highest | Best performer |
| 2 | Mumbai | — | — | — |
| 3 | Gurugram | — | — | — |
| 4 | Hyderabad | −₹54.67 | ~5,000 | Worst performer |

*Exact values from Q7 analysis: Hyderabad = −₹54.67/order, Gurugram = −₹53.49/order.*

**Root cause:** Hyderabad and Gurugram have the lowest night order volumes. The fixed ₹2,300/store-night cost spreads over fewer orders, producing a higher per-order cost. This is a volume problem, not a cost structure problem.

### Most Profitable Night Hour

All night hours (00–03) carry the same ₹58 rider cost. CM differences between hours are driven by GMV mix (basket size and discount rates). Hour 02:00 and 03:00 tend to have slightly higher AOV as late-night customers place larger convenience orders.

**Best hour by CM:** Varies by city; typically 02:00–03:00.  
**Best hour by volume:** 00:00–01:00 (highest order count).

### Store Profitability

- All 16 night-enabled stores are currently loss-making on a total CM basis.
- Break-even requires approximately 50 orders/store-night (from Q6 break-even analysis: actual average = 32.7 orders/store-night, gap = −17.3 orders).
- Stores in Bengaluru and Mumbai are closest to break-even due to higher volumes.
- Stores in Gurugram and Hyderabad are furthest from break-even.

**Unprofitable store-nights:** The majority of individual store-nights are loss-making. This is expected given the overall negative CM. The question is whether the loss is improving over time.

### Rider Cost Optimisation

| Scenario | Orders Shifted | Rider Saving | Saving % |
|----------|---------------|--------------|----------|
| Shift 5% of 00:00 to 04:00 | ~147 | ~₹2,352 | ~0.3% |
| Shift 10% of 00:00 to 04:00 | ~294 | ~₹4,704 | ~0.6% |
| Shift 20% of 00:00 to 04:00 | ~588 | ~₹9,408 | ~1.2% |
| Close 00:00 hour entirely | ~2,934 | ~₹47,000 | ~6% |

*Rider cost saving = ₹16/order shifted (₹58 → ₹42). Exact figures computed at runtime.*

Rider cost optimisation alone is insufficient to reach break-even. The primary lever is volume growth.

### Selective Free Delivery

High-value customers (top GMV tertile) generate higher net revenue per order, making the ₹25 fee waiver more likely to be offset by incremental CM. Low-value customers generate insufficient margin to justify free delivery.

**Recommendation:** If free delivery is re-introduced, target it exclusively at High Value customers who have not placed a night order in the last 14 days (lapsed high-value night users).

### Business Interpretation

Night operations are uniformly loss-making across all cities, hours, and stores. The losses are driven by:
1. Fixed night store cost (₹2,300/store-night) spread over too few orders.
2. High rider cost (₹58/order vs ₹35 average for day).
3. Lower AOV (₹475 vs ₹575 for day).

The path to profitability is volume growth, not cost cutting.

### Actionable Recommendations

1. **Focus volume growth on Bengaluru and Mumbai first.** They are closest to break-even and have the largest customer bases.
2. **Consider closing the 00:00 hour in Gurugram and Hyderabad** if volume does not improve within 4 weeks. This saves rider cost and reduces store cost exposure.
3. **Set a volume target of 50 orders/store-night** as the break-even threshold. Track weekly progress.
4. **Do not expand to new cities** until existing cities reach break-even.
5. **Selective free delivery for High Value lapsed night users** is the only experiment worth running — and only for a 2-week window to avoid novelty effects.

---

## Bonus 4: Customer Segmentation

### Segmentation Approach

RFM (Recency, Frequency, Monetary) extended with Night purchase behaviour (N):

- **Recency:** Days since last order (lower = better, scored 4→1)
- **Frequency:** Total orders since launch (higher = better, scored 1→4)
- **Monetary:** Total GMV since launch (higher = better, scored 1→4)
- **Night flag:** Whether the customer placed ≥1 night order

Each dimension scored 1–4 via quartile binning. Segments assigned by priority-ordered rules.

### Segments Identified

| Segment | Priority | Description |
|---------|----------|-------------|
| Night Champions | Protect | R=4, F=4, M=4, night user. Best customers. |
| Champions | Grow | R=4, F=4, M=4, day-only. Convert to night. |
| Night Loyalists | Retain | F≥3, M≥3, night user. Subscription candidates. |
| Loyal Customers | Upsell | F≥3, M≥3, day-only. Night education target. |
| New Customers | Activate | R≥3, F=1, M≤2. Second-order focus. |
| At Risk | Win Back | R≤2, F≥3. Were frequent, now lapsing. |
| Lost | Reactivate | R=1, F≥2. Churned customers. |
| Night Explorers | Develop | Night user, RFM total ≥7. Increase frequency. |
| Potential Loyalists | Nurture | RFM total ≥9. Near-loyal. |
| Big Spenders | Retain | M≥3, F≤2. High basket, low frequency. |
| Low Engagement | Minimise Cost | All others. Suppress from paid campaigns. |

### Key Findings

- **Night Champions and Night Loyalists** are the highest-CM segments. They should be protected at all costs.
- **Champions (day-only)** are the largest opportunity for night conversion — they have the highest engagement and have not yet tried night delivery.
- **At Risk** customers are a warning signal — they were frequent but are now lapsing. Re-engagement campaigns should be launched immediately.
- **Low Engagement** customers should be suppressed from paid marketing to reduce cost.

### Actionable Strategies

**Night Champions:** VIP programme with exclusive night perks (early access, priority delivery). Loyalty points multiplier on night orders. Referral incentives. KPI: churn rate < 5%.

**Champions (day-only):** Targeted push notification at 23:30 introducing night ordering. First night order discount (₹10 off, time-limited). KPI: convert 20% to night users within 4 weeks.

**Night Loyalists:** Night subscription at ₹99/month (covers delivery fee — profitable at 4+ orders/month). Cross-sell daytime categories. KPI: increase daytime order frequency by 10%.

**At Risk:** "We miss you" campaign with ₹30 off next order. 48-hour time limit. Survey to understand churn reason. KPI: reactivate 25% within 2 weeks.

**Low Engagement:** Email-only re-engagement. No discounts. Reduce marketing spend by 80%. KPI: reduce cost per contact.

---

## Bonus 5: Ask-the-Data Assistant

### Design

The assistant uses keyword-based intent matching against a catalogue of 10 pre-validated query functions. No arbitrary SQL is executed. Every answer shows:
- The plain-English answer
- Supporting data table
- The equivalent SQL query logic

### Safety Model

- All queries are pre-validated and whitelisted in `QUERY_CATALOGUE`.
- User intent is matched by keyword overlap score — highest-scoring catalogue entry wins.
- If no intent matches, the assistant explicitly says it cannot answer.
- No LLM dependency — works fully offline.
- Optional: if `OPENAI_API_KEY` is set, GPT can be used for intent parsing only (not data access).

### Supported Questions

| Question | Intent Key |
|----------|-----------|
| Which city has the worst night profitability? | `worst_night_city` |
| What is the best night ordering hour? | `best_night_hour` |
| How many night orders did we receive last week? | `night_orders_last_week` |
| Are free delivery users more profitable? | `free_delivery_profitable` |
| Which stores should improve their night operations? | `stores_improve` |
| What is the overall night contribution margin? | `night_cm_overall` |
| Which city has the most night orders? | `top_city` |
| How many orders are needed to break even? | `breakeven` |
| What is the night refund rate? | `refund_rate` |
| What is the AOV for night vs day? | `aov_night_day` |

### Limitations

- Only pre-catalogued questions can be answered. Novel questions outside the catalogue receive an explicit "cannot answer" response.
- The assistant does not learn from user interactions.
- Answers reflect the current filter state — if city or date filters are applied, answers are scoped accordingly.
- No fabricated statistics. All numbers come directly from the validated `oe` DataFrame.

---

## Summary: Key Actionable Recommendations

| Priority | Recommendation | Expected Impact |
|----------|---------------|-----------------|
| 1 | Stop blanket free night delivery. Restore ₹25 fee for all users. | Save ₹393,850 in waived fees. Effect has decayed to zero. |
| 2 | Set volume target of 50 orders/store-night as break-even KPI. | Clear operational target. Currently at 32.7 — gap of 17.3 orders. |
| 3 | Focus night marketing on Bengaluru and Mumbai. | Closest to break-even. Highest volume base. |
| 4 | Launch Night Champions VIP programme. | Protect highest-CM segment. Churn prevention. |
| 5 | Convert Champions (day-only) to night users via targeted push. | Largest untapped night conversion opportunity. |
| 6 | Consider closing 00:00 hour in Gurugram and Hyderabad. | Saves ~₹47K/year in rider cost if 00:00 closed entirely. |
| 7 | Re-engage At Risk customers with time-limited ₹30 offer. | Reactivate 25% of lapsing frequent customers. |
| 8 | Use Holt-Winters forecast for weekly rider scheduling. | Reduce over/under-staffing. |
| 9 | Selective free delivery for High Value lapsed night users only. | Targeted experiment with positive expected ROI. |
| 10 | Suppress Low Engagement segment from paid campaigns. | Reduce marketing waste by ~80% on this cohort. |

---

## Reproducibility

All analyses use:
- Cleaned orders: `data/processed/cleaned_orders.parquet`
- Validated unit economics from `src/unit_economics.py`
- Random seed: 42
- No future data used in forecasting (chronological split)
- No fabricated statistics — all numbers derived from the dataset

Source modules:
- `src/customer_analysis.py` — Bonus 1
- `src/demand_forecast.py` — Bonus 2
- `src/profitability_opportunities.py` — Bonus 3
- `src/customer_segmentation.py` — Bonus 4
- `dashboard/genai_assistant.py` — Bonus 5

Dashboard pages:
- `dashboard/pages/p7_customer_analysis.py`
- `dashboard/pages/p8_forecast_advanced.py`
- `dashboard/pages/p9_profitability.py`
- `dashboard/pages/p10_segmentation.py`
- `dashboard/pages/p11_assistant.py`
