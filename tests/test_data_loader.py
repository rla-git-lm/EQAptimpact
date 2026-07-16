import pandas as pd
import pytest
from src.data_loader import load_excel, MissingColumnsError


def _write_xlsx(path, rows):
    pd.DataFrame(rows).to_excel(path, index=False)


def test_load_valid_file_parses_and_reports_items(tmp_path):
    p = tmp_path / "in.xlsx"
    _write_xlsx(p, [
        {"결과일시": "2026-01-04", "검사항목": "Glucose", "검사결과": 100},
        {"결과일시": "2026-01-05", "검사항목": "Na", "검사결과": 140},
    ])
    result = load_excel(str(p))
    assert list(result.data.columns) == ["결과일시", "검사항목", "검사결과"]
    assert str(result.data["결과일시"].dtype).startswith("datetime64")
    assert result.data["검사결과"].dtype == float
    assert set(result.items) == {"Glucose", "Na"}
    assert result.dropped_count == 0


def test_non_numeric_and_bad_date_rows_are_dropped_and_counted(tmp_path):
    p = tmp_path / "in.xlsx"
    _write_xlsx(p, [
        {"결과일시": "2026-01-04", "검사항목": "Glucose", "검사결과": 100},
        {"결과일시": "2026-01-05", "검사항목": "Glucose", "검사결과": "코멘트"},  # non-numeric
        {"결과일시": "안된날짜", "검사항목": "Glucose", "검사결과": 90},          # bad date
    ])
    result = load_excel(str(p))
    assert len(result.data) == 1
    assert result.dropped_count == 2


def test_missing_columns_raises(tmp_path):
    p = tmp_path / "in.xlsx"
    _write_xlsx(p, [{"결과일시": "2026-01-04", "값": 1}])
    with pytest.raises(MissingColumnsError) as exc:
        load_excel(str(p))
    assert "검사항목" in exc.value.missing
    assert "검사결과" in exc.value.missing
