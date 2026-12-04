"""Kiểm chứng ngoài mẫu: dùng mô hình hướng 1 đã lưu dự đoán mức của người hướng 2.

  python scripts/export_h2_features.py   # xuất ba file CSV trước
  python scripts/validate_h2.py          # in bảng và lưu outputs/h2_validation.md

Chỉ đọc file CSV và models/, không đọc hay ghi MongoDB. Không huấn luyện lại mô hình.
"""
import sys

import pandas as pd

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, h2_predict, h2_validate

THU_MUC = config.ROOT / "outputs"


def bao_cao(kq: pd.DataFrame, meta: dict) -> str:
    dong = ["# Kiểm chứng ngoài mẫu: mô hình hướng 1 trên người hướng 2", "",
            f"- Mô hình: XGBoost đủ biến, ngày {meta['ngay']}, học trên {meta['ten_ban_du_lieu']}, n = {meta['so_dong']}. Không huấn luyện lại.",
            "- Biến đầu ra: mức năng lực sáng tạo TỰ NHẬN THỨC (từ C1-C5).",
            "- Ba bản: áp luật hướng 1 lên hướng 2 (cleaning.clean). Chỉ lọc người được kiểm chứng, mô hình giữ nguyên.",
            "- Đường cơ sở: macro-F1 cao nhất khi đoán một mức duy nhất cho tất cả.",
            "- Mẫu rất nhỏ: chênh lệch vài phần trăm có thể chỉ do một, hai người.", "",
            "| Bản | Nhóm | n | macro-F1 | balanced accuracy | accuracy | cơ sở macro-F1 |", "|---|---|---|---|---|---|---|"]
    for r in kq.itertuples():
        dong.append(f"| {r.ban} | {r.nhom} | {r.n} | {r.macro_f1:.3f} | {r.bal_acc:.3f} | {r.acc:.3f} | {r.co_so_macro_f1:.3f} |")
    return "\n".join(dong) + "\n"


def main(thu_muc=THU_MUC) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    x, y, co = (pd.read_csv(thu_muc / f"h2_{ten}.csv", encoding="utf-8-sig") for ten in ("features", "labels", "flags"))
    chu = bao_cao(h2_validate.bang_ket_qua(h2_validate.gop(x, y, co)), h2_predict.doc_meta())
    (thu_muc / "h2_validation.md").write_text(chu, encoding="utf-8")
    print(chu)
    print(f"Đã lưu: {thu_muc / 'h2_validation.md'}")


if __name__ == "__main__":
    main()
