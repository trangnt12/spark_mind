"""Tính ngưỡng chia ba "nhỏ / vừa / lớn" cho mức đóng góp của các câu B4, ghi vào models/do_lon.json.

Cách tính: trên mọi người của bản chính (config.BAN_CHINH), lấy pred_contribs của mô hình XGBoost HỒI QUY B4 đã lưu
(điểm 0-100), lấy giá trị tuyệt đối của 7 câu B4, gộp tất cả (số người x 7 giá trị),
rồi lấy hai phân vị 33.3% và 66.7%. Chạy lại bằng một lệnh:  python scripts/make_contrib_thresholds.py
Bản đóng băng: thêm --du-lieu outputs/freeze/<bản h1> và --out <thư mục đã chạy train_b4.py>.
"""
import json

import _boot  # noqa: F401  (cho phép import sparkmind)
import numpy as np
import xgboost as xgb

from sparkmind import config, model_b4 as B, nguon, predict as P
from sparkmind.cleaning import lay_ban


def tinh_nguong(thu_muc=None, du_lieu=None) -> dict:
    """Trả {'nguong': [t1, t2], ...}. Báo lỗi nếu số dòng khác meta (dữ liệu khác bản đã huấn luyện)."""
    mh = P.nap_mo_hinh(thu_muc)
    ban = lay_ban(nguon.sach_hop_le(du_lieu), config.BAN_CHINH).reset_index(drop=True)
    assert len(ban) == mh["meta"]["so_dong"], "Số dòng khác meta: không phải bản đã huấn luyện"
    X = B.tao_x_b4(ban)
    assert list(X.columns) == mh["meta"]["cot_mo_hinh_theo_thu_tu"], "Thứ tự cột khác meta"
    dm = xgb.DMatrix(X.to_numpy(), feature_names=list(X.columns))
    pc = mh["xgb_reg"].predict(dm, pred_contribs=True)           # (người, 7 câu + 1 giá trị nền)
    gia_tri = np.abs(pc[:, :-1]).ravel()                         # bỏ cột nền, |đóng góp| của 7 câu
    t1, t2 = np.percentile(gia_tri, [100 / 3, 200 / 3])
    return {"nguong": [float(t1), float(t2)], "so_dong": int(len(ban)), "so_gia_tri": int(gia_tri.size),
            "cach_tinh": f"phân vị 33.3% và 66.7% của |pred_contribs| của mô hình HỒI QUY B4 (đơn vị: điểm 0-100) "
                         f"cho 7 câu B4 trên bản '{config.BAN_CHINH}'"}


def main(thu_muc=None, du_lieu=None) -> None:
    kq = tinh_nguong(thu_muc, du_lieu)
    tep = (thu_muc or config.ROOT / "models") / "do_lon.json"
    tep.write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã ghi {tep}:", kq["nguong"])


if __name__ == "__main__":
    a = nguon.tham_so_huan_luyen("Tính ngưỡng nhỏ/vừa/lớn")
    main(a.out, a.du_lieu)
