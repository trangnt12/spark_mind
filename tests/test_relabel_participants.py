"""Kiểm tra đổi nhãn that -> thu theo mã tham gia. Dùng DB giả (mongomock); không chạm MongoDB thật."""
import sys
from pathlib import Path

import mongomock
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import relabel_participants as script  # noqa: E402
from sparkmind import relabel_codes as rc, relabel_pilot as rp  # noqa: E402

CON = ("behavior_answers", "self_assessment", "game_responses")


def them_nguoi(db, ma, nhan):
    """Một mã + người + dữ liệu con + điểm. nhan=None: bản ghi thiếu trường data_label."""
    nh = {} if nhan is None else {"data_label": nhan}
    db.access_codes.insert_one({"_id": f"ma_{ma}", "code": ma, "is_used": True, "source": "volunteer", **nh})
    db.participants.insert_one({"_id": ma, "code_id": f"ma_{ma}", "email": f"{ma}@x.vn", **nh})
    for b in CON:
        db[b].insert_one({"_id": f"{b}_{ma}", "participant_id": ma, "game": 1, **nh})
    db.scores.insert_one({"_id": f"s_{ma}", "response_id": f"game_responses_{ma}", **nh})


def tao_db():
    db = mongomock.MongoClient()["spark-mind"]
    them_nguoi(db, "TEST1", "that")
    them_nguoi(db, "CU", None)
    them_nguoi(db, "KHAC", "that")
    them_nguoi(db, "PIL", "pilot")
    db.rating_items.insert_one({"_id": "i", "item_code": "G1-1", "participant_id": "TEST1", "data_label": "that"})
    db.ratings.insert_one({"_id": "r", "item_code": "G1-1"})
    db.ai_scores.insert_one({"_id": "a", "item_code": "G1-1"})
    return db


def tat_ca(db):
    return {b: sorted(db[b].find(), key=str) for b in db.list_collection_names() if b != "audit_log"}


def chay(db, argv, co_sao_luu=True, go=rc.CAU_XAC_NHAN):
    """Chạy script với DB giả, giả lập sao lưu và nội dung gõ xác nhận."""
    script.lay_db, script.input = lambda: db, lambda _: go
    goc = rp.ban_sao_luu_gan_day
    rp.ban_sao_luu_gan_day = lambda d: Path(".") if co_sao_luu else None
    try:
        script.main(argv)
    finally:
        rp.ban_sao_luu_gan_day = goc
        del script.input


def test_dry_run_khong_ghi_khong_in_email(capsys):
    db = tao_db()
    truoc = tat_ca(db)
    chay(db, ["--codes", "TEST1", "KOCO", "PIL", "--to", "thu"])
    ra = capsys.readouterr().out
    assert tat_ca(db) == truoc and db.audit_log.count_documents({}) == 0
    assert "@x.vn" not in ra and "KHÔNG tồn tại" in ra and "ai_scores (1)" in ra and "BỎ QUA" in ra


def test_ap_dung_chi_doi_ma_duoc_chon():
    db = tao_db()
    chay(db, ["--codes", "TEST1", "CU", "PIL", "--to", "thu", "--apply"])
    for ma in ("TEST1", "CU"):
        assert db.access_codes.find_one({"code": ma})["data_label"] == "thu"
        assert db.participants.find_one({"_id": ma})["data_label"] == "thu"
        assert all(db[b].find_one({"participant_id": ma})["data_label"] == "thu" for b in CON)
        assert db.scores.find_one({"_id": f"s_{ma}"})["data_label"] == "thu"
    assert db.participants.find_one({"_id": "KHAC"})["data_label"] == "that"
    assert db.participants.find_one({"_id": "PIL"})["data_label"] == "pilot"
    assert db.rating_items.find_one({"_id": "i"})["data_label"] == "that"
    assert db.audit_log.count_documents({}) == 1 and rc.ke_hoach(db, ["TEST1", "CU"])["tong"] == 0


@pytest.mark.parametrize("them", [{"co_sao_luu": False}, {"go": "sai"}])
def test_khong_ghi_khi_thieu_sao_luu_hoac_xac_nhan(them):
    db = tao_db()
    truoc = tat_ca(db)
    with pytest.raises(SystemExit):
        chay(db, ["--codes", "TEST1", "--to", "thu", "--apply"], **them)
    assert tat_ca(db) == truoc


def test_ma_sai_thi_khong_ghi_ma_nao():
    db = tao_db()
    truoc = tat_ca(db)
    with pytest.raises(SystemExit):
        chay(db, ["--codes", "TEST1", "KOCO", "--to", "thu", "--apply"])
    assert tat_ca(db) == truoc


def test_khong_cho_nhan_khac_thu():
    with pytest.raises(SystemExit):
        script.main(["--codes", "TEST1", "--to", "that"])
