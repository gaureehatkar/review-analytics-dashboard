import logging

import pandas as pd

logger = logging.getLogger(__name__)

# Map from possible source column names to our standard names
COLUMN_ALIASES = {
    "reviewText":     ["reviewText", "reviews.text", "review_text", "text"],
    "overall":        ["overall", "reviews.rating", "rating", "stars"],
    "asin":           ["asin", "asins", "product_id", "id"],
    "reviewerID":     ["reviewerID", "reviews.username", "reviewer_id", "username"],
    "unixReviewTime": ["unixReviewTime", "dateAdded", "reviews.date", "date"],
}


def _resolve_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename source columns to standard names using COLUMN_ALIASES."""
    rename_map = {}
    for standard, candidates in COLUMN_ALIASES.items():
        if standard in df.columns:
            continue  # already correct
        for candidate in candidates:
            if candidate in df.columns:
                rename_map[candidate] = standard
                break
    return df.rename(columns=rename_map)


def load_reviews(path: str) -> pd.DataFrame:
    """Load reviews CSV, validate required columns, return cleaned DataFrame."""
    try:
        df = pd.read_csv(path, low_memory=False)
    except FileNotFoundError:
        raise FileNotFoundError(f"Reviews file not found: {path}")

    df = _resolve_columns(df)

    missing = set(COLUMN_ALIASES.keys()) - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")

    # Convert unixReviewTime to numeric (handle ISO date strings too)
    df["unixReviewTime"] = pd.to_datetime(df["unixReviewTime"], errors="coerce")
    df["unixReviewTime"] = df["unixReviewTime"].astype("int64") // 10**9

    # Ensure overall is numeric
    df["overall"] = pd.to_numeric(df["overall"], errors="coerce")

    # Drop rows where reviewText is null or empty/whitespace
    null_mask = df["reviewText"].isna() | (df["reviewText"].astype(str).str.strip() == "")
    null_count = int(null_mask.sum())
    if null_count > 0:
        logger.warning("Dropping %d row(s) with null or empty reviewText", null_count)
        df = df[~null_mask].reset_index(drop=True)

    # Drop rows where overall rating is missing
    df = df.dropna(subset=["overall"]).reset_index(drop=True)

    return df
