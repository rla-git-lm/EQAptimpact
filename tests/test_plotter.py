import matplotlib
matplotlib.use("Agg")
import pandas as pd
import pytest
from src.weekly_stats import compute_weekly
from src.plotter import make_figure, survey_week_present


def _weekly():
    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-04", "2026-01-11", "2026-01-18"]),
        "검사항목": ["Glucose", "Glucose", "Glucose"],
        "검사결과": [100.0, 110.0, 120.0],
    })
    return compute_weekly(data)


def test_make_figure_has_median_mean_and_trendlines():
    fig = make_figure(_weekly(), "Glucose", survey_date=None)
    ax = fig.axes[0]
    labels = [ln.get_label() for ln in ax.get_lines()]
    assert any("median" in l for l in labels)
    assert any("mean" in l for l in labels)
    # two data lines + two trendlines = at least 4 lines
    assert len(ax.get_lines()) >= 4
    assert ax.get_title() == "Glucose"


def test_survey_week_present_true_and_false():
    w = _weekly()
    assert survey_week_present(w, "Glucose", "2026-01-13") is True   # week of 01-11
    assert survey_week_present(w, "Glucose", "2026-02-01") is False  # outside range


def test_make_figure_with_survey_date_adds_annotations():
    fig = make_figure(_weekly(), "Glucose", survey_date="2026-01-13")
    ax = fig.axes[0]
    # two arrows (median + mean) -> two annotations
    assert len(ax.texts) >= 2


def test_make_figure_unit_in_title_and_ylabel():
    fig = make_figure(_weekly(), "Glucose", unit="mg/dL")
    ax = fig.axes[0]
    assert ax.get_title() == "Glucose(mg/dL)"
    assert ax.get_ylabel() == "검사결과(mg/dL)"


def test_make_figure_without_unit_omits_parentheses():
    for unit in (None, "", "   "):
        fig = make_figure(_weekly(), "Glucose", unit=unit)
        ax = fig.axes[0]
        assert ax.get_title() == "Glucose"
        assert ax.get_ylabel() == "검사결과"


def test_make_figure_unknown_item_raises():
    with pytest.raises(ValueError):
        make_figure(_weekly(), "Nonexistent", survey_date=None)


def test_make_figure_shows_pvalue_text():
    fig = make_figure(
        _weekly(), "Glucose",
        survey_date="2026-01-13",
        last_acceptable_date="2026-01-04",
        pvalue_info=(0.0345, 3, 4),
    )
    ax = fig.axes[0]
    texts = [t.get_text() for t in ax.texts]
    assert any("Wilcoxon rank-sum" in t and "p = 0.0345" in t for t in texts)


def test_make_figure_marks_last_acceptable_week_with_arrows_not_legend():
    fig = make_figure(
        _weekly(), "Glucose",
        survey_date="2026-01-13",
        last_acceptable_date="2026-01-04",
    )
    ax = fig.axes[0]
    # 마지막 acceptable 주는 화살표 주석(median/mean 값)으로 표시됨
    texts = [t.get_text() for t in ax.texts]
    assert any("마지막 acceptable 주 median=" in t for t in texts)
    assert any("마지막 acceptable 주 mean=" in t for t in texts)
    # 범례(라인 라벨)에는 '마지막 acceptable 주'가 없어야 함
    line_labels = [ln.get_label() for ln in ax.get_lines()]
    assert not any("마지막 acceptable 주" in l for l in line_labels)
