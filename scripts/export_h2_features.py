"""Xuất 35 đặc trưng và nhãn của người hướng 2 ra các file CSV riêng (CHỈ ĐỌC MongoDB).

  python scripts/export_h2_features.py

Ghi outputs/h2_features.csv (mã ẩn danh + 35 cột) và outputs/h2_labels.csv (mã ẩn danh + muc),
và outputs/h2_flags.csv (mã ẩn danh + in_chinh, in_chat, in_rat_chat: áp luật hướng 1 lên hướng 2, chỉ để đối chiếu).
Chỉ lấy nhãn that, đã hoàn thành, đang dùng AI (A4 = 1 hoặc 2). Không xuất tên, email, IP. Không commit file CSV.
"""
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, h2_export
from sparkmind.db import lay_db

THU_MUC = config.ROOT / "outputs"


def luu(x, y, co, thu_muc) -> None:
    """Ghi ba file CSV (utf-8-sig để Excel đọc được tiếng Việt)."""
    thu_muc.mkdir(parents=True, exist_ok=True)
    x.to_csv(thu_muc / "h2_features.csv", index=False, encoding="utf-8-sig")
    y.to_csv(thu_muc / "h2_labels.csv", index=False, encoding="utf-8-sig")
    co.to_csv(thu_muc / "h2_flags.csv", index=False, encoding="utf-8-sig")


def tom_tat(x, y, co) -> str:
    """Chỉ số đếm: số người xuất, số giá trị thiếu từng cột, phân bố nhãn."""
    dong = [f"Số người xuất: {len(x)}", "Số người thiếu giá trị ở từng cột:"]
    dong += [f"  {cot:<16}{so}" for cot, so in h2_export.so_thieu(x).items()]
    dong.append(f"Nhãn thiếu (muc): {int(y['muc'].isna().sum())}")
    dong.append("Phân bố muc: " + ", ".join(f"{k} = {v}" for k, v in y["muc"].value_counts().items()))
    dong.append("Áp luật hướng 1 lên hướng 2: " + ", ".join(f"{c} = {int(co[c].sum())}" for c in co.columns[1:]))
    return "\n".join(dong)


def main(db=None, thu_muc=THU_MUC) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Git Bash trên Windows cần dòng này để in tiếng Việt
    x, y, co = h2_export.lap_bang(h2_export.doc_nguoi(db if db is not None else lay_db()))
    luu(x, y, co, thu_muc)
    print(tom_tat(x, y, co))
    print(f"Đã lưu h2_features.csv, h2_labels.csv, h2_flags.csv trong {thu_muc}")


if __name__ == "__main__":
    main()
