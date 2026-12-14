"""Bản đóng băng dữ liệu (mốc cắt, thứ tự, SHA-256, không email) và test hồi quy trên 460 form Excel cũ.

Số kỳ vọng ở đây là số HIỆN TẠI của file Excel cũ (không đổi khi đóng băng dữ liệu mới).
"""
import sys
from datetime import datetime
from pathlib import Path

import mongomock
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sparkmind import config, do_nhay, freeze, freeze_load, model_b4 as B, modeling as M, nguon  # noqa: E402
from sparkmind.cleaning import clean, lay_ban  # noqa: E402
from sparkmind.db import df_sang_docs  # noqa: E402
from sparkmind.loaders import doc_excel  # noqa: E402

can_excel = pytest.mark.skipif(not config.RAW_EXCEL.exists(), reason="chưa có data/raw/data_raw.xlsx")
MOC = "2026-12-20 23:59"


def db_h1(docs):
    db = mongomock.MongoClient()["spark-test"]
    db[config.COL_RAW].insert_many(docs)
    return db


def test_h1_moc_cat_thu_tu_va_sha(tmp_path):
    gio = [datetime(2026, 12, 20, 23, 59, 59), datetime(2026, 12, 21, 0, 0), datetime(2026, 9, 1, 8, 0)]
    db = db_h1([{"_id": f"f{i}", "thoi_gian": t, "A1": "Lớp 9", "nguon": "google_form"} for i, t in enumerate(gio)])
    tm = freeze.dong_bang(db, "h1", MOC, tmp_path, chay_luc=datetime(2026, 12, 23, 8, 0))
    m = freeze_load.doc_manifest(tm)
    assert freeze_load.doc_h1(tm)["_id"].tolist() == ["f2", "f0"]           # theo thời gian, bỏ form sau mốc
    assert m["so_bo_sau_moc"] == 1 and m["chinh_thuc"] and m["tep"]["survey_form1.jsonl"]["so_dong"] == 2
    tep = tm / "survey_form1.jsonl"
    tep.write_bytes(tep.read_bytes().replace(b"L\xe1", b"l\xe1"))          # sửa một chữ
    with pytest.raises(ValueError, match="SHA-256"):
        freeze_load.doc_h1(tm)


def test_truoc_moc_hoac_chay_thu_thi_khong_chinh_thuc(tmp_path):
    db = db_h1([{"_id": "a", "thoi_gian": datetime(2026, 9, 1)}])
    som = freeze.dong_bang(db, "h1", MOC, tmp_path, chay_luc=datetime(2026, 12, 14, 8, 0))
    thu = freeze.dong_bang(db, "h1", MOC, tmp_path, chay_thu=True, chay_luc=datetime(2026, 12, 23, 8, 0))
    for tm in (som, thu):
        assert tm.name.startswith("TEST_") and not freeze_load.doc_manifest(tm)["chinh_thuc"]


def db_h2():
    """Hai người: một hoàn thành kịp hạn, một hoàn thành sau hạn; một người bắt đầu sau hạn."""
    db = mongomock.MongoClient()["spark-test"]
    kip, tre = datetime(2026, 12, 20, 10, 0), datetime(2026, 12, 22, 17, 0)    # giờ UTC; 17:00 UTC = 00:00 VN ngày 23/12
    for i, (bat_dau, xong) in enumerate([(kip, kip), (kip, tre), (tre, tre)]):
        pid = f"p{i}"
        db.access_codes.insert_one({"_id": f"c{i}", "code": f"MA{i}"})
        db.participants.insert_one({"_id": pid, "code_id": f"c{i}", "started_at": bat_dau, "completed_at": xong,
                                    "email": "bi_mat@example.com", "ip_hash": "abc", "school_name": "Trường X"})
        db.behavior_answers.insert_one({"participant_id": pid, "a4": "1"})
        db.game_responses.insert_one({"participant_id": pid, "game": 1, "submitted_at": xong})
        db.rating_items.insert_one({"participant_id": pid, "item_code": f"G1-{i}"})
        db.ai_scores.insert_one({"item_code": f"G1-{i}"})
    return db


def test_h2_moc_cat_va_khong_lo_thong_tin(tmp_path):
    tm = freeze.dong_bang(db_h2(), "h2", "2026-12-22 23:59", tmp_path, chay_thu=True)
    nguoi = freeze_load.doc_bang(tm, "participants")
    assert [p["_id"] for p in nguoi] == ["p0", "p1"] and [p["ma_tham_gia"] for p in nguoi] == ["MA0", "MA1"]
    assert nguoi[0]["completed_at"] and nguoi[1]["completed_at"] is None
    assert [g["participant_id"] for g in freeze_load.doc_bang(tm, "game_responses")] == ["p0"]
    assert [a["item_code"] for a in freeze_load.doc_bang(tm, "ai_scores")] == ["G1-0", "G1-1"]
    chu = "".join(f.read_text(encoding="utf-8") for f in tm.iterdir())
    assert "bi_mat@example.com" not in chu and "Trường X" not in chu and "ip_hash" not in chu
    assert [x[1]["_id"] for x in freeze_load.doc_nguoi_h2(tm)] == ["p0"]    # chỉ người hoàn thành kịp hạn


@pytest.fixture(scope="module")
def ban_excel(tmp_path_factory):
    """Đưa Excel vào database giả rồi đóng băng: trả (bảng Excel đã làm sạch, bảng từ bản đóng băng đã làm sạch)."""
    goc = doc_excel(nguon="excel_import")
    docs = df_sang_docs(goc)[::-1]                              # đảo thứ tự để kiểm việc sắp theo thời gian
    tm = freeze.dong_bang(db_h1(docs), "h1", MOC, tmp_path_factory.mktemp("db"), chay_thu=True)
    return clean(goc), clean(freeze_load.doc_h1(tm))


@can_excel
def test_hoi_quy_du_lieu_dong_bang_trung_excel(ban_excel):
    excel, dong_bang = ban_excel
    assert dong_bang["_id"].tolist() == excel["_id"].tolist()
    assert nguon.so_dong_cac_ban(dong_bang) == {"chinh": 361, "chat": 297, "rat_chat": 231}
    cot = M.DAC_TRUNG + ["muc", "diem_sang_tao", "dot"]
    pd.testing.assert_frame_equal(dong_bang[cot], excel[cot], check_dtype=False)


@can_excel
@pytest.mark.parametrize("ban,rf,xgb", [("chat", 0.658925, 0.627976), ("chinh", 0.676710, None), ("rat_chat", 0.632113, None)])
def test_hoi_quy_so_mo_hinh(ban_excel, ban, rf, xgb):
    """CV 5x10 trên bản đóng băng của dữ liệu cũ phải ra đúng macro-F1 đang dùng."""
    b = lay_ban(ban_excel[1], ban).reset_index(drop=True)
    X, (y, _) = M.tao_dac_trung(b), M.tao_nhan(b)
    ten = ["Random Forest"] + (["XGBoost"] if xgb else [])
    mh = {k: v for k, v in M.tao_mo_hinh_phan_loai(M._cot_so(X)).items() if k in ten}
    ma = {}
    f = M.chay_cv(X, y, mh, M.tao_cac_lan_chia(y), "lop", ma_tran=ma).groupby("mo_hinh")["macro_f1"].mean()
    assert f["Random Forest"] == pytest.approx(rf, abs=1e-6)
    if xgb:
        assert f["XGBoost"] == pytest.approx(xgb, abs=1e-6)
    assert ma["Random Forest"].sum(axis=1).tolist() == (np.bincount(y) * M.N_LAP).tolist()


@can_excel
def test_hoi_quy_mo_hinh_b4(ban_excel):
    b = lay_ban(ban_excel[1], "chat").reset_index(drop=True)
    cv = B.do_cv(B.tao_x_b4(b), *M.tao_nhan(b))
    so = {k: v["tb"] for nhom in ("phan_loai", "hoi_quy") for k, v in cv[nhom].items()}
    assert so == pytest.approx({"macro_f1": 0.632668, "acc": 0.628271, "bal_acc": 0.638933,
                                "r2": 0.477310, "mae": 10.556021}, abs=1e-6)


@can_excel
def test_do_nhay_chia_nhom_cau_chu(ban_excel):
    """Toàn bộ 460 phiếu cũ thuộc nhóm câu chữ cũ; phiếu từ 20/11 thuộc nhóm mới; khoảng giữa không thuộc nhóm nào."""
    sach = ban_excel[1]
    assert len(do_nhay.chia_nhom(sach)[do_nhay.NHOM_CU]) == len(sach)
    assert len(do_nhay.chia_nhom(sach)[do_nhay.NHOM_MOI]) == 0
    gio = pd.DataFrame({"thoi_gian": [datetime(2026, 11, 5, 23, 59), datetime(2026, 11, 10), datetime(2026, 11, 20)]})
    nhom = do_nhay.chia_nhom(gio)
    assert [len(nhom[do_nhay.NHOM_CU]), len(nhom[do_nhay.NHOM_MOI])] == [1, 1]
