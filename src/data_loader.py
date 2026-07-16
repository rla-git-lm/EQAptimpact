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
    df["검사결과"] = pd.to_numeric(df["검사결과"], errors="coerce").astype(float)
    df["검사항목"] = df["검사항목"].astype(str)

    cleaned = df.dropna(subset=["결과일시", "검사결과"]).reset_index(drop=True)
    dropped = total - len(cleaned)
    items = sorted(cleaned["검사항목"].unique().tolist())
    return LoadResult(data=cleaned, dropped_count=dropped, items=items)
