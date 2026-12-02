"""Kiểm tra consent v2: phiên bản ghi vào participants, đọc được bản ghi cũ, AI chỉ chấm người đã đồng ý v2, báo cáo chỉ đọc, màn "Xem chi tiết"."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import mongomock
import pytest
from fastapi.testclient import TestClient

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
sys.path.insert(0, str(GOC / "src"))
sys.path.insert(0, str(GOC / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import ai_score  # noqa: E402
import consent_report  # noqa: E402
from server import main, research  # noqa: E402
from sparkmind import ai_client as ac, ai_scores_store as store, config, consent, research_store as kho  # noqa: E402
from test_ai_scoring import PID, ClientGia, tao_db  # noqa: E402
from test_research import BAT_DAU  # noqa: E402

NODE = shutil.which("node")


# ---------- phiên bản consent ----------
@pytest.mark.parametrize("gia_tri,mong", [("v2", "v2"), ("v3", "v3"), ("v1", "v1"), (None, "v1"), ("", "v1"), ("2", "v1"), ("abc", "v1"), (2, "v1"), ("v2; drop", "v1")])
def test_phien_ban_doc_duoc_ban_cu_va_gia_tri_la(gia_tri, mong):
    nguoi = {} if gia_tri is None else {"consent_version": gia_tri}
    assert consent.phien_ban(nguoi) == mong
    assert consent.co_dieu_khoan_ai(nguoi) == (consent.so_phien_ban(mong) >= 2)


def test_khong_co_ban_ghi_thi_khong_co_dieu_khoan_ai():
    assert consent.phien_ban(None) == "v1" and consent.co_dieu_khoan_ai(None) is False


def test_nguoi_moi_ghi_consent_version_v2(monkeypatch):
    db = mongomock.MongoClient().spark_mind
    monkeypatch.setattr(config, "IP_HASH_SECRET", "khoa-thu")
    kho.tao_chi_muc(db)
    research.gioi_han_ma.xoa()
    main.app.dependency_overrides[research.lay_db_nghien_cuu] = lambda: db
    try:
        ma = kho.tao_ma_moi(db, 1, "volunteer")[0]
        r = TestClient(main.app, client=("1.2.3.4", 50000)).post("/api/research/start", json={"code": ma, **BAT_DAU})
        assert r.status_code == 200
    finally:
        main.app.dependency_overrides.clear()
    n = db.participants.find_one({})
    assert n["consent_version"] == "v2" == config.CONSENT_PHIEN_BAN_HIEN_TAI and n["consent"] is True and consent.co_dieu_khoan_ai(n)


def test_huong1_khong_bi_dong_toi():
    """Hướng 1 (form1_web.py, survey1*) không thuộc đợt này: không nhắc tới consent_version."""
    for f in ("src/sparkmind/form1_web.py", "server/huong1_web.py", "web/survey1.js", "web/survey1_gui.js"):
        assert "consent_version" not in (GOC / f).read_text(encoding="utf-8"), f


# ---------- AI chỉ chấm người đã đồng ý v2 ----------
def loc(db, tasks=("g1", "g3")):
    return store.loc_theo_consent(db, "b", store.muc_cua_dot(db, "b", list(tasks)))


def test_nguoi_khong_co_consent_version_bi_ai_bo_qua():
    duoc, bo = loc(tao_db(consent_version=None))
    assert duoc == [] and bo == 3


def test_nguoi_v1_bi_bo_qua_v2_v3_duoc_chap_nhan():
    assert loc(tao_db("v1"))[1] == 3
    assert loc(tao_db("v2"))[1] == 0 and len(loc(tao_db("v2"))[0]) == 3
    assert loc(tao_db("v3"))[1] == 0   # v3 trở lên vẫn có điều khoản AI


def test_muc_khong_tim_thay_nguoi_lam_bai_thi_bo_qua():
    db = tao_db("v2")
    db.participants.delete_many({})
    assert loc(db)[1] == 3


def test_dry_run_hien_so_muc_bo_qua_va_khong_gui_gi(monkeypatch, capsys):
    db = tao_db(consent_version=None)
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: pytest.fail("dry-run không được tạo client"))
    ai_score.main(["--batch", "b"])
    ra = capsys.readouterr().out
    assert "DRY-RUN" in ra and "skipped_no_ai_consent: 3" in ra and "Số lần gọi API dự kiến: 0" in ra
    assert db.ai_scores.count_documents({}) == 0


def test_apply_khong_goi_api_cho_nguoi_chua_dong_y(monkeypatch, capsys):
    db = tao_db(consent_version="v1")
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: pytest.fail("không được tạo client khi không còn mục hợp lệ"))
    ai_score.main(["--batch", "b", "--apply"])
    assert "skipped_no_ai_consent: 3" in capsys.readouterr().out
    assert db.ai_scores.count_documents({}) == 0 and db.audit_log.count_documents({}) == 0


def test_apply_chi_gui_nguoi_v2_va_tom_tat_co_so_bo_qua(monkeypatch, capsys):
    db = tao_db("v2")
    db.rating_items.insert_one({"item_code": "G1-0009", "game": 1, "noi_dung": {"do_vat": "Gạch", "cong_dung": "KHONG-GUI-DUOC"}, "participant_id": "P-CU",
                                "data_label": "pilot", "rating_batch": "b", "bai_ma": "B-0002", "thu_tu": 9, "prompt_id": "x"})
    db.participants.insert_one({"_id": "P-CU", "data_label": "pilot"})   # bản ghi cũ: không có consent_version
    client = ClientGia()
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: client)
    ai_score.main(["--batch", "b", "--apply"])
    ra = capsys.readouterr().out
    assert "skipped_no_ai_consent: 1" in ra and db.ai_scores.count_documents({}) == 3
    assert db.ai_scores.count_documents({"item_code": "G1-0009"}) == 0 and "KHONG-GUI-DUOC" not in json.dumps(client.goi, ensure_ascii=False)


def test_limit_ap_dung_sau_khi_loc_consent(monkeypatch, capsys):
    db = tao_db("v2")
    db.rating_items.insert_one({"item_code": "G1-0000", "game": 1, "noi_dung": {"do_vat": "Gạch", "cong_dung": "x"}, "participant_id": "P-CU",
                                "data_label": "pilot", "rating_batch": "b", "bai_ma": "B-0002", "thu_tu": 0, "prompt_id": "x"})   # thu_tu nhỏ nhất: đứng đầu
    db.participants.insert_one({"_id": "P-CU"})
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: ClientGia())
    ai_score.main(["--batch", "b", "--apply", "--limit", "1"])
    assert db.ai_scores.count_documents({}) == 1 and db.ai_scores.count_documents({"item_code": "G1-0000"}) == 0


def test_khong_co_tham_so_bo_qua_kiem_tra_consent():
    ma = (GOC / "scripts/ai_score.py").read_text(encoding="utf-8")
    assert "consent" not in "".join(d for d in ma.splitlines() if "add_argument" in d).lower()


# ---------- báo cáo chỉ đọc ----------
def test_bao_cao_consent_dem_dung_va_khong_in_thong_tin_ca_nhan(monkeypatch, capsys):
    db = tao_db("v1")   # người PID: v1, nhãn pilot
    db.participants.insert_many([{"_id": "A", "consent_version": "v2", "data_label": "that", "email": "a@x.vn"}, {"_id": "B", "data_label": "pilot", "email": "b@x.vn"},
                                 {"_id": "C", "consent_version": "lạ", "email": "c@x.vn"}, {"_id": "D", "consent_version": "v2", "data_label": "thu"}])
    for ma, pid in (("S1", PID), ("S2", "A")):
        db.rating_items.insert_one({"item_code": ma, "game": 1, "noi_dung": {}, "participant_id": pid, "rating_batch": "b", "thu_tu": 50})
        db.ai_scores.insert_one({"item_code": ma, "model": "m", "prompt_version": "p", "status": "ok"})
    truoc = {c: list(db[c].find({})) for c in db.list_collection_names()}
    monkeypatch.setattr(consent_report, "lay_db", lambda: db)
    consent_report.main()
    ra = capsys.readouterr().out
    assert consent_report.dem_nguoi(db) == {("v1", "pilot"): 2, ("v2", "that"): 1, ("v1", "that"): 1, ("v2", "thu"): 1}
    assert store.dem_ai_scores_theo_consent(db) == {"v1": 1, "v2": 1}
    assert "1 mục thuộc người đồng ý bản cũ" in ra
    assert not any(x in ra for x in ("@", "P-SECRET", "email"))
    assert {c: list(db[c].find({})) for c in db.list_collection_names()} == truoc   # không ghi, sửa, xóa gì


def test_bao_cao_va_bo_loc_khong_co_lenh_ghi():
    for f in ("scripts/consent_report.py", "src/sparkmind/consent.py"):
        ma = (GOC / f).read_text(encoding="utf-8")
        assert not any(t in ma for t in ("insert_", "update_", "delete_", "replace_", "drop", "bulk_write", "create_index")), f


# ---------- nội dung và màn "Xem chi tiết" ----------
def test_api_noi_dung_consent_tra_ve_file_v2():
    r = TestClient(main.app).get("/api/content/consent-details")
    assert r.status_code == 200 and r.json()["version"] == "v2"
    assert r.json()["text"] == (GOC / "content/consent_details_v2.md").read_text(encoding="utf-8")


def test_chu_o_tick_va_khoa_json():
    d = json.loads((GOC / "content/research_ui.json").read_text(encoding="utf-8"))["dong_y"]
    assert d["o_dong_y"].startswith("Tôi đồng ý với Điều khoản sử dụng") and d["xem_chi_tiet"] == "Xem chi tiết"
    assert "o_nguoi_lon" in d and "“Xem chi tiết”" in d["o_nguoi_lon"]


def test_app_js_giu_logic_o_phu_huynh_va_gan_lien_ket_vao_o_1():
    app = (GOC / "web/app.js").read_text(encoding="utf-8")
    assert 'oTich("dongY", u.dong_y.o_dong_y, lienKetChiTiet())' in app
    assert 'oTich("nguoiLon", u.dong_y.o_nguoi_lon)' in app and "canNguoiLon && !t.nguoiLon" in app
    html = (GOC / "web/index.html").read_text(encoding="utf-8")
    assert html.index("markdown.js") < html.index("consent_chi_tiet.js") < html.index("/play/app.js")


@pytest.mark.skipif(not NODE, reason="không có node")
def test_trinh_duyet_man_chi_tiet_giu_tick_va_markdown_an_toan():
    r = subprocess.run([NODE, str(Path(__file__).with_name("consent_dom_test.js")), str(GOC)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def test_huong1_o_tick_nam_o_phan_a_giong_huong_2():
    """Hướng 1: ô đồng ý có liên kết "Xem chi tiết", nằm ở màn phần A (cùng thẻ với ô phụ huynh), nạp đủ file màn chi tiết."""
    js = (GOC / "web/survey1.js").read_text(encoding="utf-8")
    assert 'oTich("dongY", s1.ui.dong_y.o_dong_y, lienKetChiTiet()), hopNguoiLon' in js
    assert 'loiTai("dongY", tt.ui.loi.thieu_dong_y)' in js
    html = (GOC / "web/survey1.html").read_text(encoding="utf-8")
    assert html.index("markdown.js") < html.index("consent_chi_tiet.js") < html.index("/play/app.js")
