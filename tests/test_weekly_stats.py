import pandas as pd
from src.weekly_stats import week_start_sunday, compute_weekly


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
