import numpy as np
import pandas as pd
from src.weekly_stats import (
    week_start_sunday,
    compute_weekly,
    week_values,
    ranksum_pvalue,
)


def test_week_start_sunday_maps_days_correctly():
    # 2026-01-04 is a Sunday
    assert week_start_sunday(pd.Timestamp("2026-01-04")) == pd.Timestamp("2026-01-04")
    # Wednesday 2026-01-07 -> previous Sunday 2026-01-04
    assert week_start_sunday(pd.Timestamp("2026-01-07")) == pd.Timestamp("2026-01-04")
    # Saturday 2026-01-10 -> same week Sunday 2026-01-04
    assert week_start_sunday(pd.Timestamp("2026-01-10")) == pd.Timestamp("2026-01-04")
    # Sunday 2026-01-11 -> new week
    assert week_start_sunday(pd.Timestamp("2026-01-11")) == pd.Timestamp("2026-01-11")


def test_compute_weekly_groups_and_aggregates():
    data = pd.DataFrame({
        "결과일시": pd.to_datetime([
            "2026-01-04", "2026-01-06", "2026-01-10",  # week of 01-04, Glucose
            "2026-01-11",                               # week of 01-11, Glucose
        ]),
        "검사항목": ["Glucose", "Glucose", "Glucose", "Glucose"],
        "검사결과": [100.0, 200.0, 300.0, 50.0],
    })
    out = compute_weekly(data)
    wk1 = out[out["week_start"] == pd.Timestamp("2026-01-04")].iloc[0]
    assert wk1["median"] == 200.0
    assert wk1["mean"] == 200.0
    assert wk1["n"] == 3
    assert wk1["week_end"] == pd.Timestamp("2026-01-10")
    wk2 = out[out["week_start"] == pd.Timestamp("2026-01-11")].iloc[0]
    assert wk2["n"] == 1
    assert wk2["median"] == 50.0


def test_compute_weekly_sorted_by_item_then_week():
    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-11", "2026-01-04"]),
        "검사항목": ["Na", "Na"],
        "검사결과": [1.0, 2.0],
    })
    out = compute_weekly(data)
    assert list(out["week_start"]) == [pd.Timestamp("2026-01-04"), pd.Timestamp("2026-01-11")]


def _two_week_data():
    # week of 2026-01-04 (Glucose): 100,102,104 ; week of 2026-01-11 (Glucose): 130,132,134
    return pd.DataFrame({
        "결과일시": pd.to_datetime([
            "2026-01-04", "2026-01-06", "2026-01-08",
            "2026-01-11", "2026-01-13", "2026-01-15",
        ]),
        "검사항목": ["Glucose"] * 6,
        "검사결과": [100.0, 102.0, 104.0, 130.0, 132.0, 134.0],
    })


def test_week_values_returns_raw_values_of_that_week():
    data = _two_week_data()
    vals = week_values(data, "Glucose", "2026-01-13")  # week of 01-11
    assert sorted(vals.tolist()) == [130.0, 132.0, 134.0]


def test_week_values_empty_when_date_none_or_no_data():
    data = _two_week_data()
    assert len(week_values(data, "Glucose", None)) == 0
    assert len(week_values(data, "Glucose", "2026-03-01")) == 0  # week with no data


def test_ranksum_pvalue_compares_two_weeks():
    data = _two_week_data()
    result = ranksum_pvalue(data, "Glucose", survey_date="2026-01-13",
                            last_acceptable_date="2026-01-04")
    assert result is not None
    pvalue, n_survey, n_last = result
    assert n_survey == 3 and n_last == 3
    assert 0.0 <= pvalue <= 1.0


def test_ranksum_pvalue_none_when_a_date_missing_or_empty_week():
    data = _two_week_data()
    assert ranksum_pvalue(data, "Glucose", None, "2026-01-04") is None
    assert ranksum_pvalue(data, "Glucose", "2026-01-13", "2026-03-01") is None
