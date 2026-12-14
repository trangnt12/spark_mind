"""Xuất mọi bảng phần B (Q1, kappa, độ nhạy, thời gian, điểm game) ra Markdown, mỗi bảng một file.

Không ghi số cứng: mọi số tính từ bản đóng băng được đưa vào.
"""
from pathlib import Path

import pandas as pd

from . import ai_prompt as ap, config, cv_sensitivity, do_nhay, h2_dataset, h2_kappa, h2_score_export, h2_times
from . import md_table, q1_analysis as q1, q1_raters, q1_sensitivity
from .q1_model import MoHinhQ1

CHU_Q1 = ["Mức dự đoán của Random Forest (0 Thấp, 1 Trung bình, 2 Cao) học trên hướng 1; mốc là mức từ C1-C5.",
          "Đầu ra là năng lực sáng tạo TỰ NHẬN THỨC. Khoảng tin cậy 95%: bootstrap 2000 lần, seed 42.",
          "Hạng phần trăm tính trong cùng đồ vật, trong đúng nhóm đang phân tích."]


def nguon_du_lieu(dl, meta_h1: str) -> list:
    """Dòng đầu mỗi bảng: lấy từ manifest, để biết số này từ bản nào."""
    m = dl.manifest
    loai = "chính thức" if m["chinh_thuc"] else "CHẠY THỬ, không dùng cho đề án"
    return [f"Hướng 2: bản đóng băng mốc {m['moc_cat_gio_vn']} ({loai}). Hướng 1: {meta_h1}.",
            f"Điểm AI: {config.AI_MODEL_MAC_DINH[0]}, prompt {ap.PROMPT_VERSION}; số mục có điểm: {len(dl.diem_ai)}."]


def bang_q1(dl, mo_hinh) -> list:
    """[(tên file, tiêu đề, bảng, ghi chú)] của Q1 và game 2."""
    nhom = q1.bang_nhom(dl, mo_hinh, q1.nhom_q1(dl))
    g2 = ["Game 2 báo riêng: không kỳ vọng tương quan."]
    return [("q1_subjects", "Q1: đối tượng phân tích", q1.phieu_doi_tuong(dl), []),
            ("q1_spearman_main", "Q1: Spearman, bản chính", q1.tuong_quan(nhom), CHU_Q1),
            ("q1_spearman_by_object", "Q1 (phụ): Spearman riêng từng đồ vật", q1.theo_do_vat(nhom), CHU_Q1[:2]),
            ("q1_robustness_human_raters", "Q1 (độ vững): trên mẫu chấm tay", q1_raters.bang(dl, mo_hinh),
             CHU_Q1 + ["Độ linh hoạt và game 3 tính riêng từng người chấm rồi lấy trung bình."]),
            ("q1_by_flag_level", "Q1: ba mức cờ chống gian lận", q1_sensitivity.theo_muc_co(dl, mo_hinh), CHU_Q1[2:]),
            ("game2_summary", "Game 2: mô tả (nhóm Q1)", q1.game2_mo_ta(nhom), g2),
            ("game2_spearman", "Game 2: Spearman (nhóm Q1)", q1.game2_tuong_quan(nhom), g2 + CHU_Q1[:2])]


def bang_khac(dl, sach, t12: Path | None) -> list:
    """Kappa, độ nhạy mô hình, thời gian, điểm game."""
    wording = pd.read_csv(t12, encoding="utf-8-sig") if t12 and t12.exists() else do_nhay.bang_do_nhay(sach)
    return [("kappa_agreement", "Đồng thuận trên mẫu chấm tay", h2_kappa.bang(dl),
             ["Game 1: Cohen's kappa trên A-H, X. Game 3: kappa trọng số bậc hai, bỏ cặp có X.",
              "Điểm AI là điểm chấm toàn bộ (cùng điểm dùng cho Q1)."]),
            ("sensitivity_model_cv", "Độ nhạy mô hình hướng 1 (CV 5x10)", cv_sensitivity.bang(sach),
             ["Cờ, nộp trễ và dán chỉ có ở hướng 2 nên không áp cho bảng này."]),
            ("sensitivity_wording", "Độ nhạy: phiếu câu chữ cũ và mới (CV 5x10)", wording,
             ["Hai nhóm khác cả thời điểm và cách thu nên chênh lệch không quy riêng cho câu chữ."]),
            ("completion_times", "Thời gian hoàn thành hướng 2", h2_times.bang(dl),
             ["Mọi số gồm cả thời gian nghỉ. q1, q3 là tứ phân vị (IQR = q3 - q1)."]),
            ("game_scores_per_person", "Điểm game theo người", h2_score_export.bang(dl),
             ["Định danh bằng mã tham gia, không email. KHÔNG đưa file này lên GitHub hay gửi công khai.",
              "Hạng phần trăm trong bảng này tính trong toàn bộ người trong bảng, trong cùng đồ vật."])]


def xuat(thu_muc_h2, sach_h1, out: Path, meta_h1: str, t12: Path | None = None) -> list:
    """Ghi mọi bảng vào out/. Trả danh sách file đã ghi."""
    dl = h2_dataset.doc(thu_muc_h2)
    mo_hinh, nguon = MoHinhQ1(sach_h1), nguon_du_lieu(dl, meta_h1)
    ds = bang_q1(dl, mo_hinh)
    ds.append(("sensitivity_q1", "Độ nhạy của Q1", q1_sensitivity.bang(dl, mo_hinh),
               CHU_Q1 + ["Mỗi phương án đổi một thứ so với phương án chính. Ngưỡng nhãn và ngưỡng cờ giữ nguyên."]))
    ds += bang_khac(dl, sach_h1, t12)
    kq = [md_table.ghi(out / f"{ten}.md", tieu_de, b, nguon + chu) for ten, tieu_de, b, chu in ds]
    ds[-1][2].to_csv(out / "game_scores_per_person.csv", index=False, encoding="utf-8-sig")
    return kq + [out / "game_scores_per_person.csv"]
