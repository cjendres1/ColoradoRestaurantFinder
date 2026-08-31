"""
Initial Colorado restaurant acquisition pipeline.

Purpose:
    Run a broad collection of web searches for Colorado restaurants,
    preserve the raw search results, remove exact duplicates, and write
    the results to Parquet for inspection.

This is an acquisition/discovery script only.
It does NOT attempt to determine whether a result is a valid restaurant.

Output:
    data/raw/restaurant_search_results.parquet
"""

from pathlib import Path
from datetime import datetime, timezone
import time

import pandas as pd
from duckduckgo_search import DDGS


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

OUTPUT_DIR = Path("data/raw")
OUTPUT_FILE = OUTPUT_DIR / "restaurant_search_results.parquet"

RESULTS_PER_QUERY = 50
PAUSE_SECONDS = 2

# Start broad. We will expand/refine this after inspecting the results.
SEARCH_QUERIES = [
    # Statewide
    "restaurants in Colorado",
    "Colorado restaurants",
    "best restaurants in Colorado",
    "Colorado dining",
    "Colorado restaurant guide",
    "restaurants Colorado USA",

    # Geographic regions
    "restaurants in Northern Colorado",
    "restaurants in Southern Colorado",
    "restaurants in Western Colorado",
    "restaurants in Eastern Colorado",
    "restaurants in Colorado mountain towns",

    # Major population centers
    "restaurants in Denver Colorado",
    "restaurants in Colorado Springs Colorado",
    "restaurants in Aurora Colorado",
    "restaurants in Fort Collins Colorado",
    "restaurants in Lakewood Colorado",
    "restaurants in Thornton Colorado",
    "restaurants in Arvada Colorado",
    "restaurants in Westminster Colorado",
    "restaurants in Pueblo Colorado",
    "restaurants in Centennial Colorado",
    "restaurants in Boulder Colorado",
    "restaurants in Greeley Colorado",
    "restaurants in Longmont Colorado",
    "restaurants in Loveland Colorado",
    "restaurants in Grand Junction Colorado",
    "restaurants in Broomfield Colorado",
    "restaurants in Castle Rock Colorado",

    # Restaurant categories / cuisines
    "Mexican restaurants Colorado",
    "Italian restaurants Colorado",
    "Chinese restaurants Colorado",
    "Japanese restaurants Colorado",
    "Thai restaurants Colorado",
    "Indian restaurants Colorado",
    "Korean restaurants Colorado",
    "Vietnamese restaurants Colorado",
    "Mediterranean restaurants Colorado",
    "Middle Eastern restaurants Colorado",
    "seafood restaurants Colorado",
    "steakhouses Colorado",
    "pizza restaurants Colorado",
    "BBQ restaurants Colorado",
    "vegetarian restaurants Colorado",
    "vegan restaurants Colorado",

    # Discovery-oriented searches
    "independent restaurants Colorado",
    "local restaurants Colorado",
    "family owned restaurants Colorado",
    "new restaurants Colorado",
]


# ---------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------

def search_query(query: str, max_results: int = RESULTS_PER_QUERY):
    """
    Execute one web search and return raw results.
    """

    rows = []

    with DDGS() as ddgs:
        results = ddgs.text(
            query,
            region="us-en",
            safesearch="moderate",
            timelimit=None,
            max_results=max_results,
        )

        for rank, result in enumerate(results, start=1):
            rows.append(
                {
                    "query": query,
                    "result_rank": rank,
                    "title": result.get("title"),
                    "snippet": result.get("body"),
                    "url": result.get("href"),
                }
            )

    return rows


# ---------------------------------------------------------------------
# Main acquisition process
# ---------------------------------------------------------------------

def acquire_restaurants():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    acquisition_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    acquisition_timestamp = datetime.now(timezone.utc)

    all_results = []

    print("=" * 70)
    print("COLORADO RESTAURANT ACQUISITION")
    print("=" * 70)
    print(f"Queries: {len(SEARCH_QUERIES)}")
    print(f"Results/query: {RESULTS_PER_QUERY}")
    print()

    for i, query in enumerate(SEARCH_QUERIES, start=1):

        print(
            f"[{i:02d}/{len(SEARCH_QUERIES):02d}] "
            f"{query}"
        )

        try:
            results = search_query(query)

            for result in results:
                result["acquisition_id"] = acquisition_id
                result["acquisition_timestamp"] = acquisition_timestamp

            all_results.extend(results)

            print(f"       Results: {len(results)}")

        except Exception as exc:

            print(f"       ERROR: {exc}")

        # Avoid hammering the search service.
        time.sleep(PAUSE_SECONDS)

    # -----------------------------------------------------------------
    # Create DataFrame
    # -----------------------------------------------------------------

    df = pd.DataFrame(all_results)

    if df.empty:
        raise RuntimeError("No search results were returned.")

    # -----------------------------------------------------------------
    # Preserve raw text
    # -----------------------------------------------------------------

    df["raw_text"] = (
        df["title"].fillna("")
        + " "
        + df["snippet"].fillna("")
    ).str.strip()

    # -----------------------------------------------------------------
    # Exact duplicate removal
    #
    # Do NOT perform fuzzy/entity deduplication yet.
    # That belongs to a later processing stage.
    # -----------------------------------------------------------------

    before = len(df)

    df = df.drop_duplicates(
        subset=["url"],
        keep="first",
    ).reset_index(drop=True)

    after = len(df)

    print()
    print(f"Raw results:       {before:,}")
    print(f"Unique URLs:       {after:,}")
    print(f"Exact duplicates:  {before - after:,}")

    # -----------------------------------------------------------------
    # Save
    # -----------------------------------------------------------------

    df.to_parquet(
        OUTPUT_FILE,
        index=False,
    )

    print()
    print(f"Saved: {OUTPUT_FILE}")
    print()

    # -----------------------------------------------------------------
    # Basic inspection
    # -----------------------------------------------------------------

    print("Results by query:")
    print(
        df.groupby("query")
        .size()
        .sort_values(ascending=False)
        .to_string()
    )

    print()
    print("Sample results:")
    print(
        df[
            [
                "query",
                "result_rank",
                "title",
                "snippet",
                "url",
            ]
        ]
        .head(30)
        .to_string(index=False)
    )

    return df


if __name__ == "__main__":
    acquire_restaurants()
    