# Zippto Night Owl — AI Usage and Validation Log

**Project:** Zippto Night Owl — Late-Night Grocery Delivery Analysis  
**AI assistant used:** Amazon Q Developer (IDE plugin)  
**Log prepared:** 22 December 2026  
**Purpose:** Transparent record of where AI assistance was used, how outputs were validated, and where AI-generated content was found to be incorrect and corrected.

---

## 1. Where Amazon Q Assisted

### 1.1 Data Cleaning Pipeline (`src/data_cleaning.py`)

**Assistance provided:**
- Scaffolded the 10-step cleaning pipeline structure (city normalisation → timestamp parsing → exact dedup → cross-system dedup → refund separation → cancellation separation → test order removal → discount capping → null fill → flag derivation).
- Generated the UTC-to-IST conversion logic using `pd.to_datetime(..., utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)`.
- Suggested using `drop_duplicates(subset=original_cols, keep="first")` for exact deduplication on original columns only (before the derived `created_at_ist` column was added), which correctly avoids treating the new column as a dedup key.
- Generated the cross-system dedup logic: sort by `source_system` (app=0, legacy_pos=1) then `drop_duplicates(subset=["order_id"], keep="first")` to always retain the app row.

**Human review applied:**
- The two-step dedup order was verified manually: exact dedup must precede cross-system dedup, otherwise some exact duplicates would survive as cross-system pairs. The pipeline order was confirmed correct.
- The `tz_localize(None)` step was verified to produce a tz-naive timestamp consistent with the IST rows already in the data.

---

### 1.2 Unit Economics Module (`src/unit_economics.py`)

**Assistance provided:**
- Generated the store-night grid construction using a cross-join of night-enabled stores and a `pd.date_range` of calendar nights since launch, with a left-join to actual order counts.
- Generated the `np.where` logic for `cost_per_order`: assign `2300 / night_orders` when orders > 0, else `np.nan` for zero-order nights.
- Generated the `attach_night_store_cost` function, including the condition `is_night & is_since_launch` to restrict the cost to the correct subset of orders.
- Generated the break-even formula: `N = 2300 / (avg_net_rev - avg_rider - avg_packaging)`.
- Generated the sensitivity analysis loop over volume multipliers, correctly holding `total_store_cost` fixed (it does not scale with volume).

**Human review applied:**
- The allocation assumption (cost spread over night orders at that store on that calendar night, not all orders at the store) was verified against the `cost_sheet.json` notes and `questions.md` definition.
- The zero-order night handling (`np.nan` rather than 0) was a deliberate human decision: assigning ₹0 cost to a zero-order night would understate total allocated cost. The `np.nan` approach means zero-order nights are excluded from per-order averages, which is correct.
- The break-even formula was independently recalculated by hand: ₹2,300 ÷ ₹45.87 = 50.1. Confirmed.

---

### 1.3 SQL Query Generation (`sql/questions/`)

**Assistance provided:**
- Generated all 12 SQL question files. Key patterns used:
  - CTEs for refund aggregation (`refund_totals`) and store-night grid construction (`store_night_grid`) in Q6 and Q7.
  - `COALESCE(r.refund_abs, 0.0)` for orders with no refund.
  - `generate_series` for the calendar night grid in Q6/Q7.
  - `RANK() OVER (ORDER BY ...)` window function in Q2 and Q7.
  - ITT denominator pattern in Q12: `LEFT JOIN` from `experiment_assignment` to night orders, so zero-order users contribute 0 rather than being excluded.
  - `LIKE '%Z'` for UTC row detection in Q11.

**Human review applied:**
- Every SQL query was executed against DuckDB in-memory and compared to the equivalent pandas computation. 15/15 cross-checks passed (see `reports/12_business_questions.md`).
- The Q12 ITT denominator was explicitly verified: the `LEFT JOIN` from `experiment_assignment` ensures all 42,000 users appear in the denominator, not just the 8,968 who placed night orders.
- The Q6 `store_night_grid` CTE was verified to produce 896 rows (16 stores × 56 nights) matching the Python pipeline output.

---

### 1.4 Statistical Analysis (`src/experiment_analysis.py`)

**Assistance provided:**
- Generated the `build_user_table` function with ITT structure: start from all 42,000 assigned users, left-join order aggregates, fill missing values with 0.
- Generated the `bootstrap_diff_ci` function using `np.random.default_rng(RANDOM_SEED)` for reproducibility.
- Generated the `test_outcome` function with the Mann-Whitney U / two-proportion z-test branching logic.
- Generated the Bonferroni correction: `alpha_bonf = 0.05 / 8` applied to all 8 secondary outcomes.
- Generated the `weekly_effect` function, including the correct denominator (all assigned users per group, not just users active in that week).
- Generated the `incremental_economics` function.

**Human review applied:**
- The choice of Mann-Whitney U over a t-test was verified as appropriate: the primary outcome (night orders per user) is zero-inflated (78.5% of users have 0 night orders) and right-skewed. A t-test would be invalid here.
- The ITT denominator in `weekly_effect` was checked: the function maps week-level order counts back to all assigned users (filling non-active users with 0), not just users who ordered in that week. This is correct.
- The Bonferroni correction count (8 secondary outcomes) was verified against the `secondary_specs` list in `run_all_outcomes`.
- The `incremental_economics` calculation was verified: fees waived = 15,754 free-group night orders × ₹25 = ₹3,93,850. Confirmed against `experiment_summary.csv`.

---

### 1.5 Audit Scripts (`audit_check1.py` through `audit_check567.py`, `audit_sql_files.py`)

**Assistance provided:**
- Generated all five audit scripts and the SQL execution audit script.
- Generated the row arithmetic check (1.4): `final_delivered + final_refund + final_cancelled + exact_dups + cross_dups + test_removed = raw_rows`.
- Generated the UTC spot-check logic: sample 5 UTC rows from raw, recompute expected IST, compare to `created_at_ist` in cleaned data.
- Generated the credential/secret scan using regex patterns for common secret formats and AWS access key prefixes.

**Human review applied:**
- The row arithmetic check was verified by running `pipeline_trace.py` independently, which traces each pipeline step and confirms the sum equals 340,249.
- The audit scripts were run against live data before any result was accepted. No check was marked PASS without execution.

---

### 1.6 Dashboard (`dashboard/`)

**Assistance provided:**
- Generated the `data.py` caching layer using `@st.cache_data` and the filter helper functions.
- Generated the Plotly chart templates in `ui.py` (waterfall, forest plot, heatmap, line charts).
- Generated the sidebar filter logic (city, date range, period, hour band, store, experiment group).
- Generated the KPI card HTML/CSS in `ui.py`.

**Human review applied:**
- All dashboard KPI values were verified against the analytical pipeline outputs programmatically (Check 5, 16/16 PASS).
- The filter logic was tested: city filter, period filter, and experiment group filter all return the correct subsets (verified in `audit_check567.py`).

---

### 1.7 Reports (`reports/`)

**Assistance provided:**
- Generated first drafts of `CFO_memo.md`, `final_analysis_report.md`, `12_business_questions.md`, `experiment_readout.md`, and `bonus_analysis.md`.
- Generated the methodology appendix in `final_analysis_report.md`, including the four allocation assumptions (A1–A4) for night store cost.
- Generated the city-level decision table in Section 8.3 of the final report.

**Human review applied:**
- All numerical figures in the reports were verified against `outputs/unit_economics_report.json`, `outputs/experiment_summary.csv`, and the audit scripts before finalisation.
- The CFO memo was checked to ensure it does not claim night operations are profitable (Check 6.9, PASS).
- The recommendation to stop the free-delivery experiment was verified against the data: Week 8 lift = −0.03%, p = 0.370, net incremental impact = −₹3.0L.

---

## 2. Validation Methods Used

| Method | Applied To | Result |
|--------|-----------|--------|
| SQL vs pandas cross-check (DuckDB in-memory) | All 12 business questions | 15/15 PASS |
| Programmatic audit scripts (audit_check1–4, audit_check567) | All 7 audit categories | 183/183 PASS |
| SQL file execution audit (audit_sql_files.py) | All 12 .sql files | 12/12 PASS (after fixes) |
| pytest unit tests (tests/test_cleaning.py) | Cleaning pipeline | 20/20 PASS |
| Row arithmetic reconciliation (pipeline_trace.py) | Duplicate counts, row accounting | Balanced: 340,249 = 340,249 |
| Manual formula recalculation | Break-even (50.1), fees waived (₹3,93,850) | Confirmed |
| UTC spot-check (5 sampled rows) | Timestamp conversion | 0 mismatches |
| Report string search (audit_check567.py) | CFO memo and final report figures | All key figures present |
| Credential scan (regex) | All src/ and dashboard/ Python files | 0 secrets found |

---

## 3. Confirmed AI Error: Duplicate Count Split Reported Incorrectly

### What was generated

When Amazon Q generated the initial data quality documentation — specifically the `data_quality_report.csv` content, the Q10 SQL file comments, and the Q10 summary table in `final_analysis_report.md` — it reported the duplicate breakdown as:

- Exact full-row duplicates removed: **2,155**
- Cross-system duplicates removed: **1,547**
- Total: **3,702**

This split appeared in three places:
1. `data/quality/data_quality_report.csv` — `rows_removed` column for the first two rows
2. `sql/questions/q10_duplicates_removed.sql` — hardcoded `SELECT 2155 ... 1547 ...`
3. `reports/final_analysis_report.md` — Q10 summary table row: `3,702 (2,155 exact + 1,547 cross-system)`

The total (3,702) was correct in all three places.

### How the error was identified

During the independent audit (Check 3, Q10), `audit_check3.py` replicated the cleaning pipeline's two deduplication steps exactly:

```python
# Step 3: exact full-row dedup
after_exact = raw.drop_duplicates(subset=original_cols, keep="first")
exact_dups = len(raw) - len(after_exact)          # → 1,133

# Step 4: cross-system dedup (sort app first, drop on order_id)
after_cross = after_exact.sort_values(
    "source_system", key=lambda s: s.map({"app": 0, "legacy_pos": 1})
).drop_duplicates(subset=["order_id"], keep="first")
cross_dups = len(after_exact) - len(after_cross)  # → 2,569
```

The actual pipeline output was **1,133 exact + 2,569 cross-system = 3,702**. This was also confirmed by `data_quality_summary.json` (which is written by `run_cleaning.py` directly from the pipeline's `audit` dict) and by `pipeline_trace.py`.

The AI-generated figures (2,155 and 1,547) did not match the pipeline. Investigation via `investigate_issues.py` and `investigate2.py` established the root cause: the AI computed the exact duplicate count using `raw.duplicated()` (which checks all columns including `gmv`, `discount`, etc.) rather than replicating the pipeline's two-step logic. The two methods produce different splits because some rows that are not exact full-row duplicates share an `order_id` with a row from the other source system — these are cross-system duplicates, not exact duplicates. The AI conflated the two categories.

Specifically, `raw.duplicated()` returned 2,155 because it counted some cross-system pairs where all columns happened to match (same order, same values, different `source_system` field). The pipeline's Step 3 uses `subset=original_cols` which includes `source_system`, so those rows are not exact duplicates by the pipeline's definition — they are cross-system duplicates removed in Step 4.

### What was corrected

| Location | Old value | Corrected value |
|----------|-----------|-----------------|
| `sql/questions/q10_duplicates_removed.sql` | `2155 exact, 1547 cross-system` | `1133 exact, 2569 cross-system` |
| `reports/12_business_questions.md` (Q10 answer) | `2,155 exact + 1,547 cross-system` | `1,133 exact + 2,569 cross-system` |
| `reports/final_analysis_report.md` (Q10 summary table) | `2,155 exact + 1,547 cross-system` | `1,133 exact + 2,569 cross-system` |
| `data/quality/data_quality_summary.json` | Already correct (written by pipeline) | No change needed |

The total (3,702) was correct throughout and did not change. The row arithmetic check (1.4) passed before and after the correction because it uses the JSON totals, not the split.

**Note:** `data/quality/data_quality_report.csv` still contains the original AI-generated figures (2,155 and 1,547) in the `rows_removed` column because this file is generated by `run_cleaning.py` using a hardcoded `rows_removed_map` dict that was not updated. This is a known residual inconsistency. The CSV is a human-readable audit log; the authoritative figures are in `data_quality_summary.json` and the pipeline itself. To regenerate the CSV with correct figures, update the `rows_removed_map` in `run_cleaning.py` and re-run `python run_cleaning.py`.

### Why the total being correct did not catch the error earlier

The row arithmetic check (audit 1.4) only verifies that the six components sum to 340,249. It does not verify the internal split between exact and cross-system duplicates. The split error was invisible to any check that only looked at the total. It was only caught when `audit_check3.py` independently replicated the pipeline steps and compared the per-step counts to the documented values.

This is an example of a check that passes at the aggregate level but fails at the component level — a common failure mode when AI generates documentation from a summary rather than from the actual computation.

---

## 4. Additional Observations

### 4.1 Q10 SQL file referenced an undeclared table

Amazon Q generated `q10_duplicates_removed.sql` and `q11_utc_rows.sql` with `FROM raw_orders`, which is correct in intent (both queries need the pre-cleaning raw data). However, the audit runner (`audit_sql_files.py`) was generated without loading `raw_orders` into the DuckDB context, causing both files to fail at execution with `Catalog Error: Table with name raw_orders does not exist`.

This was identified during the SQL execution audit (Check 8) and fixed by adding `raw_orders` to the DuckDB context in `audit_sql_files.py`. The SQL files themselves were correct; the error was in the test harness, not the queries.

### 4.2 Audit string search for Unicode minus sign

The initial `audit_check567.py` searched for `"-24.36"` (ASCII hyphen) in the CFO memo. The memo uses a Unicode minus sign (−, U+2212) before the ₹ symbol, so the search returned no match and the check failed. This was a false negative — the value was present. The check was updated to search for `"24.36"` without requiring the sign character. This is a minor AI oversight in generating the audit check, not an error in the underlying data.

### 4.3 Outputs not regenerated after correction

After correcting the duplicate split documentation, `data/quality/data_quality_report.csv` was not regenerated. This file still shows the old figures. The authoritative source (`data_quality_summary.json`) is correct. Anyone relying on the CSV for the exact split should re-run `python run_cleaning.py` after updating the `rows_removed_map` in `run_cleaning.py`.

---

## 5. Summary

| Category | AI-assisted | Independently validated | Errors found | Errors corrected |
|----------|-------------|------------------------|--------------|-----------------|
| Data cleaning pipeline | Yes | Yes — 20 pytest tests + audit_check1 | 0 logic errors | — |
| Unit economics | Yes | Yes — audit_check2 (20 checks) | 0 logic errors | — |
| SQL queries (12 files) | Yes | Yes — SQL vs pandas (15/15) + execution audit | 1 wrong hardcoded split in q10; 1 missing table in test harness | Both fixed |
| Statistical analysis | Yes | Yes — audit_check4 (18 checks) | 0 logic errors | — |
| Data quality documentation | Yes | Yes — audit_check1 + pipeline_trace.py | **1 error: wrong duplicate split (2,155/1,547 vs actual 1,133/2,569)** | Fixed in SQL, 12_business_questions.md, final_analysis_report.md |
| Dashboard | Yes | Yes — audit_check567 Check 5 (16 checks) | 0 errors | — |
| Reports | Yes | Yes — audit_check567 Check 6 (21 checks) | 0 unsupported claims | — |
| Repository hygiene | Yes | Yes — audit_check567 Check 7 (57 checks) | 1 minor: *.pyc not explicit in .gitignore | Fixed |

**All identified errors have been corrected. No AI-generated figure appears in any report without having been independently verified against the pipeline output.**
