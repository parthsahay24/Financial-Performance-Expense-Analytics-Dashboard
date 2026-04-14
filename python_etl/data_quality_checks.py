"""
Data Quality Checks & Profiling
Financial Performance & Expense Analytics Dashboard

Runs post-ETL validation assertions on the cleaned dataset.
Logs a PASS/FAIL report for each check.

Usage:
    python data_quality_checks.py
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_PATH = BASE_DIR / "data" / "processed" / "financial_cleaned.csv"


def load_data() -> pd.DataFrame:
    log.info(f"Loading cleaned data from: {PROCESSED_PATH}")
    return pd.read_csv(PROCESSED_PATH)


def check_no_nulls(df: pd.DataFrame, critical_cols: list) -> bool:
    """Check 1: No nulls in critical columns."""
    fails = []
    for col in critical_cols:
        null_count = df[col].isnull().sum()
        if null_count > 0:
            fails.append(f"  ✗ {col}: {null_count} nulls found")
        else:
            log.info(f"  ✓ {col}: No nulls")
    if fails:
        for f in fails:
            log.error(f)
        return False
    return True


def check_row_count(df: pd.DataFrame, min_rows: int = 50, max_rows: int = 500) -> bool:
    """Check 2: Row count within expected range for aggregated grain."""
    n = len(df)
    if min_rows <= n <= max_rows:
        log.info(f"  ✓ Row count: {n} (within expected {min_rows}–{max_rows})")
        return True
    else:
        log.error(f"  ✗ Row count {n} outside expected range [{min_rows}, {max_rows}]")
        return False


def check_profit_margin_range(df: pd.DataFrame) -> bool:
    """Check 3: Profit margins between -100% and 100%."""
    out_of_range = df[(df["Profit_Margin_Pct"] < -100) | (df["Profit_Margin_Pct"] > 100)]
    if len(out_of_range) == 0:
        log.info("  ✓ Profit_Margin_Pct: All values in [-100%, 100%]")
        return True
    else:
        log.error(f"  ✗ Profit_Margin_Pct: {len(out_of_range)} values out of range")
        log.error(out_of_range[["Segment", "Country", "Quarter", "Profit_Margin_Pct"]].to_string())
        return False


def check_budget_variance_formula(df: pd.DataFrame, tolerance: float = 0.01) -> bool:
    """Check 4: Budget_Variance == Total_Net_Sales - Budget_Target (spot check)."""
    computed = (df["Total_Net_Sales"] - df["Budget_Target"]).round(2)
    diff = (df["Budget_Variance"] - computed).abs()
    max_diff = diff.max()
    if max_diff <= tolerance:
        log.info(f"  ✓ Budget_Variance formula check passed (max delta: {max_diff})")
        return True
    else:
        log.error(f"  ✗ Budget_Variance formula mismatch. Max delta: {max_diff}")
        return False


def check_low_margin_flag_rate(df: pd.DataFrame, max_rate: float = 0.40) -> bool:
    """Check 5: Low margin flag should apply to <40% of records."""
    rate = df["Low_Margin_Flag"].mean()
    if rate <= max_rate:
        log.info(f"  ✓ Low_Margin_Flag rate: {rate:.1%} (within {max_rate:.0%} threshold)")
        return True
    else:
        log.warning(f"  ⚠ Low_Margin_Flag rate: {rate:.1%} exceeds {max_rate:.0%} threshold")
        return False


def check_positive_units(df: pd.DataFrame) -> bool:
    """Check 6: All Total_Units_Sold values are positive."""
    neg = (df["Total_Units_Sold"] <= 0).sum()
    if neg == 0:
        log.info("  ✓ Total_Units_Sold: All positive")
        return True
    else:
        log.error(f"  ✗ Total_Units_Sold: {neg} non-positive values found")
        return False


def print_summary_profile(df: pd.DataFrame):
    """Print a descriptive summary of key KPI fields."""
    log.info("\n" + "=" * 55)
    log.info("  DATA PROFILE SUMMARY")
    log.info("=" * 55)
    profile_cols = [
        "Total_Net_Sales", "Total_COGS", "Total_Profit",
        "Profit_Margin_Pct", "Budget_Variance", "Variance_Pct"
    ]
    print(df[profile_cols].describe().round(2).to_string())
    log.info(f"\n  Segments: {sorted(df['Segment'].unique())}")
    log.info(f"  Countries: {sorted(df['Country'].unique())}")
    log.info(f"  Fiscal Years: {sorted(df['Fiscal_Year'].unique())}")
    log.info(f"  Quarters: {sorted(df['Quarter'].unique())}")


def run_all_checks() -> None:
    df = load_data()

    log.info("\n" + "=" * 55)
    log.info("  RUNNING DATA QUALITY CHECKS")
    log.info("=" * 55)

    critical_cols = ["Segment", "Country", "Quarter", "Fiscal_Year",
                     "Total_Net_Sales", "Total_COGS", "Total_Profit"]

    results = {
        "No Nulls in Critical Cols":         check_no_nulls(df, critical_cols),
        "Row Count in Range":                 check_row_count(df),
        "Profit Margin %  in Range":          check_profit_margin_range(df),
        "Budget Variance Formula Correct":    check_budget_variance_formula(df),
        "Low Margin Flag Rate < 40%":         check_low_margin_flag_rate(df),
        "All Units Sold Positive":            check_positive_units(df),
    }

    print_summary_profile(df)

    log.info("\n" + "=" * 55)
    log.info("  QUALITY CHECK RESULTS")
    log.info("=" * 55)
    all_passed = True
    for check, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        log.info(f"  {status}  {check}")
        if not passed:
            all_passed = False

    log.info("=" * 55)
    if all_passed:
        log.info("  🟢 All checks passed — dataset is analytics-ready.")
    else:
        log.error("  🔴 Some checks failed — review pipeline before proceeding to Tableau.")
    log.info("=" * 55)


if __name__ == "__main__":
    run_all_checks()
