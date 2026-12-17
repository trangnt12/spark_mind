"""Ghi một bảng pandas ra file Markdown (không cần thư viện tabulate). Mỗi file một bảng."""
from pathlib import Path

import pandas as pd

TRONG = "—"   # không có số (thiếu dữ liệu)


def _o(v) -> str:
    """Một ô: số thực làm tròn 3 chữ số, trống thì gạch ngang, chữ thì tránh vỡ bảng."""
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return TRONG
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v).replace("|", "\\|").replace("\n", " ")


def bang_md(bang: pd.DataFrame) -> str:
    dong = ["| " + " | ".join(map(str, bang.columns)) + " |", "|" + "---|" * len(bang.columns)]
    dong += ["| " + " | ".join(_o(v) for v in r) + " |" for r in bang.itertuples(index=False, name=None)]
    if not len(bang):
        dong.append("\nChưa có dữ liệu cho bảng này.")
    return "\n".join(dong)


def ghi(duong: Path, tieu_de: str, bang: pd.DataFrame, ghi_chu: list) -> Path:
    """ghi_chu: các dòng giải thích đặt dưới tiêu đề."""
    duong.parent.mkdir(parents=True, exist_ok=True)
    dau = [f"# {tieu_de}", ""] + [f"- {c}" for c in ghi_chu]
    duong.write_text("\n".join(dau) + "\n\n" + bang_md(bang) + "\n", encoding="utf-8")
    return duong
