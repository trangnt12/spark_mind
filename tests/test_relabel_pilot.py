"""Kiểm tra đổi nhãn pilot -> that: chỉ người pilot đã hoàn thành, không đụng nhãn khác, idempotent, cần sao lưu và xác nhận.
Dùng DB giả (mongomock); không chạm MongoDB thật."""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import mongomock
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import relabel_pilot_to_that as script  # noqa: E402
from sparkmind import backup, config, relabel_pilot as rp  # noqa: E402

XONG = datetime(2026, 11, 29, 10)
CON = ("behavior_answers", "self_assessment", "game_responses")


def them_nguoi(db, ten, nhan, xong, ma_dung=True, lo="pilot_1"):
    """Một người + mã + dữ liệu con + điểm. Có cờ và thời gian để kiểm tra không bị mất."""
    db.access_codes.insert_one({"_id": f"ma_{ten}", "code": ten, "data_label": nhan, "is_used": ma_dung, "batch": lo})
    db.participants.insert_one({"_id": ten, "code_id": f"ma_{ten}", "data_label": nhan, "completed_at": XONG if xong else None,
                                "flags": ["lam_qua_nhanh:form_b"], "flag_count": 1, "started_at": XONG, "email": f"{ten}@x.vn"})
    for b in CON:
        db[b].insert_one({"_id": f"{b}_{ten}", "participant_id": ten, "data_label": nhan, "game": 1, "duration_sec": 33, "submitted_at": XONG})
    db.scores.insert_one({"_id": f"s_{ten}", "response_id": f"game_responses_{ten}", "data_label": nhan, "total": 3})


def tao_db():
    db = mongomock.MongoClient().spark_mind
    them_nguoi(db, "p1", "pilot", True)
    them_nguoi(db, "p2", "pilot", True)
    them_nguoi(db, "dang_lam", "pilot", False)
    them_nguoi(db, "t1", "thu", True)
    them_nguoi(db, "th1", "that", True)
    db.access_codes.insert_many([{"_id": "c1", "data_label": "pilot", "is_used": False, "batch": "pilot_1"},
                                 {"_id": "c2", "data_label": "pilot", "is_used": False, "batch": "pilot_2"},
                                 {"_id": "c3", "data_label": "thu", "is_used": False}])
    db.survey_form1.insert_one({"_id": "g1", "C1": 3})   # dữ liệu gốc: không có data_label
    db.rating_batches.insert_one({"_id": "b", "name": "pilot", "data_label": "pilot"})
    db.rating_items.insert_one({"_id": "i", "item_code": "G1-1", "participant_id": "p1", "data_label": "pilot"})
    db.ratings.insert_one({"_id": "r", "item_code": "G1-1", "rater": "rater_01"})
    return db


def anh_chup_ngoai(db):
    return {b: sorted(db[b].find(), key=str) for b in ("survey_form1", "rating_batches", "rating_items", "ratings")}


def tat_ca(db, bo_qua=("audit_log",)):
    return {b: sorted(db[b].find(), key=str) for b in db.list_collection_names() if b not in bo_qua}


def chay_script(db, argv, co_sao_luu=True, go="DOI NHAN PILOT"):
    """Chạy script với DB giả, giả lập có/không có sao lưu và nội dung gõ xác nhận."""
    script.lay_db = lambda: db
    goc = rp.ban_sao_luu_gan_day
    rp.ban_sao_luu_gan_day = lambda d: Path(".") if co_sao_luu else None
    script.input = lambda _: go
    try:
        script.main(argv)
    finally:
        rp.ban_sao_luu_gan_day = goc
        del script.input


def test_dry_run_khong_ghi():
    db = tao_db()
    truoc = tat_ca(db, ())
    kh = rp.ke_hoach(db)
    assert kh["so_nguoi"] == 2 and kh["so_ban_ghi"]["participants"] == 2 and kh["so_ban_ghi"]["scores"] == 2
    assert kh["so_ban_ghi"]["access_codes"] == 2 and kh["so_ban_ghi"]["game_responses"] == 2
    assert tat_ca(db, ()) == truoc


def test_ap_dung_doi_dung():
    db = tao_db()
    ngoai = anh_chup_ngoai(db)
    kq = rp.ap_dung(db, rp.ke_hoach(db))
    assert kq["loi"] == [] and kq["da_doi"]["participants"] == 2 and kq["da_doi"]["access_codes"] == 2
    for ten in ("p1", "p2"):
        assert db.participants.find_one({"_id": ten})["data_label"] == "that"
        assert all(db[b].find_one({"participant_id": ten})["data_label"] == "that" for b in CON)
        assert db.access_codes.find_one({"_id": f"ma_{ten}"})["data_label"] == "that"
        assert db.scores.find_one({"_id": f"s_{ten}"})["data_label"] == "that"
    p = db.participants.find_one({"_id": "p1"})   # cờ và thời gian còn nguyên
    assert p["flags"] == ["lam_qua_nhanh:form_b"] and p["flag_count"] == 1 and p["started_at"] == XONG
    assert db.game_responses.find_one({"participant_id": "p1"})["duration_sec"] == 33
    assert anh_chup_ngoai(db) == ngoai   # survey_form1 và đợt chấm thử không đổi


def test_khong_doi_nhan_thu_that_va_nguoi_chua_xong():
    db = tao_db()
    rp.ap_dung(db, rp.ke_hoach(db))
    for ten, nhan in (("t1", "thu"), ("th1", "that"), ("dang_lam", "pilot")):
        assert db.participants.find_one({"_id": ten})["data_label"] == nhan
        assert all(db[b].find_one({"participant_id": ten})["data_label"] == nhan for b in CON)
        assert db.scores.find_one({"_id": f"s_{ten}"})["data_label"] == nhan
        assert db.access_codes.find_one({"_id": f"ma_{ten}"})["data_label"] == nhan
    assert db.access_codes.find_one({"_id": "c3"})["data_label"] == "thu"
    assert db.access_codes.find_one({"_id": "c1"})["data_label"] == "pilot"   # mã chưa dùng: không tự đổi


def test_liet_ke_chua_xong_va_ma_chua_dung_khong_lo_thong_tin():
    kh = rp.ke_hoach(tao_db())
    assert kh["chua_xong"] == [{"so": 1, "buoc_dung": "game2"}]   # đã xong form B, khối C, game 1; dừng ở game 2
    assert kh["ma_chua_dung"] == {"tong": 2, "theo_lo": {"pilot_1": 1, "pilot_2": 1}}
    assert "x.vn" not in str(kh["chua_xong"])


def test_chay_hai_lan_cung_ket_qua(capsys):
    db = tao_db()
    rp.ap_dung(db, rp.ke_hoach(db))
    sau_lan_1 = tat_ca(db)
    kh2 = rp.ke_hoach(db)
    assert kh2["tong"] == 0 and kh2["so_nguoi"] == 0
    chay_script(db, ["--apply"])   # lần hai: báo không còn gì để đổi, không hỏi, không ghi
    assert "Không còn gì để đổi" in capsys.readouterr().out
    assert tat_ca(db) == sau_lan_1 and db.audit_log.count_documents({"action": "relabel_pilot_to_that"}) == 1


def test_audit_khong_co_thong_tin_ca_nhan():
    db = tao_db()
    rp.ap_dung(db, rp.ke_hoach(db))
    dong = db.audit_log.find_one({"action": "relabel_pilot_to_that"})
    assert dong["detail"]["so_ban_ghi"]["participants"] == 2 and dong["detail"]["lo"] == ["pilot_1"] and dong["at"]
    assert "x.vn" not in str(dong) and "p1" not in str(dong["detail"])


def test_tu_kiem_tra_bat_duoc_loi():
    db = tao_db()
    kh = rp.ke_hoach(db)
    truoc, anh = rp.dem_theo_nhan(db), rp._anh_chup(db, kh["loc"])
    da_doi = {b: db[b].update_many(kh["loc"][b], {"$set": {"data_label": "that", "flags": []}}).modified_count for b in rp.THU_TU_GHI}
    assert any("bị thay đổi hoặc mất" in e for e in rp.tu_kiem_tra(db, kh, truoc, anh, da_doi))


def test_xoa_ma_chua_dung_chi_xoa_pilot_chua_dung():
    db = tao_db()
    assert rp.xoa_ma_chua_dung(db) == 2
    assert db.access_codes.find_one({"_id": "c3"}) and db.access_codes.find_one({"_id": "ma_dang_lam"})   # thu và mã đã dùng còn
    assert db.access_codes.count_documents({"_id": {"$in": ["c1", "c2"]}}) == 0


def test_ban_sao_luu_gan_day(tmp_path):
    db = tao_db()
    assert rp.ban_sao_luu_gan_day(db, tmp_path) is None   # chưa có thư mục sao lưu
    bay_gio = datetime(2026, 12, 1, 12)
    backup.sao_luu(db, tmp_path, bay_gio - timedelta(hours=30))
    assert rp.ban_sao_luu_gan_day(db, tmp_path, bay_gio) is None   # quá 24 giờ
    moi = backup.sao_luu(db, tmp_path, bay_gio - timedelta(hours=2))
    assert rp.ban_sao_luu_gan_day(db, tmp_path, bay_gio) == moi
    assert rp.ban_sao_luu_gan_day(mongomock.MongoClient().khac, tmp_path, bay_gio) is None   # sao lưu của database khác


def test_script_mac_dinh_la_dry_run():
    db = tao_db()
    chay_script(db, [])
    assert db.participants.count_documents({"data_label": "pilot"}) == 3


def test_script_apply_thieu_sao_luu_thi_dung():
    db = tao_db()
    with pytest.raises(SystemExit):
        chay_script(db, ["--apply"], co_sao_luu=False)
    assert db.participants.count_documents({"data_label": "pilot"}) == 3


def test_script_xac_nhan_sai_thi_khong_ghi():
    db = tao_db()
    with pytest.raises(SystemExit):
        chay_script(db, ["--apply"], go="doi nhan")
    assert db.participants.count_documents({"data_label": "pilot"}) == 3 and db.audit_log.count_documents({}) == 0


def test_script_apply_dung_va_mac_dinh_khong_xoa_ma():
    db = tao_db()
    chay_script(db, ["--apply"])
    assert db.participants.count_documents({"data_label": "pilot"}) == 1
    assert db.access_codes.count_documents({"_id": {"$in": ["c1", "c2"]}}) == 2   # không có --xoa-ma-chua-dung thì không xóa


def test_script_xoa_ma_chua_dung_khi_co_co():
    db = tao_db()
    chay_script(db, ["--apply", "--xoa-ma-chua-dung"])
    assert db.access_codes.count_documents({"_id": {"$in": ["c1", "c2"]}}) == 0
    assert db.access_codes.find_one({"_id": "c3"})["data_label"] == "thu"


def test_khong_co_survey_form1_trong_danh_sach_bang():
    assert config.COL_RAW not in rp.THU_TU_GHI and config.COL_CLEAN not in rp.THU_TU_GHI
    assert not {"rating_items", "ratings", "rating_batches"} & set(rp.THU_TU_GHI)
    assert rp.THU_TU_GHI[-1] == "participants"   # participants ghi cuối để chạy lại sau khi bị ngắt vẫn tìm đủ người
