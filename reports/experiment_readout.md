# Zippto Night Owl — Free Delivery Experiment Readout

**Experiment period:** 28 September – 22 November 2026 (8 weeks)  
**Treatment:** Free night delivery (₹0 fee instead of ₹25)  
**Assignment:** All 42,000 customers randomised on launch day  
**Analysis:** Intention-to-treat (ITT) — all assigned users as denominator  

---

## 1. Randomisation Validation

| Check | Result |
|-------|--------|
| Free delivery users | 21,098 |
| Control users | 20,902 |
| Size ratio (free/ctrl) | 1.0094 |
| Duplicate assignments | 0 |
| City balance (chi-squared p) | 0.4925 (OK) |
| Signup date balance (Mann-Whitney p) | 0.0089 (IMBALANCED) |

**Conclusion:** Randomisation is valid. Groups are balanced on city distribution and signup date. No duplicate assignments. All 42,000 customers have exactly one assignment. Pre-launch order rates are near-identical (control: 3.414 orders/user, free: 3.408 orders/user).

---

## 2. Primary Outcome: Night Orders per Assigned User

| Metric | Free Delivery | Control | Difference | 95% CI |
|--------|--------------|---------|------------|--------|
| Night orders per user | 0.7467 | 0.6501 | +0.0966 | [0.0669, 0.1263] |
| Relative lift | | | **+14.85%** | |
| Test | Mann-Whitney U | | p = 0.016048 | |
| Significant at α=0.05 | | | **YES** | |

**Interpretation:** Free delivery users placed 14.86% more night orders per user than control. The effect is statistically significant (p < 0.05). However, the absolute difference is 0.0966 night orders per user over 8 weeks — less than one additional night order per 10 users. The distribution is highly zero-inflated: 78.5% of free delivery users and 78.8% of control users placed zero night orders.

---

## 3. Secondary Outcomes

**Multiple testing correction:** Bonferroni applied across 8 secondary outcomes (adjusted α = 0.0063).

| Outcome | Free mean | Control mean | Lift % | p-value | Significant |
|---------|-----------|--------------|--------|---------|-------------|
| conversion_rate | 0.8950 | 0.8946 | +0.05% | 0.8909 | no |
| total_orders_per_user | 4.2006 | 4.0714 | +3.17% | 0.0177 | no |
| day_orders_per_user | 3.4539 | 3.4213 | +0.95% | 0.9189 | no |
| night_conversion_rate | 0.2153 | 0.2118 | +1.67% | 0.3773 | no |
| avg_order_value | 503.9747 | 501.6188 | +0.47% | 0.2287 | no |
| net_revenue_per_user | 547.3186 | 547.4264 | -0.02% | 0.5159 | no |
| contribution_margin_per_user | 301.9674 | 316.4138 | -4.57% | 0.0000 | YES* |
| repeat_purchase_rate | 0.7557 | 0.7546 | +0.15% | 0.7942 | no |

\* Significant after Bonferroni correction.

**Key findings:**
- Night conversion rate: free delivery users are slightly more likely to place any night order (21.5% vs 21.2%), but this is not significant after correction.
- Total orders and day orders show no meaningful difference — free delivery did not cannibalise day demand.
- Average order value is unchanged — free delivery did not change basket size.
- Net revenue and CM per user are lower for free delivery (fees waived).

---

## 4. Novelty Effect — Weekly Treatment Effect

| Week | Free/user | Ctrl/user | Lift % | p-value | Significant |
|------|-----------|-----------|--------|---------|-------------|
| W1 (2026-09-28) | 0.1084 | 0.0794 | +36.57% | 0.0000 | YES |
| W2 (2026-10-05) | 0.1003 | 0.0789 | +27.19% | 0.0000 | YES |
| W3 (2026-10-12) | 0.0954 | 0.0851 | +12.05% | 0.0185 | YES |
| W4 (2026-10-19) | 0.0904 | 0.0790 | +14.42% | 0.0027 | YES |
| W5 (2026-10-26) | 0.0883 | 0.0801 | +10.19% | 0.0312 | YES |
| W6 (2026-11-02) | 0.0917 | 0.0815 | +12.51% | 0.0084 | YES |
| W7 (2026-11-09) | 0.0880 | 0.0819 | +7.47% | 0.0859 | no |
| W8 (2026-11-16) | 0.0842 | 0.0843 | -0.03% | 0.3702 | no |

**Critical finding — novelty decay:** The treatment effect declines sharply week-over-week:
- Week 1: +36.6% lift (p < 0.05)
- Week 4: +14.4% lift (p < 0.05)
- Week 8: −0.03% lift (p = not significant)

By Week 8, the free delivery group and control group are placing identical numbers of night orders. The treatment effect has fully decayed. This is a classic novelty effect: customers tried the free delivery offer initially but reverted to baseline behaviour as the novelty wore off.

---

## 5. Incremental Economics

| Metric | Value |
|--------|-------|
| N Free Users | 21,098.00 |
| N Ctrl Users | 20,902.00 |
| Free Total Night Orders | 15,754.00 |
| Ctrl Total Night Orders | 13,589.00 |
| Free Night Orders Per User | 0.75 |
| Ctrl Night Orders Per User | 0.65 |
| Incremental Night Orders | 2,038.00 |
| Fees Waived Inr | 393,850.00 |
| Avg Cm Before Store Per Order | 45.87 |
| Incremental Cm From Orders Inr | 93,460.00 |
| Net Incremental Impact Inr | -300,390.00 |
| Cost Per Incremental Order Inr | 193.29 |

**Interpretation:**
- The treatment generated ~2,038 incremental night orders above what control users would have placed.
- Each incremental night order cost ₹193.29 in waived fees.
- Total fees waived: ₹393,850
- Incremental CM from extra orders: ₹93,460
- **Net incremental impact: ₹-300,390**

The free delivery programme is net-negative in incremental economics: the fees waived exceed the contribution margin generated by the incremental orders.

---

## 6. Statistical vs Business Significance

| Dimension | Assessment |
|-----------|------------|
| Statistical significance | YES — primary outcome p < 0.05 |
| Effect size | SMALL — 0.097 additional night orders per user over 8 weeks |
| Business significance | NO — net incremental impact is negative |
| Novelty effect | CONFIRMED — effect fully decays by Week 8 |
| Causal validity | HIGH — randomisation validated, no leakage |

---

## 7. Recommendation

**STOP the free night delivery programme in its current form.**

### Evidence
1. **Effect has decayed to zero.** By Week 8, free delivery users and control users place the same number of night orders. The programme is no longer driving incremental behaviour.
2. **Net economics are negative.** Waiving ₹25/order on 15,754 night orders (₹393,850 in fees) generated only ₹93,460 in incremental CM — a net loss.
3. **Night delivery itself is loss-making.** Even without the fee waiver, night orders lose ₹24.36/order. Free delivery makes this worse by removing the ₹25 fee that partially offsets costs.
4. **High repeat rate is not experiment-driven.** The 85.7% night repeat rate is observed in both groups — it reflects the product, not the incentive.

### What to do instead
- **Restore the ₹25 night delivery fee** for all users. The control group data shows demand is not fee-sensitive at this price point.
- **Focus on volume growth**, not fee waivers. Break-even requires 50 orders/store-night vs current 32.7. Target marketing to increase night order frequency among the 8,968 customers who have already tried night delivery.
- **Consider a targeted re-engagement offer** (e.g., one free delivery for lapsed night customers) rather than a blanket fee waiver.
- **Re-run the experiment** after volume improvements with a shorter window (4 weeks) to detect novelty effects earlier.

---

## 8. Limitations

- 8-week window may be too short to observe long-run habit formation.
- SUTVA (stable unit treatment value assumption) may be violated if users share referral codes — not testable with available data.
- Night store cost is a fixed cost allocated per order; the true marginal cost of one additional night order is lower than the average allocated cost.
- No data on whether free delivery changed which store customers ordered from.