# 신빙도조사 주간 QC 그래프 프로그램 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 엑셀 검사결과 + 신빙도 조사일을 입력받아 검사항목별 주간(median/mean) 추세 그래프(선형회귀 추세선 + 조사일 주 화살표)와 표를 GUI로 미리보고 저장하는 프로그램을 만든다.

**Architecture:** 순수 로직(data_loader → weekly_stats → plotter → exporter)을 GUI 없이 함수 단위로 구현·테스트하고, 마지막에 tkinter GUI(`app.py`)가 이 함수들을 호출하는 얇은 층으로 연결한다. 로직 모듈은 pytest로 검증하고, GUI는 수동 실행으로 확인한다.

**Tech Stack:** Python 3.14, pandas, matplotlib, numpy, openpyxl, tkinter, pytest

## Global Constraints

- Python 3 표준 실행 (`python app.py`)
- 엑셀 열 이름 고정: `결과일시`, `검사항목`, `검사결과`
- 주(week) 기준: **일요일~토요일** (주 시작일 = 일요일)
- 추세선: **1차 선형회귀(직선)**, numpy `polyfit(deg=1)`
- 비숫자 `검사결과` 및 날짜 파싱 실패 행은 **제외**하고 제외 건수 보고
- 신빙도 조사일이 데이터 주 범위 밖이면 화살표 생략(그래프는 정상 출력)
- 모든 소스는 `src/` 아래, 테스트는 `tests/` 아래

---

## File Structure

- `src/data_loader.py` — 엑셀 로드, 열 검증, 날짜/숫자 파싱·정제
- `src/weekly_stats.py` — 일~토 주 산정, 항목별×주별 median/mean/n 집계
- `src/plotter.py` — 항목별 matplotlib Figure 생성(median/mean 선 + 회귀 추세선 + 조사일 화살표)
- `src/exporter.py` — Figure PNG 저장, 집계표 엑셀 저장
- `src/app.py` — tkinter GUI (파일 선택, 조사일 입력, 항목 선택, 미리보기, 저장)
- `tests/test_data_loader.py`, `tests/test_weekly_stats.py`, `tests/test_plotter.py`, `tests/test_exporter.py`
- `requirements.txt`

---

### Task 1: 프로젝트 스캐폴드 + data_loader

**Files:**
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `src/data_loader.py`
- Create: `tests/__init__.py`
- Test: `tests/test_data_loader.py`

**Interfaces:**
- Consumes: 없음
- Produces:
  - `class LoadResult` — 속성: `data: pandas.DataFrame` (열 `결과일시`[datetime64], `검사항목`[str], `검사결과`[float]), `dropped_count: int`, `items: list[str]`
  - `def load_excel(path: str) -> LoadResult` — 파일 로드·검증·정제. 필수 열 없으면 `MissingColumnsError` 발생
  - `class MissingColumnsError(Exception)` — 속성 `missing: list[str]`

- [ ] **Step 1: requirements.txt 작성**

```
pandas
matplotlib
numpy
openpyxl
pytest
```

- [ ] **Step 2: 실패하는 테스트 작성**

`tests/test_data_loader.py`:

```python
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
```

- [ ] **Step 3: 테스트 실패 확인**

Run: `python -m pytest tests/test_data_loader.py -v`
Expected: FAIL (ModuleNotFoundError: src.data_loader)

- [ ] **Step 4: data_loader 구현**

`src/data_loader.py`:

```python
from dataclasses import dataclass
import pandas as pd

REQUIRED_COLUMNS = ["결과일시", "검사항목", "검사결과"]


class MissingColumnsError(Exception):
    def __init__(self, missing):
        self.missing = missing
        super().__init__(f"필수 열 누락: {', '.join(missing)}")


@dataclass
class LoadResult:
    data: pd.DataFrame
    dropped_count: int
    items: list


def load_excel(path: str) -> LoadResult:
    df = pd.read_excel(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise MissingColumnsError(missing)

    df = df[REQUIRED_COLUMNS].copy()
    total = len(df)

    df["결과일시"] = pd.to_datetime(df["결과일시"], errors="coerce")
    df["검사결과"] = pd.to_numeric(df["검사결과"], errors="coerce")
    df["검사항목"] = df["검사항목"].astype(str)

    cleaned = df.dropna(subset=["결과일시", "검사결과"]).reset_index(drop=True)
    dropped = total - len(cleaned)
    items = sorted(cleaned["검사항목"].unique().tolist())
    return LoadResult(data=cleaned, dropped_count=dropped, items=items)
```

- [ ] **Step 5: 테스트 통과 확인**

Run: `python -m pytest tests/test_data_loader.py -v`
Expected: PASS (3 passed)

- [ ] **Step 6: 커밋**

```bash
git add requirements.txt src/__init__.py src/data_loader.py tests/__init__.py tests/test_data_loader.py
git commit -m "feat: add excel data loader with validation and cleaning"
```

---

### Task 2: weekly_stats (일~토 주 집계)

**Files:**
- Create: `src/weekly_stats.py`
- Test: `tests/test_weekly_stats.py`

**Interfaces:**
- Consumes: `data_loader.LoadResult.data` (DataFrame: `결과일시`[datetime64], `검사항목`[str], `검사결과`[float])
- Produces:
  - `def week_start_sunday(ts: pandas.Timestamp) -> pandas.Timestamp` — 해당 날짜가 속한 주의 일요일(자정) 반환
  - `def compute_weekly(data: pandas.DataFrame) -> pandas.DataFrame` — 열: `검사항목`[str], `week_start`[datetime64, 일요일], `week_end`[datetime64, 토요일], `median`[float], `mean`[float], `n`[int]; `검사항목`, `week_start` 오름차순 정렬

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_weekly_stats.py`:

```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_weekly_stats.py -v`
Expected: FAIL (ModuleNotFoundError: src.weekly_stats)

- [ ] **Step 3: weekly_stats 구현**

`src/weekly_stats.py`:

```python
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
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_weekly_stats.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/weekly_stats.py tests/test_weekly_stats.py
git commit -m "feat: add Sunday-Saturday weekly median/mean aggregation"
```

---

### Task 3: plotter (항목별 그래프)

**Files:**
- Create: `src/plotter.py`
- Test: `tests/test_plotter.py`

**Interfaces:**
- Consumes: `weekly_stats.compute_weekly` 결과 DataFrame; `data_loader` 항목명
- Produces:
  - `def make_figure(weekly: pandas.DataFrame, item: str, survey_date=None) -> matplotlib.figure.Figure` — 지정 항목의 median/mean 선 + 각 선형회귀 추세선 그리고, `survey_date`(파싱 가능한 날짜)가 속한 주가 데이터에 있으면 median·mean 지점에 화살표 annotate. 해당 항목 데이터가 없으면 `ValueError`.
  - `def survey_week_present(weekly: pandas.DataFrame, item: str, survey_date) -> bool` — 조사일 주가 해당 항목 데이터에 존재하는지 여부

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_plotter.py`:

```python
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


def test_make_figure_unknown_item_raises():
    with pytest.raises(ValueError):
        make_figure(_weekly(), "Nonexistent", survey_date=None)
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_plotter.py -v`
Expected: FAIL (ModuleNotFoundError: src.plotter)

- [ ] **Step 3: plotter 구현**

`src/plotter.py`:

```python
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams

# 한글 폰트 (Windows 기본 맑은 고딕) 설정, 없으면 기본값
for _name in ["Malgun Gothic", "AppleGothic", "NanumGothic"]:
    if any(f.name == _name for f in font_manager.fontManager.ttflist):
        rcParams["font.family"] = _name
        break
rcParams["axes.unicode_minus"] = False

from src.weekly_stats import week_start_sunday


def _item_frame(weekly: pd.DataFrame, item: str) -> pd.DataFrame:
    sub = weekly[weekly["검사항목"] == item].sort_values("week_start").reset_index(drop=True)
    if sub.empty:
        raise ValueError(f"검사항목 데이터 없음: {item}")
    return sub


def survey_week_present(weekly: pd.DataFrame, item: str, survey_date) -> bool:
    if survey_date is None:
        return False
    sub = weekly[weekly["검사항목"] == item]
    if sub.empty:
        return False
    target = week_start_sunday(pd.Timestamp(survey_date))
    return bool((sub["week_start"] == target).any())


def _add_trendline(ax, x_idx, y, color, label):
    if len(x_idx) >= 2:
        coeffs = np.polyfit(x_idx, y, 1)
        ax.plot(x_idx, np.polyval(coeffs, x_idx), "--", color=color, label=label)


def make_figure(weekly: pd.DataFrame, item: str, survey_date=None):
    sub = _item_frame(weekly, item)
    x = list(range(len(sub)))
    labels = [d.strftime("%Y-%m-%d") for d in sub["week_start"]]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(x, sub["median"], "-o", color="tab:blue", label="weekly median")
    ax.plot(x, sub["mean"], "-s", color="tab:orange", label="weekly mean")
    _add_trendline(ax, x, sub["median"].values, "tab:blue", "median 추세선")
    _add_trendline(ax, x, sub["mean"].values, "tab:orange", "mean 추세선")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_title(item)
    ax.set_xlabel("주 시작일(일요일)")
    ax.set_ylabel("검사결과")
    ax.legend()

    if survey_date is not None:
        target = week_start_sunday(pd.Timestamp(survey_date))
        match = sub.index[sub["week_start"] == target].tolist()
        if match:
            i = match[0]
            for col, color in [("median", "tab:blue"), ("mean", "tab:orange")]:
                yval = sub[col].iloc[i]
                ax.annotate(
                    f"신빙도 조사주\n{col}={yval:.2f}",
                    xy=(i, yval),
                    xytext=(i, yval + (abs(yval) * 0.1 + 1)),
                    ha="center", color=color,
                    arrowprops=dict(arrowstyle="->", color=color),
                )
    fig.tight_layout()
    return fig
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_plotter.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/plotter.py tests/test_plotter.py
git commit -m "feat: add per-item weekly graph with regression trendline and survey-week arrows"
```

---

### Task 4: exporter (PNG + 엑셀 저장)

**Files:**
- Create: `src/exporter.py`
- Test: `tests/test_exporter.py`

**Interfaces:**
- Consumes: matplotlib Figure; `weekly_stats.compute_weekly` 결과 DataFrame
- Produces:
  - `def save_figure(fig, path: str) -> None` — Figure를 PNG로 저장
  - `def save_table(weekly: pandas.DataFrame, path: str) -> None` — 집계표를 엑셀(.xlsx)로 저장. 검사항목별 시트 분리(시트명 = 항목명, 31자 초과/금지문자는 안전 처리)

- [ ] **Step 1: 실패하는 테스트 작성**

`tests/test_exporter.py`:

```python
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
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `python -m pytest tests/test_exporter.py -v`
Expected: FAIL (ModuleNotFoundError: src.exporter)

- [ ] **Step 3: exporter 구현**

`src/exporter.py`:

```python
import re
import pandas as pd

_INVALID = re.compile(r'[:\\/?*\[\]]')


def _safe_sheet_name(name: str) -> str:
    clean = _INVALID.sub("_", str(name)).strip() or "sheet"
    return clean[:31]


def save_figure(fig, path: str) -> None:
    fig.savefig(path, dpi=150, bbox_inches="tight")


def save_table(weekly: pd.DataFrame, path: str) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        used = set()
        for item, sub in weekly.groupby("검사항목"):
            name = _safe_sheet_name(item)
            base, k = name, 1
            while name in used:
                suffix = f"_{k}"
                name = base[: 31 - len(suffix)] + suffix
                k += 1
            used.add(name)
            sub.drop(columns=["검사항목"]).to_excel(writer, sheet_name=name, index=False)
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `python -m pytest tests/test_exporter.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/exporter.py tests/test_exporter.py
git commit -m "feat: add PNG and per-item excel table exporters"
```

---

### Task 5: app.py (tkinter GUI)

**Files:**
- Create: `src/app.py`
- Create: `run.py` (실행 진입점)

**Interfaces:**
- Consumes: `data_loader.load_excel`, `data_loader.MissingColumnsError`, `weekly_stats.compute_weekly`, `plotter.make_figure`, `plotter.survey_week_present`, `exporter.save_figure`, `exporter.save_table`
- Produces: 실행형 GUI (자동 테스트 없음; 수동 확인)

> GUI는 자동 단위 테스트 대상이 아니다. 로직은 Task 1~4에서 검증되었으므로, 이 태스크는 스모크 실행으로 확인한다.

- [ ] **Step 1: app.py 구현**

`src/app.py`:

```python
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd

from src.data_loader import load_excel, MissingColumnsError
from src.weekly_stats import compute_weekly
from src.plotter import make_figure, survey_week_present
from src.exporter import save_figure, save_table


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("신빙도조사 주간 QC 그래프")
        self.geometry("1000x800")

        self.load_result = None
        self.weekly = None
        self.current_fig = None

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        self.file_var = tk.StringVar(value="선택된 파일 없음")
        ttk.Button(top, text="엑셀 파일 선택", command=self.pick_file).grid(row=0, column=0, padx=5)
        ttk.Label(top, textvariable=self.file_var).grid(row=0, column=1, columnspan=3, sticky="w")

        ttk.Label(top, text="신빙도 조사일 (YYYY-MM-DD):").grid(row=1, column=0, pady=6)
        self.date_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.date_var, width=15).grid(row=1, column=1, sticky="w")

        ttk.Label(top, text="검사항목:").grid(row=1, column=2)
        self.item_var = tk.StringVar()
        self.item_combo = ttk.Combobox(top, textvariable=self.item_var, state="readonly", width=25)
        self.item_combo.grid(row=1, column=3, padx=5)
        self.item_combo.bind("<<ComboboxSelected>>", lambda e: self.render())

        ttk.Button(top, text="분석 실행", command=self.analyze).grid(row=1, column=4, padx=8)
        ttk.Button(top, text="그래프 저장", command=self.save_graph).grid(row=1, column=5, padx=3)
        ttk.Button(top, text="표 저장(엑셀)", command=self.save_table_dialog).grid(row=1, column=6, padx=3)

        self.canvas_frame = ttk.Frame(self)
        self.canvas_frame.pack(fill="both", expand=True)
        self.canvas = None

        self.table_frame = ttk.Frame(self, padding=5)
        self.table_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            self.table_frame,
            columns=("week_start", "week_end", "median", "mean", "n"),
            show="headings", height=8,
        )
        for c, t in [("week_start", "주 시작일"), ("week_end", "주 종료일"),
                     ("median", "median"), ("mean", "mean"), ("n", "n")]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=120, anchor="center")
        self.tree.pack(fill="both", expand=True)

    def pick_file(self):
        path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls")])
        if not path:
            return
        try:
            self.load_result = load_excel(path)
        except MissingColumnsError as e:
            messagebox.showerror("열 누락", f"필수 열이 없습니다: {', '.join(e.missing)}")
            return
        except Exception as e:
            messagebox.showerror("파일 오류", str(e))
            return
        self.file_var.set(path)
        self.item_combo["values"] = self.load_result.items
        if self.load_result.items:
            self.item_combo.current(0)
        msg = f"불러오기 완료. 유효 {len(self.load_result.data)}건"
        if self.load_result.dropped_count:
            msg += f", 제외 {self.load_result.dropped_count}건(비숫자/날짜오류)"
        messagebox.showinfo("불러오기", msg)

    def _survey_date(self):
        s = self.date_var.get().strip()
        if not s:
            return None
        try:
            return pd.Timestamp(s)
        except Exception:
            messagebox.showwarning("날짜 형식", "조사일 형식이 올바르지 않습니다. YYYY-MM-DD")
            return None

    def analyze(self):
        if self.load_result is None:
            messagebox.showwarning("파일 없음", "먼저 엑셀 파일을 선택하세요.")
            return
        self.weekly = compute_weekly(self.load_result.data)
        self.render()

    def render(self):
        if self.weekly is None or not self.item_var.get():
            return
        item = self.item_var.get()
        survey = self._survey_date()
        if survey is not None and not survey_week_present(self.weekly, item, survey):
            messagebox.showinfo("안내", "조사일이 데이터 주 범위 밖이라 화살표는 생략됩니다.")
        try:
            self.current_fig = make_figure(self.weekly, item, survey_date=survey)
        except ValueError as e:
            messagebox.showwarning("데이터 없음", str(e))
            return

        if self.canvas:
            self.canvas.get_tk_widget().destroy()
        self.canvas = FigureCanvasTkAgg(self.current_fig, master=self.canvas_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        for row in self.tree.get_children():
            self.tree.delete(row)
        sub = self.weekly[self.weekly["검사항목"] == item]
        for _, r in sub.iterrows():
            self.tree.insert("", "end", values=(
                r["week_start"].strftime("%Y-%m-%d"),
                r["week_end"].strftime("%Y-%m-%d"),
                f"{r['median']:.2f}", f"{r['mean']:.2f}", int(r["n"]),
            ))

    def save_graph(self):
        if self.current_fig is None:
            messagebox.showwarning("그래프 없음", "먼저 분석을 실행하세요.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png",
                                            filetypes=[("PNG", "*.png")])
        if path:
            save_figure(self.current_fig, path)
            messagebox.showinfo("저장", "그래프를 저장했습니다.")

    def save_table_dialog(self):
        if self.weekly is None:
            messagebox.showwarning("표 없음", "먼저 분석을 실행하세요.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                            filetypes=[("Excel", "*.xlsx")])
        if path:
            save_table(self.weekly, path)
            messagebox.showinfo("저장", "표를 저장했습니다.")


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 실행 진입점 작성**

`run.py`:

```python
from src.app import main

if __name__ == "__main__":
    main()
```

- [ ] **Step 3: import 스모크 확인 (GUI 미표시)**

Run: `python -c "import matplotlib; matplotlib.use('Agg'); import src.app; print('app import ok')"`
Expected: `app import ok`

- [ ] **Step 4: 전체 테스트 실행**

Run: `python -m pytest -v`
Expected: 모든 로직 테스트 PASS

- [ ] **Step 5: 수동 GUI 확인 (사용자)**

사용자가 `python run.py` 실행 → 샘플 엑셀 선택 → 조사일 입력 → 분석 실행 → 그래프/표 확인 → 저장 버튼 동작 확인.

- [ ] **Step 6: 커밋**

```bash
git add src/app.py run.py
git commit -m "feat: add tkinter GUI with preview and save"
```

---

## Self-Review

**Spec coverage:**
- 엑셀 입력·열 고정·정제 → Task 1 ✓
- 신빙도 조사일 입력 → Task 5 (date_var) ✓
- 일~토 주 median/mean → Task 2 ✓
- 항목별 개별 그래프 → Task 3 ✓
- 선형회귀 추세선 → Task 3 `_add_trendline` ✓
- 조사일 주 화살표 → Task 3 annotate ✓
- Weekly Table → Task 2(집계) + Task 5(Treeview 미리보기) ✓
- 화면 미리보기 + 저장 버튼 → Task 5 + Task 4 ✓
- 예외처리(열 누락/범위밖/비숫자) → Task 1, 3, 5 ✓

**Placeholder scan:** 없음 (모든 코드 블록 완성).

**Type consistency:** `LoadResult.data`/`items`/`dropped_count`, `compute_weekly` 열명(`week_start`/`week_end`/`median`/`mean`/`n`), `make_figure`/`survey_week_present`/`save_figure`/`save_table` 시그니처가 태스크 간 일치.
