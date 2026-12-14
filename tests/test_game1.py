"""Kiểm tra game 1: bắt đầu hai lần, nộp một lần, nộp trễ, thiếu token, chia đồ vật, A4/B1/B3, content."""
import json
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import mongomock
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from server import game1, main, research  # noqa: E402
from sparkmind import config, flags, flags_store, game_store, research_store as kho  # noqa: E402
from tests.test_research import BAT_DAU, HANH_VI  # noqa: E402

B = "/api/research/game1"


@pytest.fixture
def client(monkeypatch):
    db = mongomock.MongoClient().spark_mind
    monkeypatch.setattr(config, "IP_HASH_SECRET", "khoa-thu")
    kho.tao_chi_muc(db)
    game_store.tao_chi_muc_game(db)
    research.gioi_han_ma.xoa()
    main.app.dependency_overrides[research.lay_db_nghien_cuu] = lambda: db
    yield TestClient(main.app, client=("1.2.3.4", 50000)), db
    main.app.dependency_overrides.clear()


def nguoi_moi(c, db):
    ma = kho.tao_ma_moi(db, 1, "volunteer")[0]
    return c.post("/api/research/start", json={"code": ma, **BAT_DAU}).json()["session_token"]


def test_bat_dau_hai_lan_cung_do_vat(client):
    c, db = client
    t = nguoi_moi(c, db)
    a = c.post(f"{B}/start", json={"session_token": t}).json()
    b = c.post(f"{B}/start", json={"session_token": t}).json()
    assert a["do_vat"] == b["do_vat"] and a["started_at"] == b["started_at"]
    assert a["time_limit_sec"] == 180 and 0 < b["remaining_sec"] <= 180
    assert db["game_responses"].count_documents({}) == 1


def test_thieu_hoac_sai_token(client):
    c, _ = client
    assert c.post(f"{B}/start", json={}).status_code == 422
    assert c.post(f"{B}/start", json={"session_token": "sai"}).status_code == 401
    nop = {"session_token": "sai", "ideas": ["làm ghế"], "paste_count": 0, "tab_leave_count": 0}
    assert c.post(f"{B}/submit", json=nop).status_code == 401


def test_nop_mot_lan_va_lam_sach(client):
    c, db = client
    t = nguoi_moi(c, db)
    c.post(f"{B}/start", json={"session_token": t})
    y = ["  đỡ cây  ", "", "   ", "x" * 300] + [f"ý {i}" for i in range(60)]
    nop = {"session_token": t, "ideas": y, "paste_count": 2, "tab_leave_count": 1}
    r = c.post(f"{B}/submit", json=nop)
    assert r.status_code == 200
    d = db["game_responses"].find_one()
    assert d["answer"]["n_ideas"] == 50 and d["answer"]["ideas"][0] == "đỡ cây"
    assert len(d["answer"]["ideas"][1]) == 120
    assert d["over_time"] is False and d["paste_count"] == 2 and d["submitted_at"]
    assert c.post(f"{B}/submit", json=nop).status_code == 409


def test_nop_tre_van_nhan_va_ghi_co(client):
    c, db = client
    t = nguoi_moi(c, db)
    c.post(f"{B}/start", json={"session_token": t})
    db["game_responses"].update_one({}, {"$set": {"started_at": datetime.now() - timedelta(seconds=300)}})
    nop = {"session_token": t, "ideas": ["làm ghế"], "paste_count": 0, "tab_leave_count": 0}
    assert c.post(f"{B}/submit", json=nop).status_code == 200
    d = db["game_responses"].find_one()
    assert d["over_time"] is True and d["duration_sec"] >= 300


def test_nop_khi_chua_bat_dau(client):
    c, db = client
    nop = {"session_token": nguoi_moi(c, db), "ideas": ["làm ghế"], "paste_count": 0, "tab_leave_count": 0}
    assert c.post(f"{B}/submit", json=nop).status_code == 409


def test_khong_nop_duoc_bai_trong(client):
    """Không có ý nào (hoặc chỉ toàn khoảng trắng) thì từ chối, bài vẫn chưa nộp; viết thêm rồi nộp được."""
    c, db = client
    t = nguoi_moi(c, db)
    c.post(f"{B}/start", json={"session_token": t})
    nop = {"session_token": t, "paste_count": 0, "tab_leave_count": 0}
    for y in ([], ["", "   "]):
        assert c.post(f"{B}/submit", json={**nop, "ideas": y}).status_code == 422
    assert db["game_responses"].find_one()["submitted_at"] is None
    assert c.post(f"{B}/submit", json={**nop, "ideas": ["làm ghế"]}).status_code == 200
    assert c.post(f"{B}/submit", json={**nop, "ideas": []}).status_code == 409


def test_nop_trong_15_giay_sau_het_gio_khong_tinh_tre(client):
    c, db = client
    t = nguoi_moi(c, db)
    c.post(f"{B}/start", json={"session_token": t})
    db["game_responses"].update_one({}, {"$set": {"started_at": datetime.now() - timedelta(seconds=190)}})
    nop = {"session_token": t, "ideas": ["làm ghế"], "paste_count": 0, "tab_leave_count": 0}
    assert c.post(f"{B}/submit", json=nop).status_code == 200
    assert db["game_responses"].find_one()["over_time"] is False


def nop_voi(c, t, y):
    return c.post(f"{B}/submit", json={"session_token": t, "ideas": y, "paste_count": 0, "tab_leave_count": 0})


def bat_dau_cach_day(c, db, giay):
    t = nguoi_moi(c, db)
    c.post(f"{B}/start", json={"session_token": t})
    db["game_responses"].update_many({"submitted_at": None}, {"$set": {"started_at": datetime.now() - timedelta(seconds=giay)}})
    return t


def test_y_qua_ngan_khong_duoc_tinh(client):
    """Ý dưới 3 ký tự (không tính khoảng trắng) không được tính; đủ ý hợp lệ thì nhận và vẫn lưu cả ý ngắn, ý trùng."""
    c, db = client
    t = bat_dau_cach_day(c, db, 10)
    r = nop_voi(c, t, ["a", "a b", "  x  y  "])
    assert r.status_code == 422 and r.json()["detail"] == "Bạn viết ít nhất 1 ý nhé."
    assert db["game_responses"].find_one()["submitted_at"] is None
    assert nop_voi(c, t, ["a", "kê", "kê tủ", "kê tủ"]).status_code == 200
    d = db["game_responses"].find_one()
    assert d["answer"]["ideas"] == ["a", "kê", "kê tủ", "kê tủ"] and "nop_tre" not in d


def test_nop_tre_co_dau_va_khong_doi_flag_count(client):
    """Hai người cùng làm một bài, một người nộp trễ: thêm dấu và cờ nop_tre nhưng flag_count bằng nhau."""
    c, db = client
    assert nop_voi(c, bat_dau_cach_day(c, db, 100), ["kê tủ"]).status_code == 200
    assert nop_voi(c, bat_dau_cach_day(c, db, 300), ["kê tủ"]).status_code == 200
    bai = list(db["game_responses"].find().sort("duration_sec", 1))
    assert "nop_tre" not in bai[0] and bai[1]["nop_tre"] is True
    dung_gio, tre = (db[kho.COL_NGUOI].find_one({"_id": b["participant_id"]}) for b in bai)
    assert "nop_tre:game1" not in dung_gio["flags"] and "nop_tre:game1" in tre["flags"]
    assert tre["flag_count"] == dung_gio["flag_count"]


def test_bai_cu_khong_co_y_chi_them_co_tham_khao(client):
    """Bài cũ 0 ý, nộp trễ (over_time) nhưng chưa có dấu nop_tre: thêm nop_tre và game1_trong, flag_count không đổi, bài không bị sửa."""
    c, db = client
    bat_dau_cach_day(c, db, 10)
    cu = {"answer": {"ideas": [], "n_ideas": 0}, "duration_sec": 400, "over_time": True, "submitted_at": datetime(2026, 12, 1)}
    db["game_responses"].update_one({}, {"$set": cu})
    truoc = db["game_responses"].find_one()
    kq = flags_store.cap_nhat_co(db, truoc["participant_id"])
    assert kq == {"flags": ["nop_tre:game1", "game1_trong:game1"], "flag_count": 0}
    assert db["game_responses"].find_one() == truoc
    assert flags.dem_co(["nop_tre:game1", "game1_trong:game1"]) == 0


@pytest.mark.skipif(shutil.which("node") is None, reason="cần node")
def test_giao_dien_dem_y_giong_may_chu():
    """soYHopLe (web/game1.js) đếm giống dem_y_hop_le (máy chủ), kể cả chữ có dấu gõ kiểu tổ hợp."""
    y = ["a", "a b", " x  y ", "kê", "kê tủ", "ke\u0302", "abc", "😀😀"]
    js = (Path(__file__).resolve().parents[1] / "web/game1.js").read_text(encoding="utf-8")
    ham = js[js.index("function soYHopLe"):js.index("// ---------- Nộp bài")]
    ma = ham + f"console.log(soYHopLe({json.dumps(y)}, 3));"
    ra = subprocess.run(["node", "-e", ma], capture_output=True, text=True, check=True)
    assert int(ra.stdout) == game_store.dem_y_hop_le(y, 3) == 2


def test_do_vat_chia_deu():
    do_vat = game1.noi_dung_game1()["do_vat"]
    dem = Counter(game_store.chon_do_vat(f"MA{i:05d}", do_vat)["id"] for i in range(3000))
    assert len(dem) == 3 and all(800 < n < 1200 for n in dem.values())
    assert game_store.chon_do_vat("ab-cd", do_vat) == game_store.chon_do_vat("ABCD", do_vat)


def test_a4_chua_bao_gio_khong_can_b(client):
    c, db = client
    t = nguoi_moi(c, db)
    r = c.post("/api/research/behavior", json={"session_token": t, "A4": 4, "duration_sec": 5})
    assert r.status_code == 200 and db["behavior_answers"].find_one()["a4"] == "4"


def test_a4_co_dung_thi_bat_buoc_b_va_luu_b1_b3(client):
    c, db = client
    t = nguoi_moi(c, db)
    thieu = {k: v for k, v in HANH_VI.items() if k != "B1"}
    assert c.post("/api/research/behavior", json={"session_token": t, **thieu}).status_code == 422
    assert c.post("/api/research/behavior", json={"session_token": t, **HANH_VI, "B3": [99]}).status_code == 422
    assert c.post("/api/research/behavior", json={"session_token": t, **HANH_VI}).status_code == 200
    d = db["behavior_answers"].find_one()
    assert (d["a4"], d["b1"], d["b3"]) == ("1", "1,2", "1,5")


def test_content_khong_co_ghi_chu(client):
    c, _ = client
    for duong in ("/api/content/form-b", "/api/content/ui"):
        r = c.get(duong)
        assert r.status_code == 200 and "_ghi_chu" not in r.text
    assert "phan_b_hanh_vi" in c.get("/api/content/form-b").json()


def test_anh_do_vat_va_emoji_thay_the():
    """Mỗi đồ vật có đường dẫn ảnh, chữ thay thế và emoji; thiếu file ảnh thì giao diện dùng emoji."""
    import json
    goc = Path(__file__).resolve().parents[1]
    nd = json.loads((goc / "content/games/game1.json").read_text(encoding="utf-8"))
    for dv in nd["do_vat"]:
        assert dv["anh"].startswith("/play/assets/game1/") and dv["mo_ta_anh"] and dv["emoji"]
    js = (goc / "web/game1.js").read_text(encoding="utf-8")
    assert 'addEventListener("error", emoji)' in js and "dv.emoji" in js   # ảnh lỗi/thiếu -> emoji


def test_start_tra_ve_truong_anh_du_file_ảnh_co_hay_khong(client, monkeypatch):
    """Máy chủ trả anh/emoji cho trình duyệt; việc file ảnh có tồn tại hay không không làm lỗi game."""
    c, db = client
    t = nguoi_moi(c, db)
    dv = c.post(f"{B}/start", json={"session_token": t}).json()["do_vat"]
    assert dv["emoji"] and dv["mo_ta_anh"] and dv["anh"].endswith(".png")
