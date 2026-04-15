"""
api_integration.py
──────────────────
Fetches financial expense data from a REST API, parses the JSON response
into a Pandas DataFrame, and merges it with the locally cleaned CSV dataset
to produce a unified file ready for Apache Superset ingestion.

Usage:
    python api_integration.py
"""

import os
import json
import time
import logging

import requests
import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env file (if present)
# Falls back gracefully to system env vars or defaults if .env doesn't exist
load_dotenv()

# ──────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────

API_BASE_URL = os.getenv("API_BASE_URL", "https://api.financialdata.io/v1/expenses")
API_KEY      = os.getenv("API_KEY", "<API_KEY>")        # Set in .env — never hardcode
API_HEADERS  = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/json",
    "Content-Type": "application/json",
}
PAGE_SIZE    = int(os.getenv("PAGE_SIZE", 500))          # Records per page
MAX_PAGES    = int(os.getenv("MAX_PAGES", 200))          # Safety cap to prevent infinite loops
RETRY_LIMIT  = int(os.getenv("RETRY_LIMIT", 3))         # Max retries on transient failures
RETRY_BACKOFF = int(os.getenv("RETRY_BACKOFF", 2))      # Seconds between retries (exponential)

# Paths (relative to repo root)
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
CLEANED_CSV = os.path.join(PROCESSED_DIR, "financial_cleaned.csv")
MERGED_OUTPUT = os.path.join(PROCESSED_DIR, "financial_merged.csv")

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Step 1: Fetch paginated data from REST API
# ──────────────────────────────────────────────

def fetch_api_data(base_url: str = API_BASE_URL,
                   headers: dict = None,
                   page_size: int = PAGE_SIZE) -> list[dict]:
    """
    Fetch all records from the financial-data REST API using
    offset-based pagination.  Includes retry logic for transient
    HTTP errors (5xx, timeouts).

    Returns
    -------
    list[dict]
        A list of record dictionaries parsed from the JSON response.
    """
    if headers is None:
        headers = API_HEADERS

    all_records: list[dict] = []
    page = 1

    while page <= MAX_PAGES:
        # Build request parameters for the current page
        params = {
            "page": page,
            "page_size": page_size,
        }

        # Retry loop for transient failures
        for attempt in range(1, RETRY_LIMIT + 1):
            try:
                logger.info("Requesting page %d  (attempt %d/%d) ...",
                            page, attempt, RETRY_LIMIT)

                response = requests.get(
                    base_url,
                    headers=headers,
                    params=params,
                    timeout=30,
                )

                # Raise an exception for 4xx / 5xx status codes
                response.raise_for_status()
                break  # Success — exit retry loop

            except requests.exceptions.HTTPError as exc:
                status = exc.response.status_code if exc.response else None
                if status and 500 <= status < 600 and attempt < RETRY_LIMIT:
                    wait = RETRY_BACKOFF ** attempt
                    logger.warning("Server error %s — retrying in %ds ...",
                                   status, wait)
                    time.sleep(wait)
                else:
                    logger.error("HTTP error on page %d: %s", page, exc)
                    raise

            except requests.exceptions.ConnectionError as exc:
                if attempt < RETRY_LIMIT:
                    wait = RETRY_BACKOFF ** attempt
                    logger.warning("Connection error — retrying in %ds ...", wait)
                    time.sleep(wait)
                else:
                    logger.error("Connection failed after %d attempts: %s",
                                 RETRY_LIMIT, exc)
                    raise

            except requests.exceptions.Timeout:
                if attempt < RETRY_LIMIT:
                    wait = RETRY_BACKOFF ** attempt
                    logger.warning("Timeout — retrying in %ds ...", wait)
                    time.sleep(wait)
                else:
                    logger.error("Request timed out after %d attempts.", RETRY_LIMIT)
                    raise

        # ── Parse JSON response ──
        payload = response.json()

        # The API is expected to return:
        #   { "data": [ {...}, ... ], "total": <int>, "page": <int> }
        records = payload.get("data", [])
        if not records:
            logger.info("No more records returned — pagination complete.")
            break

        all_records.extend(records)
        logger.info("Page %d fetched  |  %d records  |  running total: %d",
                     page, len(records), len(all_records))

        # Stop if we've collected all available records
        total_available = payload.get("total", None)
        if total_available and len(all_records) >= total_available:
            logger.info("All %d records collected.", total_available)
            break

        page += 1

    logger.info("API fetch complete — %d total records retrieved.", len(all_records))
    return all_records


# ──────────────────────────────────────────────
# Step 2: Convert API response to DataFrame
# ──────────────────────────────────────────────

def parse_to_dataframe(records: list[dict]) -> pd.DataFrame:
    """
    Convert the raw list of JSON records into a cleaned Pandas DataFrame.
    Normalises column names to match the local cleaned CSV schema.
    """
    if not records:
        logger.warning("No records to parse — returning empty DataFrame.")
        return pd.DataFrame()

    df = pd.json_normalize(records)

    # Standardise column names: strip whitespace, title-case for consistency
    df.columns = [col.strip().replace("_", " ").title() for col in df.columns]

    # Fix known title-case edge cases that don't round-trip cleanly
    df.columns = ["COGS" if c == "Cogs" else c for c in df.columns]

    # Ensure the Date column is parsed as datetime
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    # Cast numeric columns where applicable (names must match schema after normalisation)
    numeric_cols = [
        "Units Sold", "Manufacturing Price", "Sale Price",
        "Gross Sales", "Discounts", "Sales", "COGS", "Profit",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    logger.info("Parsed %d records into DataFrame with %d columns.",
                len(df), len(df.columns))
    return df


# ──────────────────────────────────────────────
# Step 3: Load existing cleaned CSV data
# ──────────────────────────────────────────────

def load_cleaned_csv(filepath: str = CLEANED_CSV) -> pd.DataFrame:
    """
    Load the locally processed financial dataset produced by etl_pipeline.py.
    """
    if not os.path.exists(filepath):
        logger.error("Cleaned CSV not found at %s", filepath)
        raise FileNotFoundError(
            f"Expected cleaned dataset at {filepath}. "
            "Run etl_pipeline.py first to generate it."
        )

    df = pd.read_csv(filepath, parse_dates=["Date"])
    logger.info("Loaded cleaned CSV — %d rows × %d columns.", *df.shape)
    return df


# ──────────────────────────────────────────────
# Step 4: Merge API data with local CSV
# ──────────────────────────────────────────────

def merge_datasets(api_df: pd.DataFrame,
                   local_df: pd.DataFrame) -> pd.DataFrame:
    """
    Concatenate the API-sourced data with the locally cleaned data,
    de-duplicate on key fields, and sort by Date for a clean timeline.
    """
    if api_df.empty:
        logger.warning("API DataFrame is empty — returning local data only.")
        return local_df

    # Align column names between both sources before concat
    api_df.columns = [c.strip().title() for c in api_df.columns]
    local_df.columns = [c.strip().title() for c in local_df.columns]

    merged = pd.concat([local_df, api_df], ignore_index=True)

    # De-duplicate: keep the first occurrence based on key identifiers
    dedup_keys = ["Segment", "Country", "Product", "Date"]
    available_keys = [k for k in dedup_keys if k in merged.columns]
    before = len(merged)
    merged.drop_duplicates(subset=available_keys, keep="first", inplace=True)
    logger.info("De-duplicated %d → %d rows (removed %d duplicates).",
                before, len(merged), before - len(merged))

    # Sort chronologically
    if "Date" in merged.columns:
        merged.sort_values("Date", inplace=True)

    merged.reset_index(drop=True, inplace=True)
    return merged


# ──────────────────────────────────────────────
# Step 5: Export merged dataset for Superset
# ──────────────────────────────────────────────

def export_for_superset(df: pd.DataFrame, output_path: str = MERGED_OUTPUT):
    """
    Save the final merged DataFrame to CSV, ready for loading into
    a SQL database backing Apache Superset.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    logger.info("Merged dataset saved → %s  (%d rows × %d cols)",
                output_path, *df.shape)


# ──────────────────────────────────────────────
# Main entry point
# ──────────────────────────────────────────────

def main():
    """
    End-to-end workflow:
      1. Fetch financial records from the REST API
      2. Parse JSON into a DataFrame
      3. Load the existing cleaned CSV
      4. Merge both sources and de-duplicate
      5. Export the consolidated dataset for Superset ingestion
    """
    logger.info("=" * 60)
    logger.info("Financial Data — REST API Integration Pipeline")
    logger.info("=" * 60)

    # Step 1 — Fetch from API
    raw_records = fetch_api_data()

    # Step 2 — Parse to DataFrame
    api_df = parse_to_dataframe(raw_records)

    # Step 3 — Load local cleaned data
    local_df = load_cleaned_csv()

    # Step 4 — Merge both datasets
    merged_df = merge_datasets(api_df, local_df)

    # Step 5 — Export for Superset
    export_for_superset(merged_df)

    logger.info("Pipeline complete ✓")


if __name__ == "__main__":
    main()
