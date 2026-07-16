import numpy as np
import pandas as pd
import matplotlib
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


def _week_index(sub: pd.DataFrame, date):
    """sub(항목별 주간표)에서 date가 속한 주의 행 인덱스. 없으면 None."""
    if date is None:
        return None
    target = week_start_sunday(pd.Timestamp(date))
    match = sub.index[sub["week_start"] == target].tolist()
    return match[0] if match else None


def _annotate_week(ax, sub, week_i, prefix, y_median, y_mean, vline_color):
    """지정 주(week_i)에 세로 점선 + median/mean 화살표 라벨(값 표시)을 그린다."""
    n = len(sub)
    ax.axvline(week_i, color=vline_color, ls=":", alpha=0.5)
    # 가장자리 주에서 라벨이 잘리지 않도록 정렬 방향 조정
    if week_i >= n * 2 / 3:
        ha = "right"
    elif week_i <= n / 3:
        ha = "left"
    else:
        ha = "center"
    for col, color, ly in [("median", "tab:blue", y_median),
                           ("mean", "tab:orange", y_mean)]:
        yval = sub[col].iloc[week_i]
        ax.annotate(
            f"{prefix} {col}={yval:.2f}",
            xy=(week_i, yval), xytext=(week_i, ly),
            ha=ha, va="bottom", color=color, fontsize=9,
            arrowprops=dict(arrowstyle="->", color=color),
        )


def make_figure(weekly: pd.DataFrame, item: str, survey_date=None,
                last_acceptable_date=None, pvalue_info=None, unit=None):
    sub = _item_frame(weekly, item)
    x = list(range(len(sub)))
    labels = [d.strftime("%Y-%m-%d") for d in sub["week_start"]]

    # 단위는 선택 입력 — 있으면 제목/축 라벨에 '(단위)'로 표기
    unit = (unit or "").strip()
    suffix = f"({unit})" if unit else ""

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(x, sub["median"], "-o", color="tab:blue", label="weekly median")
    ax.plot(x, sub["mean"], "-s", color="tab:orange", label="weekly mean")
    _add_trendline(ax, x, sub["median"].values, "tab:blue", "median 추세선")
    _add_trendline(ax, x, sub["mean"].values, "tab:orange", "mean 추세선")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_title(f"{item}{suffix}")
    ax.set_xlabel("주 시작일(일요일)")
    ax.set_ylabel(f"검사결과{suffix}")

    # 데이터 위쪽에 라벨용 여백(headroom) 확보 → 라벨이 곡선과 겹치지 않도록
    ymin = min(sub["median"].min(), sub["mean"].min())
    ymax = max(sub["median"].max(), sub["mean"].max())
    span = (ymax - ymin) or (abs(ymax) or 1.0)
    ax.set_ylim(ymin - span * 0.10, ymax + span * 0.62)

    # 마지막 acceptable 조사주: 화살표 라벨(median/mean 값) — 데이터 바로 위쪽 여백
    last_i = _week_index(sub, last_acceptable_date)
    if last_i is not None:
        _annotate_week(ax, sub, last_i, "마지막 acceptable 주",
                       ymax + span * 0.16, ymax + span * 0.28, "tab:green")

    # 신빙도 조사주: 화살표 라벨(median/mean 값) — 위쪽 여백 상단
    survey_i = _week_index(sub, survey_date)
    if survey_i is not None:
        _annotate_week(ax, sub, survey_i, "신빙도 조사주",
                       ymax + span * 0.42, ymax + span * 0.54, "tab:red")

    # 범례는 축 바깥(오른쪽)에 배치해 데이터/라벨과 겹치지 않도록 함
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0),
              borderaxespad=0, fontsize=8)

    # p-value 박스: 축 바깥 오른쪽 여백(범례 아래)에 배치해 데이터/라벨과 분리
    if pvalue_info is not None:
        pvalue, n_survey, n_last = pvalue_info
        ax.text(
            1.01, 0.55,
            "Wilcoxon rank-sum\n"
            f"p = {pvalue:.4f}\n"
            f"신빙도 조사주 n={n_survey}\n"
            f"vs 마지막 acceptable\n주 n={n_last}",
            transform=ax.transAxes, va="top", ha="left", fontsize=8,
            bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.9),
        )

    # 오른쪽 20%를 범례 공간으로 확보
    fig.tight_layout(rect=[0, 0, 0.80, 1])
    return fig
