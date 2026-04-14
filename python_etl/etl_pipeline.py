"""
Financial Performance & Expense Analytics Dashboard
ETL Pipeline — Python Mirror of Alteryx Workflow

This script replicates the exact transformation logic from the Alteryx workflow
(FP_Expense_Analytics_ETL.yxmd) using Python/Pandas. It serves as:
  1. A version-controlled, auditable record of all ETL transformations
  2. A fallback ETL runner if Alteryx Designer is unavailable
  3. A demonstration artifact for technical interviews

Usage:
    python etl_pipeline.py

Author: Analytics Team
Created: April 2026
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from datetime import datetime

# ─── Logging Setup ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("etl_pipeline.log"),
    ],
)
log = logging.getLogger(__name__)

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "financial_data.csv"
BUDGET_PATH = BASE_DIR / "data" / "raw" / "budget_targets.csv"
PROCESSED_PATH = BASE_DIR / "data" / "processed" / "financial_cleaned.csv"
REJECTED_PATH = BASE_DIR / "data" / "processed" / "rejected_records.csv"


# ─── Step 1: Ingest ───────────────────────────────────────────────────────────
def ingest_raw_data(path: Path) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Input Data Tool
    Reads the raw CSV from the data lake path.
    """
    log.info(f"[STEP 1] Ingesting raw data from: {path}")
    df = pd.read_csv(path, thousands=",", encoding="utf-8-sig")
    log.info(f"  → Loaded {len(df):,} rows × {len(df.columns)} columns")
    return df


# ─── Step 2: Data Cleansing ───────────────────────────────────────────────────
def cleanse_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Data Cleansing Tool
    - Strips whitespace from string fields
    - Fills numeric nulls with 0
    - Fills string nulls with empty string
    - Uppercases key categorical fields
    """
    log.info("[STEP 2] Running data cleansing...")

    # Strip whitespace from all string columns
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda col: col.str.strip())

    # Normalize key categorical fields to UPPERCASE
    for col in ["Segment", "Country", "Product", "Discount Band"]:
        if col in df.columns:
            df[col] = df[col].str.upper().str.replace(r"\s+", " ", regex=True)

    # Fill numeric nulls
    num_cols = df.select_dtypes(include="number").columns
    df[num_cols] = df[num_cols].fillna(0)

    # Fill string nulls
    df[str_cols] = df[str_cols].fillna("")

    log.info(f"  → Cleansing complete. Remaining nulls: {df.isnull().sum().sum()}")
    return df


# ─── Step 3: Date Parsing ─────────────────────────────────────────────────────
def parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Formula Tool (Date Parsing)
    Extracts Month_Num, Quarter, and Fiscal_Year from the Date column.
    """
    log.info("[STEP 3] Parsing date fields...")

    df["Date_Parsed"] = pd.to_datetime(df["Date"], format="%m/%d/%Y", errors="coerce")
    df["Month_Num"] = df["Date_Parsed"].dt.month
    df["Fiscal_Year"] = "FY" + df["Date_Parsed"].dt.year.astype(str)
    df["Quarter"] = df["Date_Parsed"].dt.quarter.apply(lambda q: f"Q{q}")

    unparsed = df["Date_Parsed"].isna().sum()
    if unparsed > 0:
        log.warning(f"  ⚠ {unparsed} rows had unparseable dates — set to NaT")

    log.info(f"  → Date parsing complete. Fiscal Years found: {sorted(df['Fiscal_Year'].unique())}")
    return df


# ─── Step 4: Standardize Categorical Values ────────────────────────────────────
SEGMENT_MAP = {
    "GOVT": "GOVERNMENT",
    "GOV": "GOVERNMENT",
    "SM BUSINESS": "SMALL BUSINESS",
    "SM BIZ": "SMALL BUSINESS",
    "MID MARKET": "MIDMARKET",
    "MIDMKT": "MIDMARKET",
    "CHAN": "CHANNEL PARTNERS",
    "ENT": "ENTERPRISE",
}

DISCOUNT_MAP = {
    "NONE": "None",
    "LOW": "Low",
    "MEDIUM": "Medium",
    "MED": "Medium",
    "HIGH": "High",
}


def standardize_categories(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Find & Replace Tool
    Standardizes Segment and Discount Band values using lookup maps.
    """
    log.info("[STEP 4] Standardizing categorical fields...")

    df["Segment"] = df["Segment"].replace(SEGMENT_MAP)
    df["Discount Band"] = df["Discount Band"].str.strip().replace(DISCOUNT_MAP)

    log.info(f"  → Segments: {sorted(df['Segment'].unique())}")
    log.info(f"  → Discount Bands: {sorted(df['Discount Band'].unique())}")
    return df


# ─── Step 5: Filter Invalid Records ───────────────────────────────────────────
def filter_invalid_records(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    ALTERYX EQUIVALENT: Filter Tool
    Removes records with zero/negative Units Sold or missing Segment.
    Returns (valid_df, rejected_df) — rejected records are logged separately.
    """
    log.info("[STEP 5] Filtering invalid records...")

    mask_valid = (
        (df["Units Sold"] > 0)
        & df["Segment"].notna()
        & (df["Segment"] != "")
        & (df["Gross Sales"] >= 0)
    )

    valid_df = df[mask_valid].copy().reset_index(drop=True)
    rejected_df = df[~mask_valid].copy().reset_index(drop=True)

    log.info(f"  → Valid: {len(valid_df):,} rows | Rejected: {len(rejected_df):,} rows")
    return valid_df, rejected_df


# ─── Step 6: Running Sales Total ──────────────────────────────────────────────
def add_running_totals(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Sort Tool + Multi-Row Formula Tool
    Computes cumulative Gross Sales per Segment, sorted by Date.
    """
    log.info("[STEP 6] Computing running sales totals per Segment...")

    df = df.sort_values(["Segment", "Date_Parsed"]).reset_index(drop=True)
    df["Running_Gross_Sales"] = df.groupby("Segment")["Gross Sales"].cumsum()

    log.info("  → Running totals computed.")
    return df


# ─── Step 7: Aggregate to Summary Grain ───────────────────────────────────────
def aggregate_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Summarize Tool
    Aggregates data to Segment + Country + Quarter + Fiscal_Year grain.
    """
    log.info("[STEP 7] Aggregating to Segment/Country/Quarter/FY grain...")

    agg_df = (
        df.groupby(["Segment", "Country", "Quarter", "Fiscal_Year"], as_index=False)
        .agg(
            Total_Gross_Sales=("Gross Sales", "sum"),
            Total_Discounts=("Discounts", "sum"),
            Total_Net_Sales=("Sales", "sum"),
            Total_COGS=("COGS", "sum"),
            Total_Profit=("Profit", "sum"),
            Total_Units_Sold=("Units Sold", "sum"),
            Avg_Sale_Price=("Sale Price", "mean"),
            Avg_Mfg_Price=("Manufacturing Price", "mean"),
        )
    )

    log.info(f"  → Aggregated to {len(agg_df):,} rows")
    return agg_df


# ─── Step 8: Join Budget Targets ──────────────────────────────────────────────
def join_budget_targets(df: pd.DataFrame, budget_path: Path) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Join Tool (Left Outer Join)
    Merges aggregated actuals with pre-defined budget targets.
    Falls back to Actuals * 1.05 when no target is defined.
    """
    log.info("[STEP 8] Merging budget targets...")

    if budget_path.exists():
        budget_df = pd.read_csv(budget_path)
        budget_df.columns = budget_df.columns.str.strip()
        df = df.merge(
            budget_df[["Segment", "Country", "Quarter", "Fiscal_Year", "Budget_Target"]],
            on=["Segment", "Country", "Quarter", "Fiscal_Year"],
            how="left",
        )
        log.info(f"  → Merged. Budget targets matched: {df['Budget_Target'].notna().sum()} rows")
    else:
        log.warning(f"  ⚠ Budget file not found at {budget_path}. Generating synthetic targets.")
        df["Budget_Target"] = np.nan

    # Fallback: default budget = actuals × 1.05
    df["Budget_Target"] = df["Budget_Target"].fillna(df["Total_Net_Sales"] * 1.05)
    return df


# ─── Step 9: Compute KPI Flags ────────────────────────────────────────────────
def compute_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Formula Tool (KPI derivations)
    Adds Profit_Margin_Pct, Budget_Variance, Variance_Pct, Low_Margin_Flag.
    """
    log.info("[STEP 9] Computing KPI fields...")

    df["Profit_Margin_Pct"] = np.where(
        df["Total_Net_Sales"] == 0,
        0,
        (df["Total_Profit"] / df["Total_Net_Sales"]) * 100,
    ).round(2)

    df["Budget_Variance"] = (df["Total_Net_Sales"] - df["Budget_Target"]).round(2)

    df["Variance_Pct"] = np.where(
        df["Budget_Target"] == 0,
        0,
        (df["Budget_Variance"] / df["Budget_Target"]) * 100,
    ).round(2)

    df["Low_Margin_Flag"] = df["Profit_Margin_Pct"] < 10

    low_margin_count = df["Low_Margin_Flag"].sum()
    log.info(f"  → Low margin records flagged: {low_margin_count} ({low_margin_count/len(df)*100:.1f}%)")
    return df


# ─── Step 10: Enforce Final Schema ────────────────────────────────────────────
FINAL_COLUMNS = [
    "Segment",
    "Country",
    "Quarter",
    "Fiscal_Year",
    "Total_Gross_Sales",
    "Total_Discounts",
    "Total_Net_Sales",
    "Total_COGS",
    "Total_Profit",
    "Total_Units_Sold",
    "Avg_Sale_Price",
    "Avg_Mfg_Price",
    "Budget_Target",
    "Budget_Variance",
    "Variance_Pct",
    "Profit_Margin_Pct",
    "Low_Margin_Flag",
]


def enforce_schema(df: pd.DataFrame) -> pd.DataFrame:
    """
    ALTERYX EQUIVALENT: Select Tool
    Drops staging columns, enforces final column set and dtypes.
    """
    log.info("[STEP 10] Enforcing final schema...")

    df = df[FINAL_COLUMNS].copy()

    # Enforce types
    df["Total_Units_Sold"] = df["Total_Units_Sold"].astype(int)
    df["Low_Margin_Flag"] = df["Low_Margin_Flag"].astype(bool)

    for col in ["Total_Gross_Sales", "Total_Discounts", "Total_Net_Sales",
                "Total_COGS", "Total_Profit", "Avg_Sale_Price",
                "Avg_Mfg_Price", "Budget_Target", "Budget_Variance",
                "Variance_Pct", "Profit_Margin_Pct"]:
        df[col] = df[col].round(2)

    log.info(f"  → Final schema enforced: {list(df.dtypes.items())}")
    return df


# ─── Step 11: Output ──────────────────────────────────────────────────────────
def write_output(df: pd.DataFrame, rejected_df: pd.DataFrame) -> None:
    """
    ALTERYX EQUIVALENT: Output Data Tool
    Writes the cleaned dataset and rejected records to CSV.
    """
    log.info("[STEP 11] Writing outputs...")

    PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_PATH, index=False)
    log.info(f"  → Clean data written: {PROCESSED_PATH} ({len(df):,} rows)")

    if len(rejected_df) > 0:
        rejected_df.to_csv(REJECTED_PATH, index=False)
        log.info(f"  → Rejected records written: {REJECTED_PATH} ({len(rejected_df):,} rows)")


# ─── Main Pipeline Orchestrator ───────────────────────────────────────────────
def run_pipeline() -> pd.DataFrame:
    """
    Orchestrates the full ETL pipeline end-to-end.
    Mirrors the Alteryx workflow canvas tool sequence exactly.
    """
    start = datetime.now()
    log.info("=" * 60)
    log.info("  Financial Performance & Expense Analytics ETL Pipeline")
    log.info(f"  Run started: {start.strftime('%Y-%m-%d %H:%M:%S')}")
    log.info("=" * 60)

    df = ingest_raw_data(RAW_DATA_PATH)
    df = cleanse_data(df)
    df = parse_dates(df)
    df = standardize_categories(df)
    df, rejected_df = filter_invalid_records(df)
    df = add_running_totals(df)
    df = aggregate_data(df)
    df = join_budget_targets(df, BUDGET_PATH)
    df = compute_kpis(df)
    df = enforce_schema(df)
    write_output(df, rejected_df)

    elapsed = (datetime.now() - start).total_seconds()
    log.info("=" * 60)
    log.info(f"  ✅ Pipeline completed in {elapsed:.2f}s | Output: {len(df):,} rows")
    log.info("=" * 60)

    return df


if __name__ == "__main__":
    run_pipeline()
