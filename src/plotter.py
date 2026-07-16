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
