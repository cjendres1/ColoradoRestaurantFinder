from pathlib import Path
import pandas as pd


INPUT_FILE = Path(
    "data/raw/restaurant_search_results.parquet"
)


def main():

    df = pd.read_parquet(INPUT_FILE)

    print("=" * 80)
    print("COLORADO RESTAURANT SEARCH RESULTS")
    print("=" * 80)

    print(f"Rows: {len(df):,}")
    print(f"Queries: {df['query'].nunique():,}")
    print(f"Unique URLs: {df['url'].nunique():,}")
    print()

    print("RESULTS BY QUERY")
    print("-" * 80)

    query_summary = (
        df.groupby("query")
        .agg(
            results=("url", "count"),
            unique_domains=("url", lambda x: x.str.extract(
                r"https?://(?:www\.)?([^/]+)"
            )[0].nunique()),
        )
        .sort_values("results", ascending=False)
    )

    print(query_summary.to_string())

    print()
    print("TOP SEARCH RESULTS")
    print("-" * 80)

    display_columns = [
        "query",
        "result_rank",
        "title",
        "snippet",
        "url",
    ]

    print(
        df[display_columns]
        .head(100)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
