"""Báo cáo số liệu: chỉ đọc, không lộ email/mã, chỉ đếm nhãn that. Dùng DB giả (mongomock)."""
import sys
from datetime import datetime
from pathlib import Path

import mongomock
from bson import ObjectId

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import data_report  # noqa: E402
from sparkmind import report_chung as rc  # noqa: E402

LUC = datetime(2026, 12, 3, 20, 0)   # UTC: ở Việt Nam đã sang ngày 4/12


def them_nguoi(db, ten, nhan):
    ma, pid = ObjectId(), ObjectId()
    db.access_codes.insert_one({"_id": ma, "code": f"MA{ten}", "data_label": nhan, "is_used": True, "source": "volunteer"})
    db.participants.insert_one({"_id": pid, "code_id": ma, "data_label": nhan, "source": "volunteer", "consent_version": "v2",
                                "email": f"{ten}@bimat.vn", "ip_hash": "bam_ip", "started_at": LUC, "completed_at": LUC,
                                "flags": ["bi_gian_doan:form_b"], "flag_count": 0})
    db.behavior_answers.insert_one({"participant_id": pid, "data_label": nhan, "a4": "1", **{f"b4_{i}": 3 for i in range(1, 8)}})
    db.self_assessment.insert_one({"participant_id": pid, "data_label": nhan, **{f"c{i}": 3 for i in range(1, 6)}})


def tao_db():
    db = mongomock.MongoClient().spark_mind
    them_nguoi(db, "that", "that")
    them_nguoi(db, "thu", "thu")
    db.survey_form1.insert_one({"_id": "g1", "thoi_gian": datetime(2026, 11, 5), "nguon": "excel_import"})
    db.survey_clean.insert_one({"_id": "g1", "thoi_gian": datetime(2026, 11, 5), "nguon": "excel_import", "dot": "dot3_4-5/11",
                                "data_label": "that", "in_chinh": True, "in_chat": True, "in_rat_chat": False})
    return db


def chup(db):
    return {c: list(db[c].find()) for c in db.list_collection_names()}


def test_chi_doc_va_khong_lo_thong_tin():
    db = tao_db()
    truoc = chup(db)
    bao_cao = data_report.lap_bao_cao(db, rc.gio_vn(LUC))
    assert chup(db) == truoc
    for bi_mat in ("@bimat.vn", "bam_ip", "MAthat", "MAthu"):
        assert bi_mat not in bao_cao


def test_chi_nhan_that_va_ngay_viet_nam():
    ds = rc.nguoi_that(tao_db())
    assert len(ds) == 1 and ds[0]["bat_dau"].day == 4


def test_gia_dinh_goi_luat_lam_sach():
    from sparkmind import report_gia_dinh
    ds = rc.nguoi_that(tao_db())
    co = report_gia_dinh.co_theo_nguoi(ds)[ds[0]["id"]]
    assert co["co_mot_muc_12"] and not co["in_chinh"]
