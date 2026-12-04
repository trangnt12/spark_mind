"""Báo cáo CHỈ ĐỌC: độ tin cậy nội tại của thang tự đánh giá tư duy sáng tạo C1–C5.

Hướng 1 đọc từ data/raw/data_raw.xlsx (đúng cách notebook 02). Hướng 2 chỉ đọc self_assessment trên MongoDB,
chỉ lấy các trường c1..c5 và data_label. Không ghi MongoDB, không in thông tin cá nhân.

  python scripts/cronbach_alpha.py                # cả hai hướng
  python scripts/cronbach_alpha.py --khong-mongo  # chỉ hướng 1, không cần mạng

Kết quả: outputs/cronbach_alpha.csv và outputs/cronbach_alpha.md
"""
import argparse
import sys
from datetime import datetime

import pandas as pd

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, reliability
from sparkmind.cleaning import clean, lay_ban
from sparkmind.columns import CC
from sparkmind.db import lay_db
from sparkmind.loaders import doc_excel
from sparkmind.research_store import COL_TU_DANH_GIA

MIN_N_TIN_CAY = 30   # dưới số này thì cảnh báo là quá ít để tin
TEN_BAN = {"chinh": "Bản rộng (khóa chinh): người dùng AI, đủ dữ liệu, bỏ form chọn một mức cho cả 12 câu",
           "chat": "Bản chính của báo cáo (khóa chat): bản rộng, bỏ thêm form chọn một mức riêng cho khối B hoặc khối C",
           "rat_chat": "Bản rất chặt (khóa rat_chat): bản chính, bỏ thêm form mâu thuẫn (B4_3 và B4_4 cùng từ 4 trở lên)"}


def tap_huong1() -> list:
    """[(mã tập, mô tả, bảng C1–C5)] cho bản đầy đủ và ba bản đã làm sạch."""
    sach = clean(doc_excel())
    ra = [("h1_day_du", "Hướng 1 đầy đủ: mọi phản hồi trong file Excel gốc, chưa lọc", sach[CC])]
    for ban, mo_ta in TEN_BAN.items():
        ra.append((f"h1_{ban}", mo_ta, lay_ban(sach, ban)[CC]))
    return ra


def doc_huong2(db) -> tuple:
    """Chỉ ĐỌC self_assessment. Trả (bảng C1–C5 của dữ liệu thật, số bản ghi bị loại theo nhãn thu/pilot)."""
    truong = {"_id": 0, "data_label": 1, **{c.lower(): 1 for c in CC}}
    docs = list(db[COL_TU_DANH_GIA].find({}, truong))
    that = [d for d in docs if (d.get("data_label") or config.NHAN_MAC_DINH) == "that"]
    loai = pd.Series([d["data_label"] for d in docs if d not in that], dtype=object).value_counts().to_dict()
    bang = pd.DataFrame(that, columns=[c.lower() for c in CC]).apply(pd.to_numeric, errors="coerce")
    bang.columns = CC
    return bang, loai


def tap_huong2() -> tuple:
    """Trả (danh sách tập hướng 2, ghi chú). Lỗi kết nối chỉ in TÊN lỗi, không in chi tiết (có thể lộ chuỗi kết nối)."""
    try:
        bang, loai = doc_huong2(lay_db())
    except Exception as e:  # noqa: BLE001
        return [], f"KHÔNG đọc được hướng 2 từ MongoDB (lỗi {type(e).__name__})."
    mo_ta = f"Hướng 2: dữ liệu thật (data_label = that hoặc thiếu nhãn), đọc ngày {datetime.now():%d/%m/%Y %H:%M}"
    ghi_chu = "Hướng 2, số bản ghi bị loại vì là dữ liệu thử: " + (
        ", ".join(f"{k} = {v}" for k, v in loai.items()) or "không có") + "."
    return [("h2_that", mo_ta, bang)], ghi_chu


def dong_csv(ma: str, mo_ta: str, kq: dict) -> list:
    """Bảng dài: mỗi dòng một (tập, câu). Cột 'tap' tách riêng các bản, không được gộp."""
    chung = {"tap": ma, "mo_ta": mo_ta, **{k: kq[k] for k in
             ("n_tong", "n", "n_bo", "alpha", "ci_duoi", "ci_tren", "omega")},
             "canh_bao": f"n<{MIN_N_TIN_CAY}, quá ít để tin" if kq["n"] < MIN_N_TIN_CAY else "",
             "hat_ngau_nhien": reliability.HAT_NGAU_NHIEN, "so_lan_bootstrap": reliability.SO_LAN_BOOTSTRAP}
    if kq["tung_cau"] is None:
        return [chung]
    return [{**chung, **r} for r in kq["tung_cau"].to_dict("records")]


def muc_md(mo_ta: str, kq: dict) -> list:
    """Một mục Markdown cho một tập (mỗi bản một bảng riêng)."""
    ra = [f"## {mo_ta}", "",
          f"Tổng {kq['n_tong']} bản ghi; dùng n = {kq['n']} người trả lời đủ 5 câu; bỏ {kq['n_bo']} người thiếu câu.", ""]
    if kq["n"] < MIN_N_TIN_CAY:
        ra += [f"**CẢNH BÁO: n = {kq['n']} < {MIN_N_TIN_CAY}, quá ít để tin các con số dưới đây.**", ""]
    if kq["tung_cau"] is None:
        return ra + ["Không tính được (quá ít người hoặc điểm không khác nhau).", ""]
    ra += [f"- Cronbach's alpha = **{kq['alpha']:.3f}** (KTC 95%: {kq['ci_duoi']:.3f} đến {kq['ci_tren']:.3f})",
           f"- Omega McDonald (một nhân tố) = {kq['omega']:.3f}", "",
           "| Câu | Trung bình | Độ lệch chuẩn | Item-total hiệu chỉnh | Alpha khi bỏ câu |",
           "|---|---|---|---|---|"]
    for r in kq["tung_cau"].itertuples():
        ra.append(f"| {r.cau} | {r.trung_binh:.2f} | {r.do_lech_chuan:.2f} | {r.item_total_hieu_chinh:.3f} "
                  f"| {r.alpha_khi_bo_cau:.3f} |")
    return ra + [""]


def cau_keo_xuong(ket_qua: list) -> str:
    """Câu nào bỏ đi thì alpha TĂNG, xét từng tập đủ lớn; kèm câu có item-total thấp nhất."""
    ra = []
    for ma, kq in ket_qua:
        if kq["tung_cau"] is None or kq["n"] < MIN_N_TIN_CAY:
            continue
        t = kq["tung_cau"]
        tang = t[t["alpha_khi_bo_cau"] > kq["alpha"]]["cau"].tolist()
        yeu = t.loc[t["item_total_hieu_chinh"].idxmin(), "cau"]
        ra.append(f"{ma}: {', '.join(tang) if tang else 'không câu nào'} (item-total thấp nhất: {yeu})")
    return "; ".join(ra)


def giai_thich(ket_qua: list) -> list:
    """Năm dòng giải thích bằng tiếng Việt đơn giản."""
    return ["## Cách đọc", "",
            "1. Alpha đo 5 câu C1–C5 (năng lực sáng tạo TỰ NHẬN THỨC) có trả lời \"đi cùng nhau\" không; nó không cho biết thang có đo đúng điều cần đo.",
            "2. Quy ước thường dùng: từ 0.7 là chấp nhận được, từ 0.8 là tốt, dưới 0.6 là yếu; khoảng tin cậy càng rộng thì càng ít chắc chắn.",
            "3. Item-total hiệu chỉnh dưới khoảng 0.3 là câu ít ăn khớp; alpha khi bỏ câu CAO hơn alpha chung nghĩa là câu đó kéo alpha xuống.",
            f"4. Câu kéo alpha xuống (bỏ đi thì alpha tăng): {cau_keo_xuong(ket_qua)}.",
            "5. Bản chính và rất chặt đã loại người chọn một mức cho cả khối C (kiểu trả lời làm alpha cao giả), nên alpha thấp hơn bản rộng một phần do cách lọc.",
            ""]


def ghi_ket_qua(tap: list, ghi_chu: str) -> list:
    """Tính từng tập, ghi CSV và Markdown vào outputs/. Trả [(mã tập, kết quả)]."""
    ket_qua, dong, muc = [], [], []
    for ma, mo_ta, bang in tap:
        kq = reliability.phan_tich(bang)
        ket_qua.append((ma, kq))
        dong += dong_csv(ma, mo_ta, kq)
        muc += muc_md(mo_ta, kq)
    dau = ["# Độ tin cậy nội tại của thang tự đánh giá tư duy sáng tạo (C1–C5)", "",
           "Tái lập: `python scripts/cronbach_alpha.py`. Chỉ lấy người trả lời đủ 5 câu (không điền thế).",
           f"Khoảng tin cậy 95%: bootstrap phân vị, {reliability.SO_LAN_BOOTSTRAP} lần, hạt ngẫu nhiên {reliability.HAT_NGAU_NHIEN}.",
           ghi_chu, ""]
    thu_muc = config.ROOT / "outputs"
    thu_muc.mkdir(exist_ok=True)
    pd.DataFrame(dong).round(4).to_csv(thu_muc / "cronbach_alpha.csv", index=False, encoding="utf-8-sig")
    (thu_muc / "cronbach_alpha.md").write_text("\n".join(dau + giai_thich(ket_qua) + muc), encoding="utf-8")
    return ket_qua


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--khong-mongo", action="store_true", help="bỏ qua hướng 2, không kết nối MongoDB")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")   # để Git Bash trên Windows in được tiếng Việt
    h2, ghi_chu = ([], "Hướng 2: bỏ qua (--khong-mongo).") if a.khong_mongo else tap_huong2()
    for ma, kq in ghi_ket_qua(tap_huong1() + h2, ghi_chu):
        canh_bao = f"  CẢNH BÁO: n < {MIN_N_TIN_CAY}, quá ít để tin" if kq["n"] < MIN_N_TIN_CAY else ""
        print(f"{ma:<14} n={kq['n']:<4} bỏ={kq['n_bo']:<3} alpha={kq['alpha']:.3f} "
              f"[{kq['ci_duoi']:.3f}; {kq['ci_tren']:.3f}] omega={kq['omega']:.3f}{canh_bao}")
    print(ghi_chu)
    print("Đã ghi outputs/cronbach_alpha.csv và outputs/cronbach_alpha.md")


if __name__ == "__main__":
    main()
