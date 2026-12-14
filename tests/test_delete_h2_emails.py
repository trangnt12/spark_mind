"""Kiểm tra xóa email hướng 2. Dùng DB giả (mongomock) và thư mục tạm; không chạm MongoDB thật."""
import sys
from pathlib import Path

import mongomock
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))

import delete_h2_emails as script  # noqa: E402
from sparkmind import backup, h2_email, research_store as kho  # noqa: E402

EMAIL = "nguoi.thu@example.com"


@pytest.fixture
def thu_muc(tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "THU_MUC_SAO_LUU", tmp_path)
    return tmp_path


def tao_db(ten="spark-mind"):
    db = mongomock.MongoClient()[ten]
    db["participants"].insert_many([
        {"email": EMAIL, "grade": "13", "data_label": "that", "code_id": 1, "completed_at": None, "session_token": "t1"},
        {"email": EMAIL, "grade": "9", "data_label": "thu", "code_id": 2},
        {"grade": "11", "code_id": 3},                       # đã không có email
    ])
    return db


def khong_email(db):
    return [{k: v for k, v in d.items() if k != "email"} for d in db["participants"].find().sort("code_id", 1)]


def chay(monkeypatch, db, argv, go=h2_email.CAU_XAC_NHAN):
    monkeypatch.setattr(script, "lay_db", lambda: db)
    monkeypatch.setattr("builtins.input", lambda *_: go)
    script.main(argv)


@pytest.mark.parametrize("argv", [[], ["--dry-run"]])
def test_dry_run_chi_dem_khong_ghi_khong_sao_luu(monkeypatch, capsys, thu_muc, argv):
    db = tao_db()
    chay(monkeypatch, db, argv)
    ra = capsys.readouterr().out
    assert "sẽ bị xóa email: 2" in ra and EMAIL not in ra
    assert db["participants"].count_documents(h2_email.LOC_CON_EMAIL) == 2 and not list(thu_muc.iterdir())


def test_apply_sao_luu_roi_chi_xoa_truong_email(monkeypatch, capsys, thu_muc):
    db = tao_db()
    truoc = khong_email(db)
    chay(monkeypatch, db, ["--apply"])
    assert db["participants"].count_documents(h2_email.LOC_CON_EMAIL) == 0 and khong_email(db) == truoc
    ban = list((thu_muc / "truoc_xoa_email").iterdir())
    assert len(ban) == 1 and backup.doc_manifest(ban[0])["collections"]["participants"]["so_ban_ghi"] == 3
    assert backup.don_ban_cu(thu_muc, 0) == [] and ban[0].exists()      # dọn bản cũ không đụng bản này
    nhat_ky = list(db["audit_log"].find({"action": "delete_h2_emails"}))
    assert len(nhat_ky) == 1 and EMAIL not in str(nhat_ky) and EMAIL not in capsys.readouterr().out
    assert h2_email.xoa(db) == 0 and db["audit_log"].count_documents({}) == 1     # chạy lại không đổi gì


@pytest.mark.parametrize("ten, go", [("spark-mind", "khong"), ("spark-mind-test", h2_email.CAU_XAC_NHAN)])
def test_khong_xoa_khi_huy_hoac_sai_database(monkeypatch, thu_muc, ten, go):
    db = tao_db(ten)
    with pytest.raises(SystemExit):
        chay(monkeypatch, db, ["--apply"], go)
    assert db["participants"].count_documents(h2_email.LOC_CON_EMAIL) == 2 and not list(thu_muc.iterdir())


def test_nguoi_da_bi_xoa_email_nhap_lai_ma_bao_loi_thuong(thu_muc):
    db = tao_db()
    h2_email.xoa(db)
    with pytest.raises(kho.LoiNghiepVu) as loi:       # trước đây là lỗi 500 vì thiếu trường email
        kho._tiep_tuc(db, {"_id": 1}, EMAIL)
    assert loi.value.ma_http == 409
