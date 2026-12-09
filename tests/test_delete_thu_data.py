"""Kiểm tra xóa mã thử kèm dữ liệu người chơi. Dùng DB giả (mongomock); không chạm MongoDB thật."""
import sys
from pathlib import Path

import mongomock
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import delete_thu_data as script  # noqa: E402
from sparkmind import delete_thu_data as dt, relabel_pilot as rp  # noqa: E402

CON = ("behavior_answers", "self_assessment", "game_responses")


def them_nguoi(db, ma: str, nhan: str | None, nhan_con: str | None = None):
    """Một mã, một người chơi, mỗi bảng con một bản ghi và một điểm."""
    nh = {} if nhan is None else {"data_label": nhan}
    nh_con = {"data_label": nhan_con} if nhan_con else nh
    db.access_codes.insert_one({"_id": f"ma_{ma}", "code": ma, **nh})
    db.participants.insert_one({"_id": f"p_{ma}", "code_id": f"ma_{ma}", **nh})
    for bang in CON:
        db[bang].insert_one({"_id": f"{bang}_{ma}", "participant_id": f"p_{ma}", **nh_con})
    db.scores.insert_one({"_id": f"s_{ma}", "response_id": f"game_responses_{ma}", **nh_con})


def tao_db():
    db = mongomock.MongoClient()["spark-mind"]
    for ma, nhan in (("THU", "thu"), ("THAT", "that"), ("PIL", "pilot"), ("THIEU", None), ("CHAM", "thu")):
        them_nguoi(db, ma, nhan)
    them_nguoi(db, "LAN", "thu", nhan_con="that")   # mã thử nhưng bảng con mang nhãn that
    db.access_codes.insert_one({"_id": "ma_TRONG", "code": "TRONG", "data_label": "thu"})
    db.rating_items.insert_one({"item_code": "G1-0001", "participant_id": "p_CHAM", "data_label": "pilot"})
    return db


def tat_ca(db):
    return {b: sorted(db[b].find(), key=str) for b in db.list_collection_names() if b != "audit_log"}


def chay(db, argv, co_sao_luu=True, go=dt.CAU_XAC_NHAN):
    """Chạy script với DB giả, giả lập sao lưu và nội dung gõ xác nhận."""
    script.lay_db, script.input = lambda: db, lambda _: go
    goc = rp.ban_sao_luu_gan_day
    rp.ban_sao_luu_gan_day = lambda d: Path(".") if co_sao_luu else None
    try:
        script.main(argv)
    finally:
        rp.ban_sao_luu_gan_day = goc
        del script.input


def test_dry_run_khong_ghi():
    db = tao_db()
    truoc = tat_ca(db)
    chay(db, [])
    assert tat_ca(db) == truoc and db.audit_log.count_documents({}) == 0


def test_apply_chi_xoa_ma_thu_sach():
    db = tao_db()
    chay(db, ["--apply"])
    assert sorted(d["code"] for d in db.access_codes.find()) == ["CHAM", "LAN", "PIL", "THAT", "THIEU"]
    for bang in ("participants", *CON, "scores"):
        assert db[bang].count_documents({}) == 5
    assert db.rating_items.count_documents({}) == 1
    assert db.audit_log.find_one()["detail"]["so_ban_ghi"]["access_codes"] == 2


@pytest.mark.parametrize("them", [{"co_sao_luu": False}, {"go": "sai"}])
def test_khong_xoa_khi_thieu_sao_luu_hoac_xac_nhan(them):
    db = tao_db()
    truoc = tat_ca(db)
    with pytest.raises(SystemExit):
        chay(db, ["--apply"], **them)
    assert tat_ca(db) == truoc
