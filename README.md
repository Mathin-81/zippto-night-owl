# Zippto Night Owl 🦉
### Are Late-Night Grocery Deliveries Making or Losing Money?

An end-to-end data analytics project analysing **~340,000 grocery delivery orders** across 16 weeks to evaluate the financial viability of a midnight-to-4 AM delivery service launched in four Indian cities.

---

## Business Problem

Zippto launched midnight-to-4 AM grocery delivery in Bengaluru, Mumbai, Gurugram, and Hyderabad on **28 September 2026**. Eight weeks later, the CFO needs answers to three questions:

1. Is night delivery profitable — and if not, how far from break-even is it?
2. Did the free-delivery experiment (run simultaneously on half of all users) generate positive ROI?
3. Which cities should continue, which should be suspended, and what needs to happen to reach profitability?

This project delivers reproducible, audited answers to all three questions, plus 12 specific business questions, a statistical experiment evaluation, five bonus analyses, and an interactive executive dashboard.

---

## Project Overview

| Dimension | Detail |
|-----------|--------|
| Dataset | 340,249 raw orders → 316,981 cleaned delivered orders |
| Period | 3 August – 22 November 2026 (16 weeks) |
| Night launch | 28 September 2026 |
| Cities | Bengaluru, Mumbai, Gurugram, Hyderabad |
| Experiment | 42,000 users randomised to free delivery vs ₹25 fee |
| SQL engine | DuckDB (in-memory, no server required) |
| Validation | 215 automated checks — 215/215 passed |
| Dashboard | 11-page interactive Streamlit app |

---

## Business Objectives

1. Audit data quality and document every correction with before/after counts
2. Compare night vs day order economics across all cost components
3. Calculate contribution margin accurately using the defined formula
4. Answer all 12 business questions with reproducible SQL, validated against pandas
5. Evaluate the free-delivery RCT with rigorous statistical methods
6. Build an interactive executive dashboard
7. Produce a CFO decision memo with a clear recommendation
8. Deliver five bonus analyses (customer behaviour, forecasting, profitability mapping, segmentation, analytics assistant)

---

## Technology Stack

| Layer | Tools |
|-------|-------|
| Language | Python 3.11+ |
| Data manipulation | pandas ≥ 2.2, numpy ≥ 1.26 |
| SQL engine | DuckDB ≥ 1.1 |
| Statistical tests | scipy ≥ 1.13, statsmodels ≥ 0.14 |
| Visualisation | Plotly ≥ 5.22 |
| Dashboard | Streamlit ≥ 1.36 |
| Serialisation | pyarrow ≥ 16.0 (Parquet) |
| Testing | pytest |

---

## Project Architecture

```
Zippto-night-owl/
│
├── data/
│   ├── raw/                        ← Original files, never modified
│   │   └── 1797833337810-zippto_night_owl_v1.1/
│   │       ├── orders.csv
│   │       ├── customers.csv
│   │       ├── stores.csv
│   │       ├── riders.csv
│   │       ├── experiment_assignment.csv
│   │       ├── cost_rider_by_hour.csv
│   │       └── cost_sheet.json
│   ├── processed/                  ← Cleaned Parquet outputs (git-ignored)
│   └── quality/                    ← Data quality reports (git-ignored)
│
├── src/                            ← All business logic
│   ├── config.py                   ← Paths, constants, logging
│   ├── data_loader.py              ← Raw file readers
│   ├── data_quality.py             ← Pre-cleaning audit
│   ├── data_cleaning.py            ← 10-step cleaning pipeline
│   ├── unit_economics.py           ← Contribution margin engine
│   ├── experiment_analysis.py      ← RCT statistical analysis
│   ├── customer_analysis.py        ← Bonus 1: night user behaviour
│   ├── demand_forecast.py          ← Bonus 2: Holt-Winters forecast
│   ├── profitability_opportunities.py  ← Bonus 3: opportunity map
│   └── customer_segmentation.py   ← Bonus 4: RFM + night segmentation
│
├── sql/
│   └── questions/                  ← One .sql file per business question
│       ├── q01_total_delivered_orders.sql
│       ├── q02_net_gmv_by_city.sql
│       └── ... (q03 – q12)
│
├── dashboard/
│   ├── app.py                      ← Entry point: streamlit run dashboard/app.py
│   ├── data.py                     ← Cached data loading + filter helpers
│   ├── ui.py                       ← Shared colours, KPI cards, Plotly theme
│   └── pages/
│       ├── p1_overview.py          ← Executive overview
│       ├── p2_night_vs_day.py      ← Night vs day deep-dive
│       ├── p3_unit_economics.py    ← Margin waterfall + break-even
│       ├── p4_customers.py         ← Cohort retention heatmap
│       ├── p5_experiment.py        ← RCT results + forest plot
│       ├── p6_forecast.py          ← 4-week demand forecast
│       ├── p7_customer_analysis.py ← Night user behaviour (Bonus 1)
│       ├── p8_forecast_advanced.py ← Advanced forecast (Bonus 2)
│       ├── p9_profitability.py     ← Opportunity map (Bonus 3)
│       ├── p10_segmentation.py     ← RFM segmentation (Bonus 4)
│       └── p11_assistant.py        ← Analytics assistant (Bonus 5)
│
├── reports/
│   ├── CFO_memo.md                 ← Executive decision memo
│   ├── CFO_memo.html               ← HTML version
│   ├── final_analysis_report.md    ← Full technical report
│   ├── final_analysis_report.html  ← HTML version
│   ├── 12_business_questions.md    ← All 12 Q&A with SQL
│   ├── experiment_readout.md       ← RCT statistical readout
│   ├── bonus_analysis.md           ← Five bonus analyses
│   └── AI_usage_and_validation.md  ← AI assistance log
│
├── outputs/                        ← Charts, tables, JSON exports (git-ignored)
├── tests/
│   └── test_cleaning.py            ← 20 pytest unit tests
│
├── run_cleaning.py                 ← Step 1: clean raw data
├── run_unit_economics.py           ← Step 2: calculate margins
├── run_12_questions.py             ← Step 3: answer business questions
├── run_experiment_analysis.py      ← Step 4: run RCT analysis
├── generate_pdf_report.py          ← Generate HTML reports
├── requirements.txt
└── README.md
```

---

## Dataset Description

| File | Rows | Description |
|------|------|-------------|
| `orders.csv` | 340,249 | All orders with status, GMV, discounts, delivery times, timestamps |
| `customers.csv` | 42,000 | Customer dimension with city and signup date |
| `stores.csv` | 28 | Store dimension — 16 are night-enabled |
| `riders.csv` | 240 | Rider dimension (60 per city) |
| `experiment_assignment.csv` | 42,000 | RCT group assignment (free_delivery / control) |
| `cost_rider_by_hour.csv` | 24 | Rider cost per order by hour of day |
| `cost_sheet.json` | — | Gross margin 22%, packaging ₹7, night store cost ₹2,300/store-night |

**Key definitions:**

| Term | Definition |
|------|-----------|
| Night order | Placed between 00:00 and 03:59 IST |
| Since launch | On or after 28 September 2026 00:00 IST |
| Net GMV | GMV − discount − refund amount |
| Net revenue | 22% × net GMV + delivery fee |
| Night store cost | ₹2,300 ÷ orders at that store on that calendar night |
| Contribution margin | Net revenue − rider cost − packaging (₹7) − night store cost |

---

## Data Cleaning Methodology

The pipeline in `src/data_cleaning.py` applies 10 steps in a fixed order. Raw files are **never modified**.

| Step | Action | Rows Affected |
|------|--------|--------------|
| 1 | Normalise city spellings (9 variants → 4 canonical names) | 102,359 |
| 2 | Parse timestamps → `created_at_ist`; convert UTC rows (+5:30) | 102,224 UTC rows |
| 3 | Remove exact full-row duplicates | 1,133 removed |
| 4 | Remove cross-system duplicates (app + legacy_pos same order; keep app row) | 2,569 removed |
| 5 | Separate REFUNDED rows → `cleaned_refunds.parquet` | 10,005 separated |
| 6 | Separate CANCELLED rows → archived | 8,691 separated |
| 7 | Remove test orders (`is_test = TRUE`) | 870 removed |
| 8 | Cap discount at GMV (floor net GMV at 0) | 0 rows affected |
| 9 | Fill null `promo_code` with empty string | — |
| 10 | Derive `is_night` (hours 0–3) and `is_since_launch` flags | — |

**Final cleaned delivered orders: 316,981**

Row arithmetic verification: 340,249 = 316,981 + 10,005 + 8,691 + 1,133 + 2,569 + 870 ✓

All cleaning steps are logged. The audit dict is written to `data/quality/data_quality_summary.json`.

---

## Unit Economics Methodology

Implemented in `src/unit_economics.py`. All formulas sourced from `cost_sheet.json` and `questions.md`.

```
net_gmv      = gmv − discount − refund_abs
net_revenue  = 0.22 × net_gmv + delivery_fee
rider_cost   = cost_rider_by_hour[hour_of_order]   (₹58 for hours 0–3)
packaging    = ₹7.00 per order
night_store  = ₹2,300 ÷ orders_at_that_store_that_night
               (night-enabled stores only, hours 00:00–03:59, since launch)
               = ₹0 for day orders and non-night-enabled stores

contribution_margin = net_revenue − rider_cost − packaging − night_store
```

**Store-night grid:** A complete 16 stores × 56 nights = 896-row grid is built for every calendar night since launch, including zero-order nights. The ₹2,300 fixed cost is incurred regardless of order volume.

**Documented allocation assumptions:**
- A1: Night store cost applies only to night orders (00:00–03:59) at night-enabled stores since launch
- A2: Cost is incurred on every calendar night since launch, including zero-order nights
- A3: Refunds are partial; rider cost and packaging are not reversed on refunded orders (costs already incurred)
- A4: Day orders at night-enabled stores do not incur night store cost

---

## 12 Business Questions and Key Findings

All answers validated: SQL (DuckDB) vs Python (pandas) — **15/15 checks passed**.

| # | Question | Answer |
|---|----------|--------|
| Q1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| Q2 | Net GMV by city since launch, ranked | **Bengaluru ₹3.14Cr · Mumbai ₹2.86Cr · Gurugram ₹1.67Cr · Hyderabad ₹1.65Cr** |
| Q3 | Night order share since launch | **16.89%** (29,343 of 173,726) |
| Q4 | Average GMV — night vs day | **Night ₹475.08 · Day ₹575.30** (night is ₹100 lower) |
| Q5 | On-time delivery % — night vs day | **Night 80.31% · Day 66.58%** (night is 13.7 pp better — zero traffic) |
| Q6 | Contribution margin per order — night vs day | **Night −₹24.36 · Day +₹94.88** |
| Q7 | City with most negative night CM | **Hyderabad −₹54.67/order** (low volume spreads fixed cost over fewer orders) |
| Q8 | Night repeat rate | **85.72%** (7,687 of 8,968 night customers placed 2+ night orders) |
| Q9 | Refund rate — night vs day | **Night 2.72% · Day 1.81%** (night is 50% higher) |
| Q10 | Duplicate rows removed | **3,702** (1,133 exact full-row + 2,569 cross-system app/legacy_pos) |
| Q11 | Raw rows with UTC timestamps | **102,224** (30.0% — all from legacy_pos system) |
| Q12 | Experiment lift (night orders/user) | **Free 0.7467 · Control 0.6501 · +14.86% lift** |

**Key economic finding:** Night delivery loses ₹7.15L total over 8 weeks. Break-even requires **50.1 orders/store-night**; actual average is **32.7** — a gap of 17.4 orders. Profitability requires approximately **2× current volume**.

---

## Experiment Methodology and Findings

### Design

A randomised controlled trial (RCT) launched simultaneously with night delivery on 28 September 2026.

| Parameter | Value |
|-----------|-------|
| Type | Randomised controlled trial |
| Treatment | Night delivery fee waived (₹0 instead of ₹25) |
| Control | Standard ₹25 night delivery fee |
| Assignment | All 42,000 customers randomised on launch day |
| Free delivery group | 21,098 users |
| Control group | 20,902 users |
| Analysis | Intention-to-treat (ITT) — all 42,000 users as denominator |
| Primary outcome | Night orders per assigned user |
| Primary test | Mann-Whitney U (non-parametric; appropriate for zero-inflated data) |
| Multiple testing | Bonferroni correction across 8 secondary outcomes (α = 0.00625) |
| Confidence intervals | Percentile bootstrap (5,000 resamples, seed 42) |

### Randomisation Validation

City balance: χ² p = 0.4925 ✓ | No duplicate assignments ✓ | Pre-launch order rates: 3.408 vs 3.414 ✓

### Primary Outcome

| Metric | Free Delivery | Control | Difference | 95% CI |
|--------|--------------|---------|------------|--------|
| Night orders / user | 0.7467 | 0.6501 | +0.0966 | [+0.067, +0.126] |
| Relative lift | — | — | **+14.86%** | — |
| p-value (Mann-Whitney U) | — | — | **0.016** | — |

Statistically significant. However, 78.5% of free delivery users placed **zero** night orders.

### Novelty Decay

| Week | Lift % | Significant? |
|------|--------|-------------|
| W1 | +36.57% | Yes |
| W4 | +14.42% | Yes |
| W7 | +7.47% | No |
| **W8** | **−0.03%** | **No (p = 0.370)** |

By Week 8, the two groups are statistically indistinguishable. The treatment effect fully decayed.

### Incremental Economics

| Metric | Value |
|--------|-------|
| Incremental night orders generated | 2,038 |
| Fees waived (15,754 × ₹25) | ₹3,93,850 |
| Incremental CM from extra orders | ₹93,460 |
| **Net incremental impact** | **−₹3,00,390** |
| Cost per incremental order | ₹193.29 |

### Recommendation

**Stop the free-delivery programme immediately.** The effect has decayed to zero, CM per user is significantly worse for the treatment group (−₹14.45/user, p < 0.001 after Bonferroni correction), and the net incremental impact is −₹3.0L. Restore the ₹25 night delivery fee — the control group proves demand is not fee-sensitive at this price point (night conversion: 21.5% free vs 21.2% control, p = 0.38).

---

## Bonus Analyses

### Bonus 1 — Daytime Behaviour of Night Users (`src/customer_analysis.py`)
Night users are Zippto's most engaged customers overall — higher GMV, higher order frequency, better retention. Matched quintile analysis (controlling for pre-launch engagement) confirms the association persists after controlling for selection bias. **Caution:** association, not causation.

### Bonus 2 — Four-Week Night Demand Forecast (`src/demand_forecast.py`)
Three models compared (Seasonal Naive, Moving Average 7d, Holt-Winters ETS). Holt-Winters selected as primary — captures both trend and weekly seasonality. Validated on last 14 days (chronological split, no data leakage). 95% prediction intervals via residual bootstrap (300 paths). City-level forecasts produced independently.

### Bonus 3 — Night Profitability Opportunity Map (`src/profitability_opportunities.py`)
City ranking, hour-level CM analysis, store-level break-even tracking, rider cost optimisation scenarios, and selective free-delivery targeting analysis. Break-even threshold: 50.1 orders/store-night. Bengaluru is closest at ~44.9 orders/store-night.

### Bonus 4 — Customer Segmentation (`src/customer_segmentation.py`)
RFM (Recency, Frequency, Monetary) extended with night purchase behaviour. 11 segments identified via quartile scoring and priority-ordered rules. Key segments: Night Champions (protect), Champions day-only (convert to night), At Risk (win back), Low Engagement (suppress from paid campaigns).

### Bonus 5 — Ask-the-Data Assistant (`dashboard/genai_assistant.py`)
Keyword-based analytics assistant with 10 pre-validated query functions. No arbitrary SQL execution. Works fully offline. Optional GPT integration for intent parsing only (not data access). Every answer shows the underlying query logic and supporting data.

---

## Dashboard

An 11-page interactive executive dashboard built with Streamlit and Plotly.

| Page | Description |
|------|-------------|
| 📊 Executive Overview | Total orders, GMV, AOV, CM/order, night share, repeat rate |
| 🌙 Night vs Day | Hourly demand, GMV, AOV, refund rate, delivery performance, CM |
| 💰 Unit Economics | Margin waterfall, CM by city/hour/store, break-even, sensitivity |
| 👥 Customers | Repeat rate, weekly cohort retention heatmap, frequency distribution |
| 🧪 Experiment | Treatment vs control KPIs, forest plot, weekly novelty decay, incremental economics |
| 🔮 Forecast | 4-week night demand forecast with 95% CI, actual vs forecast |
| 🌙👥 Night User Analysis | Daytime behaviour of night users, matched quintile comparison |
| 📈 Advanced Forecast | Model comparison, city-level forecasts, validation metrics |
| 💡 Profitability Map | City/store/hour opportunity map, rider optimisation scenarios |
| 🎯 Segmentation | RFM + night segments, segment profiles, action recommendations |
| 🤖 Analytics Assistant | Natural language query interface |

**Sidebar filters** (all charts respond to): City · Date range · Period (Night/Day) · Hour band · Store · Experiment group

> **Note:** Dashboard screenshots are not included in this repository as the project uses a synthetic dataset. Run the dashboard locally to view all visualisations.

---

## Installation

### Prerequisites

- Python 3.11 or higher
- pip

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/zippto-night-owl.git
cd zippto-night-owl

# 2. Create and activate a virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

### Verify installation

```bash
python -c "import pandas, numpy, duckdb, scipy, statsmodels, plotly, streamlit; print('All dependencies OK')"
```

---

## How to Execute the Analysis

Run the four pipeline scripts **in order**. Each script is idempotent — safe to re-run.

```bash
# Step 1 — Clean raw data and generate quality reports
#   Outputs: data/processed/cleaned_orders.parquet
#            data/processed/cleaned_refunds.parquet
#            data/quality/data_quality_summary.json
#            data/quality/data_quality_report.csv
python run_cleaning.py

# Step 2 — Calculate unit economics and contribution margins
#   Outputs: outputs/unit_economics_report.json
#            outputs/unit_economics_summary.csv
#            outputs/unit_economics_by_city.csv
#            outputs/unit_economics_by_hour.csv
#            outputs/unit_economics_by_store.csv
#            outputs/store_night_grid.csv
#            outputs/sensitivity_analysis.csv
#            outputs/figures/15_waterfall_all.png (and others)
python run_unit_economics.py

# Step 3 — Answer all 12 business questions (SQL + pandas cross-validation)
#   Outputs: outputs/answers_12_questions.csv
python run_12_questions.py

# Step 4 — Run the free-delivery experiment analysis
#   Outputs: outputs/experiment_summary.csv
#            outputs/experiment_confidence_intervals.csv
#            outputs/experiment_weekly_effect.csv
#            outputs/figures/21_primary_outcome_dist.png (and others)
python run_experiment_analysis.py
```

### Generate HTML reports (optional)

```bash
pip install markdown2
python generate_pdf_report.py
```

This produces `reports/CFO_memo.html` and `reports/final_analysis_report.html`.

---

## How to Launch the Streamlit Dashboard

```bash
# Ensure the pipeline has been run first (Steps 1–4 above)
streamlit run dashboard/app.py
```

The app opens at **http://localhost:8501**.

> The dashboard loads and caches data once on startup via `@st.cache_data`. All calculations use the validated `src/unit_economics.py` and `src/experiment_analysis.py` modules — no calculations are duplicated inside the dashboard.

---

## How to Re-run the Audit

```bash
# Check 1: Data quality (19 tests)
python audit_check1.py

# Check 2: Financial calculations (20 tests)
python audit_check2.py

# Check 3: Business questions — SQL vs Python (32 tests)
python audit_check3.py

# Check 4: Experiment analysis (18 tests)
python audit_check4.py

# Checks 5–7: Dashboard KPIs, report consistency, repository hygiene (94 tests)
python audit_check567.py

# Check 8: All 12 SQL files execute without error
python audit_sql_files.py

# Check 9: Unit tests
python -m pytest tests/ -v
```

---

## Reports

| Report | Description |
|--------|-------------|
| [`reports/CFO_memo.md`](reports/CFO_memo.md) | Executive decision memo — city-level recommendation, evidence summary, next steps |
| [`reports/final_analysis_report.md`](reports/final_analysis_report.md) | Full technical report — all 12 questions, unit economics, experiment, methodology appendix |
| [`reports/12_business_questions.md`](reports/12_business_questions.md) | All 12 Q&A with full SQL queries and SQL vs pandas validation results |
| [`reports/experiment_readout.md`](reports/experiment_readout.md) | Statistical experiment readout — primary outcome, secondary outcomes, novelty decay, incremental economics |
| [`reports/bonus_analysis.md`](reports/bonus_analysis.md) | Five bonus analyses with methodology, findings, and actionable recommendations |
| [`reports/AI_usage_and_validation.md`](reports/AI_usage_and_validation.md) | AI assistance log — where AI was used, how outputs were validated, and one documented AI error |

---

## Key Results Summary

### Night Delivery Economics

| Metric | Night | Day |
|--------|-------|-----|
| Orders since launch | 29,343 | 144,383 |
| Avg GMV (AOV) | ₹475.08 | ₹575.30 |
| Avg net revenue | ₹110.87 | ₹136.69 |
| Avg rider cost | ₹58.00 | ₹34.81 |
| Avg night store cost | ₹70.24 | ₹0.00 |
| **Avg CM / order** | **−₹24.36** | **+₹94.88** |
| Total CM (8 weeks) | **−₹7.15L** | **+₹137.0L** |
| On-time delivery | 80.31% | 66.58% |
| Refund rate | 2.72% | 1.81% |

### City-Level Night CM

| City | Avg CM/Order | Avg Orders/Store-Night | Recommendation |
|------|-------------|----------------------|----------------|
| Bengaluru | −₹4.69 | ~44.9 | Continue — 12% volume growth closes gap |
| Mumbai | −₹12.34 | ~40.1 | Continue — optimise |
| Gurugram | −₹53.49 | ~23.4 | Suspend — review in 8 weeks |
| Hyderabad | −₹54.67 | ~22.6 | Suspend — review in 8 weeks |

**Break-even:** 50.1 orders/store-night · **Actual:** 32.7 · **Gap:** −17.4 orders

---

## Limitations and Assumptions

### Data Limitations

- **UTC conversion:** The legacy_pos UTC-to-IST conversion assumes a fixed +5:30 offset. India does not observe DST, so this is correct for the dataset period.
- **Cross-system duplicate detection:** Relies on matching `order_id` and IST timestamp. Any order_id collision between systems that did not share a timestamp would not be detected.
- **Refunds are partial:** 5,641 of 5,677 since-launch refunds are partial. Refund amount is subtracted from GMV before applying the 22% gross margin rate.
- **8-week post-launch window:** All since-launch analysis covers only 8 weeks of night delivery data. Seasonal patterns and long-run demand trends are not observable.

### Financial Assumptions

- **Night store cost:** ₹2,300/store-night is taken from `cost_sheet.json` as provided. Actual costs may vary by city, season, or contract renegotiation.
- **Rider cost:** Fixed at ₹58/order for hours 0–3 per the cost schedule. Actual costs may vary with surge pricing.
- **Gross margin rate:** Fixed at 22% of net GMV. Actual rates may vary by product category or supplier contract.
- **No customer acquisition cost** is included in the contribution margin calculation.
- **No brand value or competitive moat** from being the only midnight delivery operator is quantified.

### Experiment Limitations

- **8-week window** may be too short to observe long-run habit formation beyond the novelty effect.
- **SUTVA** (stable unit treatment value assumption) may be violated if users share referral codes — not testable with available data.
- **Novelty effect** is confirmed but its long-run trajectory beyond Week 8 is unknown.
- The experiment measured the effect of **free delivery**, not the effect of night delivery itself.

### Forecast Limitations

- Holt-Winters is trained on 8 weeks of post-launch data — a short window for a seasonal model.
- The novelty decay observed in the experiment is not captured by the model.
- No external regressors (promotions, holidays, weather) are included.

---

## Reproducibility

| Parameter | Value |
|-----------|-------|
| Random seed | 42 (set in `src/config.py`) |
| Python version | 3.11+ |
| Raw files | Never overwritten |
| All transformations | Logged and documented in `data/quality/` |
| SQL vs pandas validation | 15/15 checks passed |
| Total automated audit checks | 215/215 passed |

---

## Project Structure Notes

- `data/processed/` and `outputs/` are git-ignored. Run the pipeline to regenerate them.
- `data/raw/` contains the original source files and is committed to the repository.
- All audit scripts (`audit_check*.py`) are git-ignored — they are validation tools, not part of the submission deliverables.
- The `tests/` directory contains 20 pytest unit tests covering the cleaning pipeline.

---

## License

This project uses a synthetic dataset created for a data analytics assessment. The dataset and all analysis are for educational and portfolio purposes only.
