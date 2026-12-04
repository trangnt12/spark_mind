"""Xác nhận lại consent v2 cho người v1: chọn đúng người, mặc định không ghi, không nâng người dưới 18, chạy lại không đổi."""
import sys
from pathlib import Path

import mongomock
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import consent_report  # noqa: E402
import reconfirm_consent as script  # noqa: E402
from sparkmind import consent, consent_reconfirm as cr  # noqa: E402

LENH = ["--expect", "4", "--date", "2026-12-03", "--method", "gặp trực tiếp"]


def tao_db():
    """4 người được chọn (2 từ 18 tuổi, 1 lớp 10, 1 không rõ lớp) và 3 người không được chọn."""
    db = mongomock.MongoClient()["spark-mind-test"]
    db.participants.insert_many([
        {"_id": 1, "data_label": "that", "source": "hired_team", "grade": "9", "email": "a@vidu.vn"},
        {"_id": 2, "source": "volunteer", "grade": "12", "consent_version": "v1"},      # thiếu nhãn = that
        {"_id": 3, "data_label": "that", "source": "volunteer", "grade": "5"},          # lớp 10
        {"_id": 4, "data_label": "that", "source": "volunteer"},                        # không rõ lớp = coi như dưới 18
        {"_id": 5, "data_label": "that", "source": "volunteer", "grade": "9", "consent_version": "v2"},
        {"_id": 6, "data_label": "thu", "source": "volunteer", "grade": "9"},
        {"_id": 7, "data_label": "pilot", "source": "hired_team", "grade": "9"},
    ])
    return db


@pytest.fixture
def db(monkeypatch):
    d = tao_db()
    monkeypatch.setattr(script, "lay_db", lambda: d)
    return d


def anh(d):
    return list(d.participants.find().sort("_id", 1))


def test_dry_run_khong_ghi_va_khong_in_thong_tin_rieng(db, capsys):
    truoc = anh(db)
    script.main(LENH)
    ra = capsys.readouterr().out
    assert anh(db) == truoc and db.audit_log.count_documents({}) == 0 and "DRY-RUN" in ra
    assert "consent v1): 4" in ra and "Sẽ nâng lên v2: 2" in ra and "Bỏ qua vì dưới 18 tuổi: 2" in ra
    assert "hired_team: 1" in ra and "volunteer: 1" in ra and "vidu.vn" not in ra


def test_expect_sai_thi_dung_ke_ca_co_apply(db):
    truoc = anh(db)
    with pytest.raises(SystemExit) as e:
        script.main(["--expect", "28", *LENH[2:], "--apply"])
    assert "khác --expect 28" in str(e.value) and anh(db) == truoc


def test_apply_can_sao_luu_va_cau_xac_nhan(db, monkeypatch):
    truoc = anh(db)
    monkeypatch.setattr(script.rp, "ban_sao_luu_gan_day", lambda d: None)
    with pytest.raises(SystemExit):
        script.main([*LENH, "--apply"])
    monkeypatch.setattr(script.rp, "ban_sao_luu_gan_day", lambda d: "co")
    monkeypatch.setattr("builtins.input", lambda _: "sai")
    with pytest.raises(SystemExit):
        script.main([*LENH, "--apply"])
    assert anh(db) == truoc


def test_apply_giu_v1_khong_nang_duoi_18_va_chay_lai_khong_doi(db, monkeypatch):
    monkeypatch.setattr(script.rp, "ban_sao_luu_gan_day", lambda d: "co")
    monkeypatch.setattr("builtins.input", lambda _: cr.CAU_XAC_NHAN)
    script.main([*LENH, "--apply"])
    nguoi = {n["_id"]: n for n in anh(db)}
    assert [i for i, n in nguoi.items() if "consent_reconfirmed" in n] == [1, 2]
    assert nguoi[1]["consent_reconfirmed"] == {"version": "v2", "date": "2026-12-03", "method": "gặp trực tiếp"}
    assert "consent_version" not in nguoi[1] and not any("consent_reconfirmed" in nguoi[i] for i in (3, 4, 5, 6, 7))
    nhat_ky = db.audit_log.find_one()
    assert nhat_ky["detail"]["so_nguoi"] == 2 and "vidu.vn" not in str(nhat_ky)
    sau = anh(db)
    script.main([*LENH, "--apply"])
    assert anh(db) == sau and db.audit_log.count_documents({}) == 1


def test_include_minors_ghi_guardian_chi_cho_nguoi_duoi_18(db):
    kh = cr.ke_hoach(db, True)
    assert cr.ap_dung(db, kh, "2026-12-03", "gặp trực tiếp") == {"tu_18": 2, "duoi_18": 2}
    nguoi = {n["_id"]: n for n in anh(db)}
    assert not any("guardian" in nguoi[i]["consent_reconfirmed"] for i in (1, 2))
    assert all(nguoi[i]["consent_reconfirmed"]["guardian"] == consent.GUARDIAN_KHAI for i in (3, 4))
    assert consent_report.dem_xac_nhan_lai(db) == {"tong": 4, "truc_tiep": 0, "loi_khai": 2}


def test_nang_sau_nguoi_duoi_18_khong_ghi_de_nguoi_da_co(db):
    cr.ap_dung(db, cr.ke_hoach(db, False), "2026-12-03", "lần 1")
    kh = cr.ke_hoach(db, True)
    assert len(kh["da_co"]) == 2 and len(kh["nang"]) == 2
    cr.ap_dung(db, kh, "2026-12-04", "lần 2")
    assert db.participants.find_one({"_id": 1})["consent_reconfirmed"]["method"] == "lần 1"


def test_dieu_kien_ai_tinh_ca_xac_nhan_lai_va_phien_ban_goc_giu_nguyen():
    n = {"consent_version": "v1", "consent_reconfirmed": {"version": "v2"}}
    assert consent.co_dieu_khoan_ai(n) and consent.phien_ban(n) == "v1"
    assert not consent.co_dieu_khoan_ai({"consent_version": "v1"})
    assert not consent.co_dieu_khoan_ai({"consent_reconfirmed": {"version": "v1"}})
    assert not consent.co_dieu_khoan_ai({"consent_reconfirmed": "v2"}) and not consent.co_dieu_khoan_ai(None)


def test_ai_scores_loc_theo_consent_nhan_nguoi_da_xac_nhan_lai():
    from sparkmind import ai_scores_store as store
    d = mongomock.MongoClient()["spark-mind-test"]
    d.participants.insert_many([{"_id": 1}, {"_id": 2, "consent_reconfirmed": {"version": "v2"}}])
    d.rating_items.insert_many([{"rating_batch": "x", "item_code": f"M{i}", "participant_id": i} for i in (1, 2)])
    duoc, bo = store.loc_theo_consent(d, "x", [{"item_code": "M1"}, {"item_code": "M2"}])
    assert [m["item_code"] for m in duoc] == ["M2"] and bo == 1


def them_ma(d, tmp_path, noi_dung):
    """Gắn mã MA<id> cho 7 người rồi ghi file mã."""
    for i in range(1, 8):
        d.access_codes.insert_one({"_id": f"c{i}", "code": f"MAAAA{i}"})
        d.participants.update_one({"_id": i}, {"$set": {"code_id": f"c{i}"}})
    tep = tmp_path / "ma.txt"
    tep.write_text(noi_dung, encoding="utf-8-sig")
    return ["--expect", "2", "--date", "2026-12-10", "--method", "phụ huynh xác nhận", "--codes-file", str(tep)]


def test_codes_file_chi_nang_dung_danh_sach_va_ghi_phu_huynh_truc_tiep(db, monkeypatch, tmp_path, capsys):
    dong = ["# đã có phụ huynh xác nhận", "maa-aa3", "", "MAAAA1", "MAAAA3"]
    lenh = them_ma(db, tmp_path, chr(10).join(dong))
    truoc = anh(db)
    script.main(lenh)
    ra = capsys.readouterr().out
    assert anh(db) == truoc and "theo file mã" in ra and "Sẽ nâng lên v2: 2" in ra and "MAAAA" not in ra
    monkeypatch.setattr(script.rp, "ban_sao_luu_gan_day", lambda d: "co")
    monkeypatch.setattr("builtins.input", lambda _: cr.CAU_XAC_NHAN)
    script.main([*lenh, "--apply"])
    nguoi = {n["_id"]: n for n in anh(db)}
    assert [i for i, n in nguoi.items() if "consent_reconfirmed" in n] == [1, 3]
    assert nguoi[3]["consent_reconfirmed"]["guardian"] == consent.GUARDIAN_TRUC_TIEP
    assert "guardian" not in nguoi[1]["consent_reconfirmed"]
    assert consent_report.dem_xac_nhan_lai(db) == {"tong": 2, "truc_tiep": 1, "loi_khai": 0}
    assert db.audit_log.find_one()["detail"]["guardian_duoi_18"] == consent.GUARDIAN_TRUC_TIEP


@pytest.mark.parametrize("ma_sai", ["KHONGCO", "MAAAA5", "MAAAA6"])   # mã lạ, người v2, người nhãn thu
def test_codes_file_co_ma_sai_thi_dung_khong_ghi_khong_in_ma(db, tmp_path, ma_sai):
    lenh = them_ma(db, tmp_path, chr(10).join(["MAAAA1", ma_sai]))
    truoc = anh(db)
    with pytest.raises(SystemExit) as e:
        script.main([*lenh, "--apply"])
    assert "dòng [2]" in str(e.value) and ma_sai not in str(e.value) and anh(db) == truoc


def test_codes_file_khong_dung_chung_include_minors(db, tmp_path):
    with pytest.raises(SystemExit):
        script.main([*them_ma(db, tmp_path, "MAAAA1"), "--include-minors"])
