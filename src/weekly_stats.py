import numpy as np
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


def week_values(data: pd.DataFrame, item: str, date) -> np.ndarray:
    """지정 검사항목에서 date가 속한 주(일~토)의 검사결과 원자료 배열을 반환."""
    if date is None:
        return np.array([])
    target = week_start_sunday(pd.Timestamp(date))
    sub = data[data["검사항목"] == item]
    if sub.empty:
        return np.array([])
    weeks = sub["결과일시"].apply(week_start_sunday)
    return sub.loc[weeks == target, "검사결과"].to_numpy()


def ranksum_pvalue(data: pd.DataFrame, item: str, survey_date, last_acceptable_date):
    """신빙도 조사주와 마지막 acceptable 조사주의 검사결과 원자료를
    Wilcoxon rank-sum(=Mann-Whitney) 검정으로 비교.

    반환: (pvalue, n_survey, n_last_acceptable) 또는
          어느 한 주라도 데이터가 없으면 None."""
    if survey_date is None or last_acceptable_date is None:
        return None
    a = week_values(data, item, survey_date)
    b = week_values(data, item, last_acceptable_date)
    if len(a) == 0 or len(b) == 0:
        return None
    from scipy.stats import ranksums
    _, pvalue = ranksums(a, b)
    return (float(pvalue), int(len(a)), int(len(b)))
