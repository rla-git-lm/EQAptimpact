import matplotlib
matplotlib.use("Agg")
import os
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
