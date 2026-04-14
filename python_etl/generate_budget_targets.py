"""
Script: generate_budget_targets.py
Purpose: Generates a synthetic budget_targets.csv reference table
         to simulate the FP&A planning data used in the ETL Join step.
         
Run this BEFORE running etl_pipeline.py if you don't have a real budget file.

Usage:
    python generate_budget_targets.py
"""

import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "financial_data.csv"
BUDGET_OUTPUT = BASE_DIR / "data" / "raw" / "budget_targets.csv"


def generate_budget_targets():
    # Load raw data to get all unique Segment/Country/Quarter/FY combos
    df = pd.read_csv(RAW_DATA_PATH, thousands=",", encoding="utf-8-sig")
    
    # Parse and derive keys
    df["Date_Parsed"] = pd.to_datetime(df["Date"], format="%m/%d/%Y", errors="coerce")
    df["Fiscal_Year"] = "FY" + df["Date_Parsed"].dt.year.astype(str)
    df["Quarter"] = df["Date_Parsed"].dt.quarter.apply(lambda q: f"Q{q}")
    df["Segment"] = df["Segment"].str.strip().str.upper()
    df["Country"] = df["Country"].str.strip().str.upper()
    
    # Get unique combos
    keys = df.groupby(["Segment", "Country", "Quarter", "Fiscal_Year"])["Sales"].sum().reset_index()
    keys.columns = ["Segment", "Country", "Quarter", "Fiscal_Year", "Actual_Sales"]
    
    # Simulate budget: actuals × random factor between 0.90 and 1.15
    # (Some segments were under-budgeted, some over-budgeted — realistic FP&A scenario)
    np.random.seed(42)
    keys["Budget_Target"] = (keys["Actual_Sales"] * np.random.uniform(0.90, 1.15, len(keys))).round(2)
    
    # Output only the keys + budget
    budget_df = keys[["Segment", "Country", "Quarter", "Fiscal_Year", "Budget_Target"]]
    
    BUDGET_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    budget_df.to_csv(BUDGET_OUTPUT, index=False)
    print(f"✅ Budget targets generated: {BUDGET_OUTPUT} ({len(budget_df)} rows)")
    print(budget_df.head(10).to_string())


if __name__ == "__main__":
    generate_budget_targets()
