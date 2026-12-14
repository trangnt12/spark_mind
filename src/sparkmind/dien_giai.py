"""Phần chữ diễn giải của notebook 03, ĐỌC SỐ từ các bảng kết quả vừa xuất (không viết cứng số nào).

Câu chữ nhận xét (hơn, kém, gần bằng) được viết theo kết quả đã biết; đổi dữ liệu thì phải đọc lại xem còn đúng không.
"""
from pathlib import Path

import pandas as pd

CANH_BAO = ("*Số trong phần này lấy tự động từ các bảng vừa xuất. Câu nhận xét đi kèm phải đọc lại "
            "mỗi khi chạy trên dữ liệu mới.*\n\n")


def _doc(thu_muc, ten: str) -> pd.DataFrame:
    return pd.read_csv(Path(thu_muc) / ten, encoding="utf-8-sig")


def _theo(thu_muc, ten: str, cot_khoa: str = "mo_hinh") -> pd.DataFrame:
    return _doc(thu_muc, ten).set_index(cot_khoa)


def _y_mo_hinh(b) -> str:
    f1 = _theo(b, "T6_cv_classification_strict.csv")["macro_f1_tb"]
    hq = _theo(b, "T6_cv_regression_strict.csv")
    xao = _doc(b, "T6_permutation_check_strict.csv")["macro_f1_tb"]
    return (f"**Mô hình và đường cơ sở (bản chính).** Macro-F1: Logistic {f1['Logistic']:.3f}, XGBoost {f1['XGBoost']:.3f}, "
            f"Random Forest {f1['Random Forest']:.3f}; luôn đoán mức phổ biến {f1['Dummy phổ biến nhất']:.3f}, "
            f"đoán theo tỉ lệ {f1['Dummy theo tỉ lệ']:.3f}. Khoảng 95% chỉ để tham khảo vì các fold không độc lập hoàn toàn. "
            f"Hồi quy phụ: R2 XGBoost {hq.loc['XGBoost', 'r2_tb']:.3f}, Random Forest {hq.loc['Random Forest', 'r2_tb']:.3f}; "
            f"MAE {hq.loc['XGBoost', 'mae_tb']:.1f} và {hq.loc['Random Forest', 'mae_tb']:.1f} điểm. "
            f"Xáo trộn nhãn: macro-F1 {xao.min():.3f} đến {xao.max():.3f}.")


def _y_nhom_bien(b) -> str:
    t9 = _theo(b, "T9_ablation_strict.csv", "cau_hinh")["macro_f1 Random Forest"]
    c6 = _doc(b, "T6c_with_C6_strict.csv")["thay_doi"]
    return (f"**Nhóm biến (T9, Random Forest, macro-F1).** Đủ biến {t9['Đủ biến']:.3f}; chỉ B4 {t9['Chỉ có B4']:.3f}; "
            f"bỏ B4 {t9['Bỏ B4']:.3f}; bỏ B1/B3/B6/B7 {t9['Bỏ B1/B3/B6/B7']:.3f}; bỏ B2 và B5 {t9['Bỏ B2 và B5']:.3f}; "
            f"chỉ thông tin nền {t9['Chỉ thông tin nền']:.3f}. Thêm C6_so (phân tích bổ sung) đổi macro-F1 "
            f"từ {c6.min():+.3f} đến {c6.max():+.3f}.")


def _y_dot1(b) -> str:
    f1 = _doc(b, "T7_lobo_classification_strict.csv")
    r2 = _doc(b, "T7_lobo_regression_strict.csv")
    f1 = f1[f1["dot_thu"] == "dot1_rai_rac"].set_index("mo_hinh")
    r2 = r2[r2["dot_thu"] == "dot1_rai_rac"].set_index("mo_hinh")
    if "Random Forest" not in f1.index:
        return "**Nhóm tự nhiên (dot1).** Quá ít dòng, không tính chỉ số."
    return (f"**Nhóm tự nhiên (dot1, chỉ {int(f1.loc['Random Forest', 'n_thu'])} dòng).** Giữ lại dot1: macro-F1 Random Forest "
            f"{f1.loc['Random Forest', 'macro_f1']:.3f}, dummy theo tỉ lệ {f1.loc['Dummy theo tỉ lệ', 'macro_f1']:.3f}, "
            f"R2 hồi quy Random Forest {r2.loc['Random Forest', 'r2']:.3f}. Một lần thử trên ít người nên chưa kết luận được.")


def _y_ban_khac(b) -> str:
    rong = _theo(b, "T6b_cv_classification_main.csv")["macro_f1_tb"]
    chat = _theo(b, "T6b_cv_classification_very_strict.csv")["macro_f1_tb"]
    return (f"**Hai bản còn lại (Random Forest, macro-F1).** Bản rộng {rong['Random Forest']:.3f}; bản rất chặt "
            f"{chat['Random Forest']:.3f} (chỉ đối chiếu vì bộ lọc dùng B4_3, B4_4). Không so trực tiếp số giữa các bản.")


def _y_cau_chu(b) -> str:
    t = _doc(b, "T12_sensitivity_wording.csv")
    t = t[(t["ban"] == "chat") & (t["mo_hinh"] == "Random Forest")].set_index("nhom")
    phan = [f"{ten}: n = {int(t.loc[k, 'n'])}, macro-F1 {t.loc[k, 'macro_f1']:.3f}"
            for k, ten in (("cau_chu_cu", "câu chữ cũ"), ("cau_chu_moi", "câu chữ mới")) if k in t.index]
    if not phan:
        return "**Theo phiên bản câu chữ (T12).** Chưa đủ dòng để chạy riêng từng nhóm."
    return ("**Theo phiên bản câu chữ (T12, bản chính, Random Forest).** " + "; ".join(phan) +
            ". Hai nhóm khác cả thời điểm và cách thu, nên chênh lệch không quy được riêng cho câu chữ.")


def ket_luan_mo_hinh(thu_muc_bang) -> str:
    """Markdown cho mục H của notebook 03."""
    b = thu_muc_bang
    y = [_y_mo_hinh(b), _y_nhom_bien(b),
         "**Xu hướng trả lời chung (giả thuyết).** B4 và điểm sáng tạo đều tự đánh giá, cùng một lần trả lời; "
         "kết quả chỉ nói về liên hệ dự đoán, không nói về nguyên nhân.",
         _y_dot1(b), _y_ban_khac(b), _y_cau_chu(b),
         "**Giới hạn cần ghi vào báo cáo:** biến đầu ra là năng lực sáng tạo **tự nhận thức**; đầu vào cũng tự khai "
         "trong cùng một bảng hỏi; mẫu nhỏ; không dò tham số; chỉ mô tả khả năng dự đoán."]
    return CANH_BAO + "\n".join(f"{i}. {t}" for i, t in enumerate(y, 1))
