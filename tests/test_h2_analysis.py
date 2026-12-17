"""Phần B: Spearman + bootstrap, Q1, độ nhạy, kappa, thời gian, xuất bảng. Dữ liệu giả, đóng băng từ database giả."""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import mongomock
import numpy as np
import pandas as pd
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "src"))

from sparkmind import config, freeze, h2_dataset, h2_kappa, h2_report, h2_score_export, h2_times, md_table  # noqa: E402
from sparkmind import q1_analysis as q1, q1_model, q1_raters, q1_sensitivity  # noqa: E402
from sparkmind.spearman_ci import spearman_ci  # noqa: E402

T0 = datetime(2026, 12, 10, 8, 0)
NHOM = "ABCDEFGH"


def them_nguoi(db, i: int) -> None:
    """Người thứ i: trôi chảy 1-4 ý, mức C tăng theo i % 3. p0 bị cờ, p1 nộp trễ, p2 chưa cho phép AI."""
    pid, muc = f"p{i}", i % 3
    db.access_codes.insert_one({"_id": f"c{i}", "code": f"MA{i:02d}"})
    db.participants.insert_one({"_id": pid, "code_id": f"c{i}", "data_label": "that", "grade": "12" if i == 3 else "8",
                                "gender": "1", "started_at": T0, "completed_at": T0 + timedelta(minutes=20),
                                "consent_version": "v1" if i == 2 else "v2", "flag_count": 1 if i == 0 else 0,
                                "email": "bi_mat@example.com"})
    db.behavior_answers.insert_one({"participant_id": pid, "data_label": "that", "a4": "1", "duration_sec": 60 + i,
                                    **{f"b4_{k}": 1 + (muc + k + i // 3) % 5 for k in range(1, 8)}})
    db.self_assessment.insert_one({"participant_id": pid, "data_label": "that",
                                   "thoi_gian_cau": {"tong_ms": 20000, "an_tab_ms": 10000},
                                   **{f"c{k}": ((3, 2), (3, 4), (4, 5))[muc][k > 1] for k in range(1, 6)}})
    them_bai(db, pid, i, muc)


def them_bai(db, pid: str, i: int, muc: int) -> None:
    chung = {"participant_id": pid, "data_label": "that", "submitted_at": T0, "paste_count": 0}
    y = [f"làm việc số {k}" for k in range(1 + muc + i % 2)]
    db.game_responses.insert_one({"_id": f"{pid}-1", "game": 1, "prompt_id": "g1_gach" if i % 2 else "g1_chai",
                                  "duration_sec": 100 + i, "over_time": i == 1, "answer": {"ideas": y}, **chung})
    db.game_responses.insert_one({"_id": f"{pid}-2", "game": 2, "duration_sec": 50, "answer": {"score": i % 6}, **chung})
    th = [{"tinh_huong_id": t, "noi_dung": "ý"} for t in ("g3_t1", "g3_t2")]
    db.game_responses.insert_one({"_id": f"{pid}-3", "game": 3, "duration_sec": 200, "answer": {"tinh_huong": th}, **chung})
    for k in range(len(y)):
        them_diem_ai(db, f"{pid}-1", f"y{k}", {"nhom": NHOM[k]})
    for t in ("g3_t1", "g3_t2"):
        them_diem_ai(db, f"{pid}-3", t, dict.fromkeys(("them_y_moi", "khac_goc", "kha_thi"), 1 + muc + i % 2))


def them_diem_ai(db, bai: str, khoa: str, diem: dict) -> None:
    db.ai_scores.insert_one({"item_code": f"TB:{bai}:{khoa}", "nguon": "toan_bo", "response_id": bai, "khoa": khoa,
                             "status": "ok", "model": config.AI_MODEL_MAC_DINH[0], "prompt_version": "v1", "scores": diem})


def them_mau_cham(db, ids: list) -> None:
    """Mẫu chấm tay: mọi ý và ô của các người trong ids; hai người chấm cho điểm trùng AI."""
    db.rating_batches.insert_one({"name": "that_1", "data_label": "that", "raters": ["rater_a", "rater_b"]})
    for a in list(db.ai_scores.find()):
        pid, game = a["response_id"].split("-")
        if pid in ids:
            ma = f"G{game}-{a['item_code']}"
            db.rating_items.insert_one({"item_code": ma, "participant_id": pid, "game": int(game), "data_label": "that",
                                        "nguon_khoa": a["khoa"], "rating_batch": "that_1"})
            for r in ("rater_a", "rater_b"):
                db.ratings.insert_one({"item_code": ma, "rater": r, "hoan_tat": True, "diem": a["scores"]})


@pytest.fixture(scope="module")
def ban_h2(tmp_path_factory):
    db = mongomock.MongoClient()["spark-test"]
    for i in range(30):
        them_nguoi(db, i)
    them_mau_cham(db, [f"p{i}" for i in range(4, 16)])
    return freeze.dong_bang(db, "h2", "2026-12-22 23:59", tmp_path_factory.mktemp("h2"), chay_thu=True)


class MoHinhGia:
    """Thay Random Forest: mức dự đoán = mức theo số thứ tự người."""
    def du_doan(self, x, ban, bo_nen=False):
        return {p: int(p[1:]) % 3 for p in x.index}


def test_spearman_bootstrap():
    a = list(range(40))
    kq = spearman_ci(a, [v + (v % 7) for v in a])
    assert kq["n"] == 40 and kq["ci_thap"] <= kq["rho"] <= kq["ci_cao"] <= 1
    assert kq == spearman_ci(a, [v + (v % 7) for v in a])          # cùng seed cùng kết quả
    assert np.isnan(spearman_ci([1, 1, 1], [1, 2, 3])["rho"]) and spearman_ci([1, None], [1, 2])["n"] == 1


def test_nhom_q1_can_ai_cham_du_va_thuoc_ban(ban_h2):
    dl = h2_dataset.doc(ban_h2)
    nhom = q1.nhom_q1(dl)
    assert "p2" not in nhom and len(nhom) == 29                    # p2 chưa cho phép AI
    del dl.diem_ai[("p5-1", "y0")]                                 # thiếu một điểm thì không tính người đó
    assert "p5" not in q1.nhom_q1(dl)


def test_q1_bang_va_hang_tinh_trong_nhom(ban_h2):
    dl = h2_dataset.doc(ban_h2)
    b = q1.bang_nhom(dl, MoHinhGia(), q1.nhom_q1(dl))
    hang = b.groupby("do_vat")["g1_troi_chay"].rank(pct=True)
    assert (b["g1_troi_chay_hang"] == hang).all() and {"du_doan", "muc_c"} <= set(b.columns)
    kq = q1.tuong_quan(b)
    assert len(kq) == 6 and (kq["n"] == 29).all() and (kq["rho"] > 0).all()
    assert set(q1.theo_do_vat(b)["do_vat"]) == {"Viên gạch", "Chai nhựa rỗng"}


def test_do_nhay_moi_phuong_an_loai_dung_nguoi(ban_h2):
    dl = h2_dataset.doc(ban_h2)
    so = {ten: len(ts["ids"]) for ten, ts in q1_sensitivity.cac_phuong_an(dl)}
    assert so[q1_sensitivity.CHINH] == 29 and so["Bỏ người có từ 1 cờ"] == 28 and so["Bỏ người có từ 2 cờ"] == 29
    assert so["Bỏ mã A1 = 12"] == 28
    kq = q1_sensitivity.bang(dl, MoHinhGia())
    tre = kq[(kq["phuong_an"] == "Bỏ bài nộp trễ hoặc có dán") & (kq["bien"] == "Mốc C1-C5")].set_index("diem")["n"]
    assert tre.iloc[0] == 28 and tre.iloc[2] == 29                  # chỉ bỏ bài game 1 nộp trễ của p1
    assert q1_sensitivity.theo_muc_co(dl, MoHinhGia())["so_nguoi"].tolist() == [28, 1, 0]


def test_kappa_va_mau_cham_tay(ban_h2):
    dl = h2_dataset.doc(ban_h2)
    assert dl.nguoi_cham == ["rater_a", "rater_b"]
    k = h2_kappa.bang(dl)
    assert set(k["cap_so_sanh"]) == {"Người chấm 1 - Người chấm 2", "AI - Người chấm 1", "AI - Người chấm 2"}
    assert (k["ty_le_dong_y"] == 1).all() and len(k) == 12 and "rater_a" not in k.to_string()
    tc = q1_raters.bang(dl, MoHinhGia())
    nguoi, ai = (g.reset_index(drop=True) for _, g in tc.groupby("nguon_diem", sort=False))
    pd.testing.assert_series_equal(nguoi["rho"], ai["rho"])        # người chấm trùng AI thì rho trùng
    assert (tc["n"] == 12).all()


def test_thoi_gian_gom_ca_luc_nghi(ban_h2):
    t = h2_times.bang(h2_dataset.doc(ban_h2)).set_index("phan")
    assert t.at["Khảo sát phần C", "trung_vi_giay"] == 30 and t.at["Game 3", "trung_vi_giay"] == 200
    assert t.at["Cả lượt (từ lúc bắt đầu đến lúc hoàn thành)", "trung_vi_phut"] == 20


def test_bang_diem_dung_ma_tham_gia_khong_email(ban_h2):
    b = h2_score_export.bang(h2_dataset.doc(ban_h2))
    assert b["ma_tham_gia"].tolist()[:2] == ["MA00", "MA01"] and "bi_mat" not in b.to_string()
    assert b.set_index("ma_tham_gia").at["MA02", "thuoc_nhom_q1"] == "không"


def test_xuat_moi_bang_mot_file_khi_chua_co_diem_ai(tmp_path, monkeypatch):
    """Trước khi chạy AI chấm (và chưa rút mẫu): vẫn xuất đủ bảng, ghi rõ chưa có dữ liệu."""
    db = mongomock.MongoClient()["spark-test"]
    for i in range(3):
        them_nguoi(db, i)
    db.ai_scores.delete_many({})
    tm = freeze.dong_bang(db, "h2", "2026-12-22 23:59", tmp_path, chay_thu=True)
    monkeypatch.setattr(h2_report.cv_sensitivity, "bang", lambda s: pd.DataFrame())
    monkeypatch.setattr(h2_report.do_nhay, "bang_do_nhay", lambda s: pd.DataFrame())
    monkeypatch.setattr(q1_model.MoHinhQ1, "du_doan", lambda self, x, ban, bo_nen=False: {p: 0 for p in x.index})
    ds = h2_report.xuat(tm, None, tmp_path / "md", "giả")
    assert len(ds) == 14 and all(f.exists() for f in ds)
    chu = (tmp_path / "md" / "q1_spearman_main.md").read_text(encoding="utf-8")
    assert "CHẠY THỬ" in chu and "số mục có điểm: 0" in chu


def test_bang_md_an_toan_voi_o_trong_va_dau_gach():
    chu = md_table.bang_md(pd.DataFrame({"a": ["x|y", None], "b": [0.12345, np.nan]}))
    assert "x\\|y" in chu and "0.123" in chu and md_table.TRONG in chu
