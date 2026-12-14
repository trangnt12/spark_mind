"""AI chấm toàn bộ bài nộp hướng 2: chọn người, không chấm trùng, che thông tin, đóng băng, xóa theo người. Client giả."""
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import mongomock
import pytest

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
sys.path.insert(0, str(RE / "tests"))
import ai_score_all  # noqa: E402
from test_ai_scoring import ClientGia, LoiGia, tra  # noqa: E402
from sparkmind import admin_crud, admin_registry, ai_budget, ai_client as ac, ai_prompt as ap, ai_scores_store as store, ai_score_full as tb, config  # noqa: E402
from sparkmind import delete_thu_data, du_lieu_thu, freeze, freeze_load  # noqa: E402

MODEL = config.AI_MODEL_MAC_DINH[0]
XONG = datetime(2026, 12, 10, 8, 0)


def them_nguoi(db, pid, nhan="that", consent="v2", xong=XONG):
    db.access_codes.insert_one({"_id": f"c-{pid}", "code": f"MA{pid}".upper(), "data_label": nhan, "is_used": True})
    db.participants.insert_one({"_id": pid, "code_id": f"c-{pid}", "data_label": nhan, "consent_version": consent,
                                "started_at": XONG, "completed_at": xong})
    chung = {"participant_id": pid, "data_label": nhan, "submitted_at": XONG}
    db.game_responses.insert_one({"_id": f"{pid}-1", "game": 1, "prompt_id": "vien_gach", **chung,
                                  "answer": {"ideas": ["xây tường nhà a@b.vn", "gạch", "làm ghế ngồi"]}})
    db.game_responses.insert_one({"_id": f"{pid}-3", "game": 3, **chung, "answer": {"tinh_huong": [
        {"tinh_huong_id": t, "noi_dung": "gọi 0912 345 678 nhé"} for t in ("g3_t1", "g3_t2")]}})


@pytest.fixture(autouse=True)
def so_chi_phi(tmp_path, monkeypatch):
    """Test không được ghi vào sổ chi phí thật."""
    duong = tmp_path / "chi_phi.jsonl"
    monkeypatch.setattr(ai_score_all, "SO_CHI_PHI", duong)
    return duong


@pytest.fixture
def db():
    d = mongomock.MongoClient()["spark-test"]
    them_nguoi(d, "p1")
    them_nguoi(d, "p2", consent="v1")           # chưa cho phép AI
    them_nguoi(d, "p3", xong=None)              # chưa hoàn thành
    them_nguoi(d, "p4", nhan="thu")
    them_nguoi(d, "p5")
    d.participants.delete_one({"_id": "p5"})    # đã rút dữ liệu
    return d


def chay(db, monkeypatch, *argv, client=None):
    client = client or ClientGia()
    monkeypatch.setattr(ai_score_all, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: client)
    ai_score_all.main(list(argv))
    return client


def test_chi_lay_nguoi_du_dieu_kien_va_y_qua_loc(db):
    muc = tb.tat_ca_muc(db, "that")
    assert [m["item_code"] for m in muc] == ["TB:p1-1:y0", "TB:p1-1:y2", "TB:p1-3:g3_t1", "TB:p1-3:g3_t2"]
    assert {m["them"]["response_id"] for m in tb.tat_ca_muc(db, "thu")} == {"p4-1", "p4-3"}


def test_dry_run_khong_goi_api_khong_ghi(db, monkeypatch, capsys):
    monkeypatch.setattr(ai_score_all, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: pytest.fail("dry-run không được tạo client"))
    ai_score_all.main(["--dry-run"])
    ra = capsys.readouterr().out
    assert "Số lượt gọi API dự kiến: 4" in ra and "bị che: 3" in ra and "DRY-RUN" in ra
    assert db.ai_scores.count_documents({}) == 0 and db.audit_log.count_documents({}) == 0


def test_chay_that_che_thong_tin_khong_luu_nguoi_va_khong_cham_trung(db, monkeypatch):
    cl = chay(db, monkeypatch, "--apply")
    gui = str([g["messages"] for g in cl.goi])
    assert len(cl.goi) == 4 and "a@b.vn" not in gui and "0912" not in gui and "p1" not in gui
    d = db.ai_scores.find_one({"item_code": "TB:p1-1:y0"})
    assert (d["nguon"], d["response_id"], d["khoa"], d["status"]) == ("toan_bo", "p1-1", "y0", "ok")
    assert "participant_id" not in d and db.audit_log.count_documents({"action": "ai_score_run"}) == 1
    assert chay(db, monkeypatch, "--apply").goi == []
    assert db.ai_scores.count_documents({}) == 4


def test_limit_va_muc_loi_duoc_chay_lai(db, monkeypatch):
    cl = chay(db, monkeypatch, "--apply", "--limit", "2", "--max-calls", "2", client=ClientGia([LoiGia(400, "hong")]))
    assert len(cl.goi) == 2 and db.ai_scores.count_documents({"status": "error"}) == 1
    assert len(chay(db, monkeypatch, "--apply").goi) == 3           # 1 lỗi cũ + 2 mục chưa chấm
    assert db.ai_scores.count_documents({"status": "ok"}) == 4 and db.ai_scores.count_documents({}) == 4


def test_dong_bang_lay_diem_toan_bo_va_diem_nguoi_cham(db, monkeypatch, tmp_path):
    chay(db, monkeypatch, "--apply")
    db.rating_items.insert_one({"participant_id": "p1", "item_code": "G1-0001", "game": 1, "nguon_khoa": "y0"})
    db.ratings.insert_one({"item_code": "G1-0001", "rater": "r1"})
    db.ai_scores.insert_one({"item_code": "G1-0001", "model": MODEL, "prompt_version": "v1"})
    tm = freeze.dong_bang(db, "h2", "2026-12-22 23:59", tmp_path, chay_thu=True)
    assert len(freeze_load.doc_bang(tm, "ai_scores_toan_bo")) == 4
    assert [d["item_code"] for d in freeze_load.doc_bang(tm, "ai_scores")] == ["G1-0001"]
    assert len(freeze_load.doc_bang(tm, "ratings")) == 1


def test_xoa_nguoi_tren_web_xoa_ca_diem_toan_bo(db, monkeypatch):
    chay(db, monkeypatch, "--apply")
    cfg = admin_registry.BANG["participants"]
    assert admin_crud.dem_bang_con(db, cfg, db.participants.find_one({"_id": "p1"}))["ai_scores"] == 4
    kq = admin_crud.xoa(db, "participants", cfg, {"username": "a", "role": "admin"}, "p1", "p1")
    assert kq["da_xoa_bang_con"]["ai_scores"] == 4 and db.ai_scores.count_documents({}) == 0


def test_don_du_lieu_thu_xoa_diem_toan_bo_con_script_xoa_thu_thi_giu_ma(db, monkeypatch):
    chay(db, monkeypatch, "--data-label", "thu", "--apply")
    chay(db, monkeypatch, "--apply")
    assert any("ai_scores (4)" in c for c in delete_thu_data.xet_ma(db, "MAP4")["tu_choi"])
    du_lieu_thu.xoa(db, {"username": "a", "role": "admin"}, "XOA")
    assert {d["response_id"] for d in db.ai_scores.find()} == {"p1-1", "p1-3"}
    assert store.dem_ai_scores_theo_consent(db) == {}                # điểm toàn bộ không lẫn vào đợt mẫu


def phan_hoi(task="g1", vao=0, ra=100_000, doc=0, ghi=0, **diem):
    """Phản hồi giả có usage lớn: 100 000 token ra = 1 USD."""
    r = tra(task, **diem)
    r.usage = SimpleNamespace(input_tokens=vao, output_tokens=ra, cache_read_input_tokens=doc,
                              cache_creation_input_tokens=ghi)
    return r


def test_chan_ngan_sach_dung_truoc_khi_vuot_va_cong_don_giua_cac_lan(db, monkeypatch, capsys, so_chi_phi):
    gia = [phan_hoi("g1"), phan_hoi("g1"), phan_hoi("g3"), phan_hoi("g3")]
    cl = chay(db, monkeypatch, "--apply", "--budget-usd", "2.05", client=ClientGia(gia))
    assert len(cl.goi) == 2 and db.ai_scores.count_documents({"status": "ok"}) == 2   # lượt 3 có thể vượt nên không gọi
    ra = capsys.readouterr().out
    assert "sắp vượt trần 2.05" in ra and "còn 2 mục thuộc 1 bài" in ra and "2.0000 USD" in ra
    assert chay(db, monkeypatch, "--apply", "--budget-usd", "2.05", client=ClientGia(gia[2:])).goi == []
    assert len(so_chi_phi.read_text(encoding="utf-8").splitlines()) == 2


def test_tien_tinh_ca_phan_hoi_hong_va_luot_het_gio_cho(db, monkeypatch, so_chi_phi):
    class APITimeoutError(Exception):
        pass

    so = ai_budget.SoChiPhi(MODEL, 4.5, so_chi_phi, "k")
    monkeypatch.setattr(ac.time, "sleep", lambda s: None)
    cl = ClientGia([APITimeoutError(), phan_hoi("g1", vao=1000, ra=1000, doc=1000, ghi=1000, nhom="Z")])
    gt = ac.GiaoTiep(cl, 10, ngu=lambda s: None, chi_phi=so)
    with pytest.raises(ac.LoiAI):
        ac.phan_tich("g1", gt.goi(MODEL, "s", ap.dung_tool("g1"), "u"))
    assert so.thuc == pytest.approx((2.0 + 10.0 + 2.5 + 0.10) / 1000) and so.treo > 0.04
    assert ai_budget.SoChiPhi(MODEL, 4.5, so_chi_phi, "k").tong == pytest.approx(so.tong)
    assert ai_budget.SoChiPhi(MODEL, 4.5, so_chi_phi, "khac").tong == 0


def test_nguoi_trong_mau_duoc_cham_truoc(db):
    them_nguoi(db, "p9")
    db.rating_items.insert_one({"participant_id": "p9", "data_label": "that", "item_code": "G1-9"})
    assert [m["pid"] for m in tb.tat_ca_muc(db, "that")] == ["p9"] * 4 + ["p1"] * 4


def test_khong_cho_dat_tran_qua_ngan_sach():
    with pytest.raises(SystemExit):
        ai_score_all.tham_so(["--budget-usd", "5.1"])
