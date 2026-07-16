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
