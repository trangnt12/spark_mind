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


def test_pilot_ngay_bat_dau_va_ban_dong_y_tinh_tu_du_lieu():
    from sparkmind import report_luu_y as ly
    def n(gio, source="hired_team"):
        return {"source": source, "bat_dau": gio}
    ds = [n(datetime(2026, 11, 25, 21, 35)), n(datetime(2026, 11, 26, 23, 15)), n(datetime(2026, 11, 26, 23, 16)),
          n(datetime(2026, 11, 28, 17, 47)), n(datetime(2026, 11, 20, 8, 0), "volunteer"),
          n(datetime(2026, 12, 3, 9, 0)), n(None)]   # volunteer, hired_team sau ngày mở thu, thiếu giờ: không tính là pilot
    assert "Pilot bắt đầu ngày 25/11" in ly._ngay_pilot(ds) and "4 người hired_team" in ly._ngay_pilot(ds)
    assert "bản A: 2 người, bản B: 2 người, bản C: 0 người" in ly._dong_y_pilot(ds)
    assert "bản C: 1 người" in ly._dong_y_pilot([n(datetime(2026, 11, 28, 21, 11))])
    assert "Không có người" in ly._ngay_pilot([])


def test_bao_cao_khong_con_hai_cau_sai():
    bao_cao = data_report.lap_bao_cao(tao_db(), rc.gio_vn(LUC))
    assert "Văn bản đồng ý của pilot" in bao_cao
    assert "trước hai lần cập nhật" not in bao_cao and "ghi nhóm pilot làm từ" not in bao_cao


def test_dong_ai_cham_duoc_dem_ca_nguoi_xac_nhan_lai():
    from sparkmind import report_co_mau
    db = tao_db()
    db.participants.update_one({"data_label": "that"}, {"$set": {"consent_version": "v1"}})
    ten = "**AI chấm được (v2, hoặc v1 đã xác nhận lại) và hoàn thành**"
    assert f"| {ten} | 0 | 0 | 0 |" in report_co_mau.muc_5(db, rc.nguoi_that(db))
    db.participants.update_one({"data_label": "that"}, {"$set": {"consent_reconfirmed": {"version": "v2"}}})
    sau = report_co_mau.muc_5(db, rc.nguoi_that(db))
    assert f"| {ten} | 1 | 0 | 1 |" in sau and "| - trong đó là v1 đã xác nhận lại | 1 | 0 | 1 |" in sau
