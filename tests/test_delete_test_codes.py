"""Kiểm tra xóa mã tham gia thử. Dùng DB giả (mongomock); không chạm MongoDB thật."""
import sys
from pathlib import Path

import mongomock
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import delete_test_codes as script  # noqa: E402
from sparkmind import delete_codes as dc, relabel_pilot as rp  # noqa: E402

MA = ("SACH", "THAT", "PIL", "THIEU", "CONDL")


def tao_db():
    db = mongomock.MongoClient()["spark-mind"]
    for ma, nhan in zip(MA, ("thu", "that", "pilot", None, "thu")):
        nh = {} if nhan is None else {"data_label": nhan}
        db.access_codes.insert_one({"_id": f"ma_{ma}", "code": ma, "source": "volunteer", **nh})
    db.participants.insert_one({"_id": "p", "code_id": "ma_CONDL", "email": "a@x.vn", "data_label": "thu"})
    return db


def tat_ca(db):
    return {b: sorted(db[b].find(), key=str) for b in db.list_collection_names() if b != "audit_log"}


def chay(db, argv, co_sao_luu=True, go=dc.CAU_XAC_NHAN):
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
    chay(db, ["--codes", *MA, "KOCO"])
    ra = capsys.readouterr().out
    assert tat_ca(db) == truoc and db.audit_log.count_documents({}) == 0
    assert "@x.vn" not in ra and "KHÔNG tồn tại" in ra and "participants (1)" in ra
    assert "được xóa 1, không xóa 5" in ra


def test_apply_chi_xoa_ma_thu_khong_co_du_lieu():
    db = tao_db()
    chay(db, ["--codes", *MA, "KOCO", "--apply"])
    assert sorted(d["code"] for d in db.access_codes.find()) == sorted(MA[1:])
    assert db.participants.count_documents({}) == 1
    nhat_ky = db.audit_log.find_one()
    assert nhat_ky["detail"]["so_ma_xoa"] == 1 and nhat_ky["detail"]["ly_do"] == dc.LY_DO


@pytest.mark.parametrize("them", [{"co_sao_luu": False}, {"go": "sai"}])
def test_khong_xoa_khi_thieu_sao_luu_hoac_xac_nhan(them):
    db = tao_db()
    truoc = tat_ca(db)
    with pytest.raises(SystemExit):
        chay(db, ["--codes", "SACH", "--apply"], **them)
    assert tat_ca(db) == truoc and db.audit_log.count_documents({}) == 0
