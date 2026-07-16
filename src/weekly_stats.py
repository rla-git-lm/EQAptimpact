import pandas as pd


def week_start_sunday(ts: pd.Timestamp) -> pd.Timestamp:
    ts = pd.Timestamp(ts).normalize()
    # Monday=0 ... Sunday=6; days since Sunday = (weekday + 1) % 7
    offset = (ts.weekday() + 1) % 7
    return ts - pd.Timedelta(days=offset)


def compute_weekly(data: pd.DataFrame) -> pd.DataFrame:
    df = data.copy()
    df["week_start"] = df["결과일시"].apply(week_start_sunday)
    grouped = (
        df.groupby(["검사항목", "week_start"])["검사결과"]
        .agg(median="median", mean="mean", n="count")
        .reset_index()
    )
    grouped["week_end"] = grouped["week_start"] + pd.Timedelta(days=6)
    grouped = grouped[["검사항목", "week_start", "week_end", "median", "mean", "n"]]
    grouped = grouped.sort_values(["검사항목", "week_start"]).reset_index(drop=True)
    return grouped
