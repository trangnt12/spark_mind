"""Phần chữ diễn giải của notebook 04 (SHAP), ĐỌC SỐ từ các bảng T6, T10, T11 vừa xuất."""
from .dien_giai import CANH_BAO, _doc, _theo


def _y_thu_tu(b, nhan: dict) -> str:
    t = _doc(b, "T10_shap_importance_clf_strict.csv")
    dau = {m: t[t["mo_hinh"] == m].sort_values("hang")["bien"].head(8).tolist() for m in ("xgb_clf", "rf_clf")}
    ten = lambda ds: ", ".join(nhan.get(x, x) for x in ds)
    return (f"**8 biến đứng đầu.** XGBoost: {ten(dau['xgb_clf'])}. Random Forest: {ten(dau['rf_clf'])}. "
            "Các câu B4 tương quan với nhau nên SHAP chia công giữa chúng: chỉ nên nói về cả nhóm.")


def _y_chieu(b) -> str:
    d = _theo(b, "T10_shap_direction_B4_strict.csv", "bien")
    phan = [f"{c}: Cao {d.loc[c, 'rho_gia_tri_SHAP_Cao']:+.2f}, Thấp {d.loc[c, 'rho_gia_tri_SHAP_Thap']:+.2f}"
            for c in ("B4_3", "B4_6")]
    return ("**B4_3, B4_6 là câu tiêu cực.** Tương quan giữa giá trị gốc và SHAP (XGBoost): " + "; ".join(phan) +
            ". Số dương ở mức Cao nghĩa là ngược kỳ vọng nội dung, phù hợp giả thuyết xu hướng trả lời chung (chưa kiểm chứng).")


def _y_on_dinh(b, nhan: dict) -> str:
    t = _doc(b, "T11_shap_rank_stability_strict.csv")
    t = t[t["mo_hinh"] == "xgb_clf"].sort_values("hang_tb").head(3)
    phan = [f"{nhan.get(r.bien, r.bien)} (hạng {r.hang_p2_5:.0f} đến {r.hang_p97_5:.0f})" for r in t.itertuples()]
    return ("**Độ ổn định (XGBoost, 50 lần chia).** Ba biến hạng cao nhất: " + "; ".join(phan) +
            ". Biến ngoài B4 có hạng dao động rộng, không diễn giải từng biến.")


def _y_so_sanh(b) -> str:
    phan = [f"{r.so_sanh} ({r.mo_hinh}): {r.spearman:.2f}"
            for r in _doc(b, "T11b_shap_spearman_strict.csv").itertuples()]
    return "**Spearman của thứ hạng biến.** " + "; ".join(phan) + "."


def ket_luan_shap(thu_muc_bang, nhan: dict) -> str:
    """Markdown cho mục E của notebook 04."""
    b = thu_muc_bang
    f1 = _theo(b, "T6_cv_classification_strict.csv")["macro_f1_tb"]
    y = [_y_thu_tu(b, nhan),
         "**SHAP mô tả mô hình, không phải nguyên nhân.** Không viết \"dùng AI để phản biện làm tăng sáng tạo\"; "
         "chỉ viết \"mô hình dự đoán mức Cao khi người trả lời đồng ý mạnh với B4_4\".",
         _y_chieu(b), _y_on_dinh(b, nhan), _y_so_sanh(b),
         f"**Khi báo cáo:** không dùng macro-F1 đo trên chính dữ liệu huấn luyện; số đáng tin là macro-F1 kiểm định chéo "
         f"(XGBoost {f1['XGBoost']:.3f}, Random Forest {f1['Random Forest']:.3f})."]
    return CANH_BAO + "\n".join(f"{i}. {t}" for i, t in enumerate(y, 1))
