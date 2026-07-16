import matplotlib
matplotlib.use("Agg")
import pandas as pd
from src.weekly_stats import compute_weekly
from src.plotter import make_figure
from src.exporter import save_figure, save_table


def _weekly():
    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-04", "2026-01-11"]),
        "검사항목": ["Glucose", "Na"],
        "검사결과": [100.0, 140.0],
    })
    return compute_weekly(data)


def test_save_figure_creates_png(tmp_path):
    fig = make_figure(_weekly(), "Glucose")
    out = tmp_path / "g.png"
    save_figure(fig, str(out))
    assert out.exists() and out.stat().st_size > 0


def test_save_table_creates_xlsx_with_sheets(tmp_path):
    out = tmp_path / "t.xlsx"
    save_table(_weekly(), str(out))
    assert out.exists()
    sheets = pd.read_excel(str(out), sheet_name=None)
    assert "Glucose" in sheets and "Na" in sheets


def test_save_table_sanitizes_invalid_chars(tmp_path):
    r"""Test that invalid Excel chars (: \ / ? * [ ]) are replaced in sheet names."""
    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-04", "2026-01-11", "2026-01-04"]),
        "검사항목": ["Ca/Mg", "HbA1c[%]", "Glucose"],
        "검사결과": [10.0, 7.0, 100.0],
    })
    weekly = compute_weekly(data)
    out = tmp_path / "sanitize.xlsx"
    save_table(weekly, str(out))

    sheets = pd.read_excel(str(out), sheet_name=None)
    sheet_names = list(sheets.keys())

    # Check that no invalid chars are in any sheet name
    invalid_chars = set(r':\/?*[]')
    for name in sheet_names:
        for char in invalid_chars:
            assert char not in name, f"Sheet name '{name}' contains invalid char '{char}'"


def test_save_table_truncates_long_names(tmp_path):
    """Test that sheet names longer than 31 chars are truncated."""
    long_name = "A" * 50
    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-04", "2026-01-11"]),
        "검사항목": [long_name, "Glucose"],
        "검사결과": [100.0, 100.0],
    })
    weekly = compute_weekly(data)
    out = tmp_path / "truncate.xlsx"
    save_table(weekly, str(out))

    sheets = pd.read_excel(str(out), sheet_name=None)
    sheet_names = list(sheets.keys())

    # All sheet names must be <= 31 chars
    for name in sheet_names:
        assert len(name) <= 31, f"Sheet name '{name}' is {len(name)} chars, exceeds 31"


def test_save_table_deduplicates_collisions(tmp_path):
    """Test that two names with same 31-char prefix are deduplicated with suffixes."""
    # Two names that differ only after char 31
    name1 = "A" * 35 + "1"
    name2 = "A" * 35 + "2"

    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-04", "2026-01-11", "2026-01-04"]),
        "검사항목": [name1, name2, "Glucose"],
        "검사결과": [100.0, 101.0, 102.0],
    })
    weekly = compute_weekly(data)
    out = tmp_path / "collision.xlsx"
    save_table(weekly, str(out))

    sheets = pd.read_excel(str(out), sheet_name=None)
    # Should have 3 sheets: 2 deduplicated variants + Glucose
    assert len(sheets) == 3, f"Expected 3 sheets, got {len(sheets)}: {list(sheets.keys())}"


def test_save_table_drops_item_column_and_preserves_data(tmp_path):
    """Test that 검사항목 column is dropped and median/mean values are correct."""
    # Use same week (2026-01-04 is a Sunday) so values group together
    data = pd.DataFrame({
        "결과일시": pd.to_datetime(["2026-01-04", "2026-01-05", "2026-01-04", "2026-01-06"]),
        "검사항목": ["Glucose", "Glucose", "Na", "Na"],
        "검사결과": [100.0, 110.0, 140.0, 145.0],
    })
    weekly = compute_weekly(data)
    out = tmp_path / "columns.xlsx"
    save_table(weekly, str(out))

    # Read the Glucose sheet specifically
    df = pd.read_excel(str(out), sheet_name="Glucose")

    # Assert 검사항목 is not present
    assert "검사항목" not in df.columns, f"검사항목 should be dropped; columns: {df.columns.tolist()}"

    # Assert expected columns are present
    expected_cols = {"week_start", "week_end", "median", "mean", "n"}
    actual_cols = set(df.columns)
    assert expected_cols.issubset(actual_cols), f"Missing columns. Expected {expected_cols}, got {actual_cols}"

    # Verify median/mean values match expectations (100 and 110 for Glucose in same week)
    # For [100.0, 110.0]: median is 105.0 and mean is 105.0
    assert df["median"].iloc[0] == 105.0, f"Expected median 105.0, got {df['median'].iloc[0]}"
    assert df["mean"].iloc[0] == 105.0, f"Expected mean 105.0, got {df['mean'].iloc[0]}"
