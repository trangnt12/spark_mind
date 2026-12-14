"""Kiểm tra chấm điểm trên web theo BÀI (mỗi bài = phần làm của một người chơi): rút mẫu theo người, giao diện người chấm, khóa đợt,
hai người chấm không thấy nhau, xuất CSV, phân quyền theo vai trò, giới hạn tốc độ, dọn dữ liệu thử có kèm điểm chấm.
Dùng DB giả (mongomock); không chạm MongoDB thật."""
import csv
import io
import json
import re
import sys
from pathlib import Path

import mongomock
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from server import admin_rating_api, main, rate_api, research  # noqa: E402
from sparkmind import du_lieu_thu, rating_sample, rating_store, user_store  # noqa: E402
from sparkmind.research_store import LoiNghiepVu  # noqa: E402

MK = "mat-khau-dai-12-ky-tu"
GOC = {"Origin": "http://testserver"}
EMAIL = "nguoi.choi.bi.mat@gmail.com"
T1, T2 = "g3_t1", "g3_t2"
DIEM3 = {"them_y_moi": 3, "khac_goc": 3, "kha_thi": 3}


@pytest.fixture
def db():
    d = mongomock.MongoClient().spark_mind
    user_store.tao_chi_muc_user(d)
    rating_store.tao_chi_muc_cham(d)
    main.app.dependency_overrides[research.lay_db_nghien_cuu] = lambda: d
    yield d
    main.app.dependency_overrides.clear()


def vao(db, ten, role, ip):
    user_store.tao_user(db, ten, ten, role, MK, "test", bat_buoc_doi_mk=False)
    c = TestClient(main.app, client=(ip, 5))
    r = c.post("/api/auth/login", json={"username": ten, "password": MK}, headers=GOC)
    c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    return c


def nguoi_choi(db, nhan, so_game1=3, y=None, co_game3=True, dong_y="v2"):
    """Một người chơi đã nộp game 1 (đồ vật gạch) và game 3 (cả hai tình huống), có email để kiểm tra không rò."""
    pid = ObjectId()
    db["participants"].insert_one({"_id": pid, "email": EMAIL, "data_label": nhan, "ip_hash": "abc", "consent_version": dong_y})
    y = y or [f"dùng gạch làm đồ vật số {pid}-{i}" for i in range(so_game1)]
    db["game_responses"].insert_one({"participant_id": pid, "game": 1, "data_label": nhan, "prompt_id": "g1_gach", "submitted_at": 1,
                                     "answer": {"ideas": y, "n_ideas": len(y)}})
    if co_game3:
        db["game_responses"].insert_one({"participant_id": pid, "game": 3, "data_label": nhan, "prompt_id": "game3", "submitted_at": 1,
                                         "answer": {"tinh_huong": [{"tinh_huong_id": T1, "noi_dung": f"ý tưởng một của {pid}"},
                                                                   {"tinh_huong_id": T2, "noi_dung": f"ý tưởng hai của {pid}"}]}})
    return pid


@pytest.fixture
def du_lieu(db):
    for _ in range(12):
        nguoi_choi(db, "thu")
    nguoi_choi(db, "that")
    return db


def rut(db, **kw):
    """Rút mẫu theo người. Mặc định: nhãn thu, đợt dot1, 2 người (mỗi người 3 ý + 2 ô game 3 = 10 mục), seed 7."""
    tham_so = {"nhan": "thu", "ten_dot": "dot1", "n_nguoi": 2, "toi_da_y1": None, "seed": 7, "dry_run": False}
    tham_so.update(kw)
    return rating_sample.rut_mau(db, tham_so["nhan"], tham_so["ten_dot"], tham_so["n_nguoi"], tham_so["toi_da_y1"], tham_so["seed"],
                                 dry_run=tham_so["dry_run"], user={"username": "t", "role": "admin"})


def muc_cua(db, dot="dot1"):
    return list(db["rating_items"].find({"rating_batch": dot}).sort("thu_tu", 1))


def theo_bai(db, dot="dot1"):
    """{bai_ma: [mục theo thứ tự]} theo thứ tự bài đã trộn."""
    kq = {}
    for m in muc_cua(db, dot):
        kq.setdefault(m["bai_ma"], []).append(m)
    return kq


# ---------- Rút mẫu theo người ----------

def test_rut_dung_so_nguoi_va_moi_bai_du_hai_phan(du_lieu):
    kq = rut(du_lieu, n_nguoi=5)
    assert (kq["so_nguoi"], kq["thieu"], kq["tong_y1"], kq["tong_bai2"], kq["tb_y1"], kq["tong"]) == (5, 0, 15, 10, 3, 25)
    bai = theo_bai(du_lieu)
    assert len(bai) == 5 and len({m["participant_id"] for ds in bai.values() for m in ds}) == 5
    for ds in bai.values():
        assert [m["game"] for m in ds] == [1, 1, 1, 3, 3]                       # Phần 1 rồi Phần 2
        assert [m["prompt_id"] for m in ds[3:]] == [T1, T2] and len({m["participant_id"] for m in ds}) == 1
    assert all(m["data_label"] == "thu" for m in muc_cua(du_lieu))               # không rút nhãn that
    assert du_lieu["audit_log"].count_documents({"action": "rating_sample"}) == 1


def test_gioi_han_so_y_game1_moi_nguoi_giu_thu_tu_viet(du_lieu):
    kq = rut(du_lieu, n_nguoi=4, toi_da_y1=2)
    assert (kq["tong_y1"], kq["tong_bai2"], kq["tb_y1"]) == (8, 8, 2)
    for ds in theo_bai(du_lieu).values():
        y = [m["noi_dung"]["cong_dung"] for m in ds if m["game"] == 1]
        assert len(y) == 2 and [m["game"] for m in ds] == [1, 1, 3, 3]
        goc = [x for x in y]
        assert goc == sorted(goc, key=lambda c: int(c.rsplit("-", 1)[1]))      # đúng thứ tự người chơi viết (y0 trước y1 trước y2)
    du_lieu["rating_items"].delete_many({})
    du_lieu["rating_batches"].delete_many({})
    assert rut(du_lieu, n_nguoi=3, toi_da_y1=50)["tong_y1"] == 9               # giới hạn lớn hơn số ý có: lấy hết


def test_ma_bai_va_ma_muc_an_danh_lien_tuc(du_lieu):
    rut(du_lieu, n_nguoi=6)
    muc = muc_cua(du_lieu)
    assert [m["thu_tu"] for m in muc] == list(range(1, 31))                       # thứ tự mục liên tục
    bai = theo_bai(du_lieu)
    assert list(bai) == [f"B-{i:04d}" for i in range(1, 7)]                      # mã bài cấp theo thứ tự đã trộn
    assert [ds[0]["thu_tu_bai"] for ds in bai.values()] == list(range(1, 7))
    pid = {str(m["participant_id"]) for m in muc}
    assert all(re.fullmatch(r"B-\d{4}", m["bai_ma"]) and not any(p in m["bai_ma"] or p in m["item_code"] for p in pid) for m in muc)
    assert len({m["item_code"] for m in muc}) == 30


def test_thu_tu_bai_duoc_tron_khong_theo_thu_tu_nguoi_choi(du_lieu):
    rut(du_lieu, n_nguoi=12)
    pid = [str(ds[0]["participant_id"]) for ds in theo_bai(du_lieu).values()]
    assert pid != sorted(pid)                                                     # xác suất trùng 1/12! (và đã cố định bằng seed 7)


def test_seed_lap_lai_cung_mau_cung_thu_tu_va_seed_khac_ra_mau_khac(du_lieu):
    def mau(seed, dot):
        rut(du_lieu, seed=seed, ten_dot=dot, n_nguoi=6, toi_da_y1=2)
        return [(str(m["participant_id"]), m["nguon_khoa"], m["game"]) for m in muc_cua(du_lieu, dot)]
    a, b, c = mau(3, "a"), mau(3, "b"), mau(4, "c")
    assert a == b                                                                 # cùng seed: cùng người, cùng ý được chọn, cùng thứ tự đã trộn
    assert a != c


def test_rut_bo_sung_noi_them_bai_moi_khong_lap_nguoi(du_lieu):
    rut(du_lieu, n_nguoi=5, seed=1)
    truoc = {str(m["participant_id"]) for m in muc_cua(du_lieu)}
    with pytest.raises(LoiNghiepVu) as e:
        rut(du_lieu, n_nguoi=5, seed=2)                                           # cùng đợt mà seed khác: không cho
    assert e.value.noi_dung == "dot_khac_tham_so"
    rut(du_lieu, n_nguoi=5, seed=1)                                               # rút thêm: lấy tiếp trong danh sách đã lưu
    bai = theo_bai(du_lieu)
    nguoi = [str(ds[0]["participant_id"]) for ds in bai.values()]
    assert len(bai) == 10 and len(set(nguoi)) == 10 and truoc == set(nguoi[:5])   # người cũ đứng trước, người mới nối thêm
    assert list(bai) == [f"B-{i:04d}" for i in range(1, 11)] and [ds[0]["thu_tu_bai"] for ds in bai.values()] == list(range(1, 11))
    assert len(muc_cua(du_lieu)) == 50
    sau = rut(du_lieu, n_nguoi=200, seed=1)                                       # đòi nhiều hơn số còn lại: lấy hết 2 người, báo thiếu
    assert sau["so_nguoi"] == 2 and sau["thieu"] == 198 and len(theo_bai(du_lieu)) == 12


def test_dry_run_khong_ghi_gi_va_bao_thieu_nguoi(du_lieu):
    kq = rut(du_lieu, n_nguoi=20, dry_run=True)
    assert kq["dry_run"] and kq["so_nguoi"] == 12 and kq["thieu"] == 8 and kq["tong_y1"] == 36 and kq["tong_bai2"] == 24 and kq["tong"] == 60
    assert du_lieu["rating_items"].count_documents({}) == 0 and du_lieu["rating_batches"].count_documents({}) == 0
    assert du_lieu["audit_log"].count_documents({}) == 0


def test_chi_nguoi_du_dieu_kien_va_chi_y_hop_le_va_nhan_that_khop_ca_thieu_nhan(db):
    nguoi_choi(db, "that", y=["gạch", "dùng gạch làm bếp nướng", "Dùng gạch làm bếp nướng!", "x"])   # chỉ 1 ý hợp lệ (tên đồ vật, trùng, quá ngắn bị loại)
    pid = nguoi_choi(db, "that", y=["kê chân bàn cho khỏi lắc"])
    db["game_responses"].update_many({"participant_id": pid}, {"$unset": {"data_label": ""}})    # thiếu nhãn = that
    nguoi_choi(db, "that", y=["gạch", "x"])                                       # không có ý hợp lệ nào: không thành bài
    nguoi_choi(db, "that", so_game1=3, co_game3=False)                             # chưa nộp game 3: không đủ điều kiện
    kq = rut(db, nhan="that", n_nguoi=10, dry_run=True)
    assert kq["so_nguoi"] == 2 and kq["tong_y1"] == 2 and kq["tong_bai2"] == 4 and kq["thieu"] == 8


def test_tham_so_sai_va_dot_khac_nhan_hoac_da_khoa(du_lieu):
    for kw in ({"nhan": "abc"}, {"ten_dot": "co dau cach"}, {"n_nguoi": 0}, {"seed": "x"}, {"toi_da_y1": 0}, {"toi_da_y1": "3"}):
        with pytest.raises(LoiNghiepVu):
            rut(du_lieu, **kw)
    rut(du_lieu)
    with pytest.raises(LoiNghiepVu) as e:
        rut(du_lieu, nhan="pilot")
    assert e.value.noi_dung == "dot_khac_nhan"
    rating_store.dat_khoa_dot(du_lieu, "dot1", True)
    with pytest.raises(LoiNghiepVu) as e:
        rut(du_lieu)
    assert e.value.noi_dung == "dot_da_khoa"


def tao_dot_kieu_cu(db, ten="dot_cu", raters=None):
    """Đợt rút theo mục như trước (mục không có bai_ma)."""
    db["rating_batches"].insert_one({"name": ten, "data_label": "thu", "raters": raters or [], "locked": False, "created_at": __import__("datetime").datetime(2026, 11, 1)})
    db["rating_items"].insert_one({"item_code": "G1-9001", "game": 1, "noi_dung": {"do_vat": "Viên gạch", "cong_dung": "kê chân bàn"}, "participant_id": ObjectId(),
                                   "nguon_khoa": "y0", "prompt_id": "g1_gach", "data_label": "thu", "rating_batch": ten, "thu_tu": 1})


def test_dot_kieu_cu_khong_rut_them_duoc(du_lieu):
    tao_dot_kieu_cu(du_lieu)
    with pytest.raises(LoiNghiepVu) as e:
        rut(du_lieu, ten_dot="dot_cu")
    assert e.value.noi_dung == "dot_kieu_cu" and rating_store.dot_kieu_cu(du_lieu, "dot_cu") is True


def test_script_rut_mau_chay_o_che_do_xem_truoc(du_lieu, monkeypatch, capsys):
    import make_rating_sample as s
    monkeypatch.setattr(s, "lay_db", lambda: du_lieu)
    s.main(["--label", "thu", "--batch", "kich_ban", "--n-people", "3", "--max-ideas", "2", "--seed", "1"])
    out = capsys.readouterr().out
    assert "DRY-RUN" in out and "3 người" in out and du_lieu["rating_items"].count_documents({}) == 0
    s.main(["--label", "thu", "--batch", "kich_ban", "--n-people", "3", "--max-ideas", "2", "--seed", "1", "--apply"])
    assert du_lieu["rating_items"].count_documents({}) == 12                      # 3 người x (2 ý + 2 ô game 3)


# ---------- Người chấm: danh sách bài, chấm một bài ----------

@pytest.fixture
def he(du_lieu):
    """Một đợt đã rút (2 bài, mỗi bài 3 ý + 2 ô game 3), hai người chấm, một admin, một viewer."""
    rut(du_lieu)
    ten = {r: vao(du_lieu, r, "rater", f"10.0.0.{i}") for i, r in enumerate(("cham1", "cham2"), 1)}
    return {"db": du_lieu, "r1": ten["cham1"], "r2": ten["cham2"], "admin": vao(du_lieu, "admin1", "admin", "10.0.1.1"),
            "viewer": vao(du_lieu, "viewer1", "viewer", "10.0.1.2")}


def ma_muc(he, game):
    return next(m["item_code"] for m in muc_cua(he["db"]) if m["game"] == game)


def ds_bai(c):
    return c.get("/api/rate/bai").json()


def mo_bai(c, ma):
    return c.get(f"/api/rate/bai/{ma}")


def bai_cua_muc(he, ma):
    return he["db"]["rating_items"].find_one({"item_code": ma})["bai_ma"]


def rating_cua(he, nguoi, ma):
    """Điểm của CHÍNH người gọi cho một mục, đọc qua API bài."""
    return next(m for m in mo_bai(he[nguoi], bai_cua_muc(he, ma)).json()["muc"] if m["item_code"] == ma)["rating"]


def so_muc_xong(c):
    return sum(b["so_cham"] for b in ds_bai(c)["bai"])


def gui_bai(c, bai_ma, muc, ma_http=200):
    r = c.put(f"/api/rate/bai/{bai_ma}", json={"muc": muc}, headers=GOC)
    assert r.status_code == ma_http, r.text
    return r


def diem_day_du(m, nhom="A"):
    return {"item_code": m["item_code"], "diem": {"nhom": nhom} if m["game"] == 1 else DIEM3, "thoi_gian_cham_giay": 10}


def cham_bai_xong(he, nguoi, bai_ma, nhom="A"):
    muc = theo_bai(he["db"])[bai_ma]
    return gui_bai(he[nguoi], bai_ma, [diem_day_du(m, nhom) for m in muc]).json()


def test_nguoi_cham_thay_danh_sach_bai_theo_thu_tu_va_tien_do(he):
    d = ds_bai(he["r1"])
    assert d["tong"] == 2 and (d["xong"], d["dang_do"], d["chua"]) == (0, 0, 2) and list(map(lambda b: b["bai_ma"], d["bai"])) == list(theo_bai(he["db"]))
    assert d["bai"][0] == {"bai_ma": "B-0001", "dot": "dot1", "vi_tri": 1, "so_y1": 3, "so_bai2": 2, "tong_muc": 5, "so_cham": 0, "trang_thai": "chua"}
    assert d["tiep_ma"] == "B-0001" and ds_bai(he["r2"])["bai"] == d["bai"]       # hai người cùng một tập bài, cùng thứ tự


def test_noi_dung_bai_chi_co_truong_cho_phep_khong_ro_ri(he):
    nguoi_choi_ids = [str(p["_id"]) for p in he["db"]["participants"].find()]
    r = mo_bai(he["r1"], "B-0001")
    assert r.status_code == 200
    d = r.json()
    assert set(d) == {"bai_ma", "vi_tri", "tong_bai", "locked", "trang_thai", "truoc_ma", "sau_ma", "muc"} and (d["vi_tri"], d["tong_bai"], d["truoc_ma"], d["sau_ma"]) == (1, 2, None, "B-0002")
    assert [m["game"] for m in d["muc"]] == [1, 1, 1, 3, 3] and all(set(m) == {"item_code", "game", "noi_dung", "rating"} for m in d["muc"])
    noi_dung = "".join(x for m in d["muc"] for k, x in m["noi_dung"].items() if k in ("y_tuong", "cong_dung"))
    sach = r.text
    for x in [m["noi_dung"].get("y_tuong", "") for m in d["muc"]] + [m["noi_dung"].get("cong_dung", "") for m in d["muc"]]:
        sach = sach.replace(x, "")
    for cam in [EMAIL, "ip_hash", "participant", "data_label", "flags", "prompt_id", "nguon_khoa", "seed", "thu_tu", "cham2", *nguoi_choi_ids]:
        assert cam not in sach, cam
    assert noi_dung and he["r1"].get("/api/rate/guide").json()["game1"]["nhom"][0]["ma"] == "A"
    g = he["r1"].get("/api/rate/guide").json()
    assert [n["ma"] for n in g["game1"]["nhom"]] == list("ABCDEFGH") and len(g["game3"]["tieu_chi"]) == 3
    assert "participant" not in ds_bai_text(he["r1"]) and "noi_dung" not in ds_bai_text(he["r1"])   # danh sách không có nội dung


def ds_bai_text(c):
    return c.get("/api/rate/bai").text


def test_cham_game1_luu_sua_va_f5_van_con(he):
    ma = ma_muc(he, 1)
    bai = bai_cua_muc(he, ma)
    r = gui_bai(he["r1"], bai, [{"item_code": ma, "diem": {"nhom": "C"}, "ghi_chu": " hợp lý ", "thoi_gian_cham_giay": 12}])
    assert r.json()["trang_thai"] == "dang_do" and r.json()["so_cham"] == 1       # mới chấm 1/5 mục: bài còn đang dở
    assert rating_cua(he, "r1", ma) == {"diem": {"nhom": "C"}, "ghi_chu": "hợp lý", "group_note": "", "hoan_tat": True}   # group_note = lý do chọn H/X, rỗng khi không thuộc trường hợp đó
    gui_bai(he["r1"], bai, [{"item_code": ma, "diem": {"nhom": "X"}, "group_note": "chỉ ghi tên đồ vật", "thoi_gian_cham_giay": 5}])
    doc = he["db"]["ratings"].find_one({"item_code": ma, "rater": "cham1"})
    assert doc["diem"] == {"nhom": "X"} and doc["thoi_gian_cham_giay"] == 12 and doc["thoi_gian_sua_giay"] == 5   # lần đầu giữ nguyên, lần sửa cộng riêng
    assert he["db"]["ratings"].count_documents({"item_code": ma}) == 1 and so_muc_xong(he["r1"]) == 1


def test_cham_game3_ba_tieu_chi_va_ban_nhap(he):
    ma = ma_muc(he, 3)
    r = gui_bai(he["r1"], bai_cua_muc(he, ma), [{"item_code": ma, "diem": {"them_y_moi": 4, "khac_goc": "X"}, "group_note": "lý do thử"}])
    assert r.json()["so_cham"] == 0 and r.json()["trang_thai"] == "dang_do"        # thiếu một tiêu chí: lưu nháp, chưa tính là xong
    assert rating_cua(he, "r1", ma)["hoan_tat"] is False and so_muc_xong(he["r1"]) == 0
    r = gui_bai(he["r1"], bai_cua_muc(he, ma), [{"item_code": ma, "diem": {"them_y_moi": 4, "khac_goc": "X", "kha_thi": 2}, "group_note": "lý do thử"}])
    assert r.json()["so_cham"] == 1 and rating_cua(he, "r1", ma)["hoan_tat"] is True


def test_trang_thai_bai_chua_dang_do_xong_va_bai_tiep_theo(he):
    b1, b2 = theo_bai(he["db"]).values()
    assert ds_bai(he["r1"])["bai"][0]["trang_thai"] == "chua"
    gui_bai(he["r1"], "B-0001", [diem_day_du(b1[0])])
    assert ds_bai(he["r1"])["bai"][0]["trang_thai"] == "dang_do" and ds_bai(he["r1"])["dang_do"] == 1
    r = cham_bai_xong(he, "r1", "B-0001")
    assert r["trang_thai"] == "xong" and r["so_cham"] == 5 and r["tiep_ma"] == "B-0002"             # chấm đủ mọi mục: Xong; bài kế là bài chưa chấm
    d = ds_bai(he["r1"])
    assert (d["xong"], d["dang_do"], d["chua"], d["tiep_ma"]) == (1, 0, 1, "B-0002")
    gui_bai(he["r1"], "B-0002", [diem_day_du(b2[3])])                              # bài 2 chỉ chấm một ô: đang dở
    r = cham_bai_xong(he, "r1", "B-0002")
    assert r["trang_thai"] == "xong" and r["tiep_ma"] is None and ds_bai(he["r1"])["tiep_ma"] is None   # xong hết: không còn bài kế


def test_bai_tiep_theo_bo_qua_bai_da_xong_va_quay_lai_bai_o_truoc(he):
    cham_bai_xong(he, "r1", "B-0002")                                              # chấm bài 2 trước; bài 1 còn chưa chấm
    assert gui_bai(he["r1"], "B-0002", []).json()["tiep_ma"] == "B-0001"           # từ bài cuối, bài chưa xong kế tiếp là bài đầu (vòng lại)
    assert gui_bai(he["r1"], "B-0001", []).json()["tiep_ma"] is None               # bài 2 đã xong; bài 1 là chính nó: không còn bài khác


@pytest.mark.parametrize("game,diem", [(1, {"nhom": "Z"}), (1, {"nhom": 3}), (1, {"them_y_moi": 3}), (3, {"them_y_moi": 6}), (3, {"them_y_moi": 0}),
                                       (3, {"them_y_moi": True}), (3, {"kha_thi": "x"}), (3, {"nhom": "A"}), (3, {"them_y_moi": 2.5})])
def test_diem_khong_hop_le_bi_tu_choi(he, game, diem):
    ma = ma_muc(he, game)
    r = he["r1"].put(f"/api/rate/bai/{bai_cua_muc(he, ma)}", json={"muc": [{"item_code": ma, "diem": diem}]}, headers=GOC)
    assert r.status_code == 422 and he["db"]["ratings"].count_documents({}) == 0


def test_luu_bai_ghi_het_hoac_khong_ghi_gi(he):
    b1 = theo_bai(he["db"])["B-0001"]
    muc = [diem_day_du(b1[0]), {"item_code": b1[1]["item_code"], "diem": {"nhom": "Z"}}]    # mục thứ hai sai
    gui_bai(he["r1"], "B-0001", muc, 422)
    assert he["db"]["ratings"].count_documents({}) == 0                                    # mục đầu cũng không được ghi
    gui_bai(he["r1"], "B-0001", [diem_day_du(b1[0]), diem_day_du(b1[0])], 422)            # trùng mục trong cùng lần lưu
    ngoai = theo_bai(he["db"])["B-0002"][0]
    r = gui_bai(he["r1"], "B-0001", [diem_day_du(ngoai)], 404)                             # mục của bài khác
    assert r.json()["detail"]["code"] == "muc_khong_co" and he["db"]["ratings"].count_documents({}) == 0


def test_khoa_dot_thi_khong_sua_duoc_mo_lai_thi_sua_duoc(he):
    ma = ma_muc(he, 1)
    bai = bai_cua_muc(he, ma)
    gui_bai(he["r1"], bai, [{"item_code": ma, "diem": {"nhom": "A"}}])
    assert he["admin"].post("/api/admin/rating/batches/dot1/lock", json={}, headers=GOC).json() == {"name": "dot1", "locked": True}
    r = gui_bai(he["r1"], bai, [{"item_code": ma, "diem": {"nhom": "B"}}], 423)
    assert r.json()["detail"]["code"] == "dot_da_khoa" and mo_bai(he["r1"], bai).json()["locked"] is True
    assert he["r1"].put(f"/api/rate/items/{ma}/rating", json={"diem": {"nhom": "B"}}, headers=GOC).status_code == 423
    assert he["db"]["ratings"].find_one({"item_code": ma})["diem"] == {"nhom": "A"}
    he["admin"].post("/api/admin/rating/batches/dot1/unlock", json={}, headers=GOC)
    gui_bai(he["r1"], bai, [{"item_code": ma, "diem": {"nhom": "B"}}])
    assert he["db"]["audit_log"].count_documents({"action": {"$in": ["rating_lock", "rating_unlock"]}}) == 2


def test_hai_nguoi_cham_khong_thay_diem_cua_nhau(he):
    ma = ma_muc(he, 1)
    bai = bai_cua_muc(he, ma)
    gui_bai(he["r1"], bai, [{"item_code": ma, "diem": {"nhom": "D"}, "ghi_chu": "bí mật của người 1"}])
    r2 = mo_bai(he["r2"], bai)
    assert rating_cua(he, "r2", ma) is None and "bí mật" not in r2.text and "cham1" not in r2.text
    assert so_muc_xong(he["r2"]) == 0 and ds_bai(he["r2"])["bai"][0]["trang_thai"] == "chua"
    gui_bai(he["r2"], bai, [{"item_code": ma, "diem": {"nhom": "E"}}])
    assert he["db"]["ratings"].find_one({"item_code": ma, "rater": "cham1"})["diem"] == {"nhom": "D"}   # ghi của người 2 không đè người 1


def test_bai_khong_giao_hoac_khong_ton_tai_cung_mot_loi_404(he):
    rut(he["db"], ten_dot="dot_rieng", seed=9, n_nguoi=1)
    he["db"]["rating_batches"].update_one({"name": "dot_rieng"}, {"$set": {"raters": ["cham2"]}})
    rieng = he["db"]["rating_items"].find_one({"rating_batch": "dot_rieng"})
    for ma in (rieng["bai_ma"], "B-9999", "khong-co"):
        r = mo_bai(he["r1"], ma)
        assert r.status_code == 404 and r.json()["detail"]["code"] == "bai_khong_co"
        assert he["r1"].put(f"/api/rate/bai/{ma}", json={"muc": []}, headers=GOC).status_code == 404
    assert he["r1"].put(f"/api/rate/items/{rieng['item_code']}/rating", json={"diem": {"nhom": "A"}}, headers=GOC).status_code == 404
    assert mo_bai(he["r2"], rieng["bai_ma"]).status_code == 200                    # được giao riêng cho người 2
    assert rieng["bai_ma"] not in [b["bai_ma"] for b in ds_bai(he["r1"])["bai"]]


def test_dot_kieu_cu_nguoi_cham_khong_thay(he):
    tao_dot_kieu_cu(he["db"])
    d = ds_bai(he["r1"])
    assert d["tong"] == 2 and {b["dot"] for b in d["bai"]} == {"dot1"}              # không có bài nào của đợt cũ
    assert he["r1"].put("/api/rate/items/G1-9001/rating", json={"diem": {"nhom": "A"}}, headers=GOC).status_code == 404
    assert he["r1"].get("/api/rate/home").json()["tong"] == 2
    dot = {x["name"]: x for x in he["admin"].get("/api/admin/rating/batches").json()["dot"]}
    assert dot["dot_cu"]["kieu_cu"] is True and dot["dot1"]["kieu_cu"] is False and dot["dot1"]["so_bai"] == 2


def test_ghi_phai_co_csrf_va_origin(he):
    ma = ma_muc(he, 1)
    muc = {"muc": [{"item_code": ma, "diem": {"nhom": "A"}}]}
    sach = TestClient(main.app, client=("10.0.0.1", 5), cookies=he["r1"].cookies)
    assert sach.put(f"/api/rate/bai/{bai_cua_muc(he, ma)}", json=muc, headers=GOC).status_code == 403   # thiếu X-CSRF-Token
    assert he["r1"].put(f"/api/rate/bai/{bai_cua_muc(he, ma)}", json=muc).status_code == 403           # thiếu Origin


def test_vuot_gioi_han_tra_429_that(he):
    ma = ma_muc(he, 1)
    codes = [he["r2"].put(f"/api/rate/bai/{bai_cua_muc(he, ma)}", json={"muc": [{"item_code": ma, "diem": {"nhom": "A"}}]}, headers=GOC).status_code
             for _ in range(rate_api.gioi_han_ghi.toi_da + 2)]
    assert codes[0] == 200 and codes[-1] == 429


# ---------- Phân quyền ----------

def test_phan_quyen_theo_vai_tro(he):
    ma = ma_muc(he, 1)
    assert he["viewer"].get("/api/rate/bai").status_code == 403 and he["viewer"].get("/api/rate/bai/B-0001").status_code == 403   # viewer không vào /api/rate
    assert he["viewer"].put("/api/rate/bai/B-0001", json={"muc": []}, headers=GOC).status_code == 403
    assert he["admin"].get("/api/rate/bai").json()["tong"] == 0                     # admin xem thử: không được giao bài nào
    assert he["admin"].get("/api/rate/bai/B-0001").status_code == 404
    assert he["admin"].put("/api/rate/bai/B-0001", json={"muc": []}, headers=GOC).status_code == 403   # admin không chấm hộ
    assert he["admin"].put(f"/api/rate/items/{ma}/rating", json={"diem": {"nhom": "A"}}, headers=GOC).status_code == 403
    chung = ["/api/admin/rating/batches", "/api/admin/rating/batches/dot1/progress", "/api/admin/rating/batches/dot1/answers",
             "/api/admin/rating/batches/dot1/agreement", "/api/admin/rating/batches/dot1/export/ratings.csv", "/api/admin/rating/batches/dot1/export/key.csv"]
    for u in chung:
        assert he["r1"].get(u).status_code == 403                                  # người chấm không vào trang quản trị
    assert he["r1"].post("/api/admin/rating/sample", json={"data_label": "thu", "rating_batch": "x", "n_nguoi": 1, "seed": 1}, headers=GOC).status_code == 403
    assert he["viewer"].get("/api/admin/rating/batches").status_code == 200
    assert he["viewer"].get("/api/admin/rating/batches/dot1/progress").status_code == 200
    for u in chung[-2:]:
        assert he["viewer"].get(u).status_code == 403                              # viewer không xuất CSV
    assert he["viewer"].post("/api/admin/rating/batches/dot1/lock", json={}, headers=GOC).status_code == 403
    assert he["viewer"].post("/api/admin/rating/sample", json={"data_label": "thu", "rating_batch": "x", "n_nguoi": 1, "seed": 1}, headers=GOC).status_code == 403
    assert TestClient(main.app).get("/api/rate/bai").status_code == 401 and TestClient(main.app).get("/api/admin/rating/batches").status_code == 401


def test_admin_rut_mau_qua_web_co_dry_run_va_audit(he):
    body = {"data_label": "thu", "rating_batch": "dot2", "n_nguoi": 3, "toi_da_y1": 2, "seed": 5, "dry_run": True}
    r = he["admin"].post("/api/admin/rating/sample", json=body, headers=GOC).json()
    assert r["dry_run"] and (r["so_nguoi"], r["tong_y1"], r["tong_bai2"], r["tong"]) == (3, 6, 6, 12) and he["db"]["rating_items"].count_documents({"rating_batch": "dot2"}) == 0
    he["admin"].post("/api/admin/rating/sample", json={**body, "dry_run": False}, headers=GOC)
    assert he["db"]["rating_items"].count_documents({"rating_batch": "dot2"}) == 12
    nhat_ky = he["db"]["audit_log"].find_one({"action": "rating_sample", "doc_id": "dot2"})
    assert nhat_ky["detail"]["seed"] == 5 and "noi_dung" not in json.dumps(nhat_ky["detail"], default=str)   # không ghi nội dung nhạy cảm
    xau = he["admin"].post("/api/admin/rating/sample", json={**body, "data_label": "xx"}, headers=GOC)
    assert xau.status_code == 422 and xau.json()["detail"]["code"] == "nhan_khong_hop_le"
    assert he["admin"].post("/api/admin/rating/sample", json={**body, "toi_da_y1": None, "n_nguoi": 0}, headers=GOC).status_code == 422


# ---------- Tiến độ, xem câu trả lời, độ đồng thuận ----------

def cham_het(he, nguoi, nhom="A", diem3=None, giay=10):
    for bai, ds in theo_bai(he["db"]).items():
        muc = [{"item_code": m["item_code"], "diem": {"nhom": nhom} if m["game"] == 1 else (diem3 or DIEM3), "thoi_gian_cham_giay": giay,
                "group_note": "lý do thử"} for m in ds]   # server chỉ giữ lý do khi có H/X
        gui_bai(he[nguoi], bai, muc)


def test_tien_do_va_uoc_tinh_thoi_gian(he):
    for m in muc_cua(he["db"])[:4]:
        he["r1"].put(f"/api/rate/items/{m['item_code']}/rating", json={"diem": {"nhom": "A"} if m["game"] == 1 else {"them_y_moi": 1, "khac_goc": 1, "kha_thi": 1}, "thoi_gian_cham_giay": 20}, headers=GOC)
    d = he["viewer"].get("/api/admin/rating/batches/dot1/progress").json()
    a, b = d["nguoi_cham"]
    assert (a["rater"], a["da_cham"], a["tong"], a["tb_giay"], a["con_lai_giay"]) == ("cham1", 4, 10, 20, 120)
    assert (b["da_cham"], b["tb_giay"], b["con_lai_giay"]) == (0, None, None)
    assert (a["bai_xong"], a["tong_bai"]) == (0, 2)                              # mới 4/5 mục của bài đầu: chưa tính bài nào là xong
    he["r1"].put(f"/api/rate/items/{muc_cua(he['db'])[4]['item_code']}/rating", json={"diem": {"them_y_moi": 1, "khac_goc": 1, "kha_thi": 1}}, headers=GOC)
    assert he["viewer"].get("/api/admin/rating/batches/dot1/progress").json()["nguoi_cham"][0]["bai_xong"] == 1


def test_xem_cau_tra_loi_canh_diem_hai_nguoi_viewer_khong_thay_participant(he):
    ma = ma_muc(he, 1)
    he["r1"].put(f"/api/rate/items/{ma}/rating", json={"diem": {"nhom": "A"}}, headers=GOC)
    he["r2"].put(f"/api/rate/items/{ma}/rating", json={"diem": {"nhom": "B"}}, headers=GOC)
    v = he["viewer"].get("/api/admin/rating/batches/dot1/answers?game=1").json()
    m = next(x for x in v["muc"] if x["item_code"] == ma)
    assert m["diem"]["cham1"]["diem"] == {"nhom": "A"} and m["diem"]["cham2"]["diem"] == {"nhom": "B"} and "participant_id" not in m
    a = he["admin"].get("/api/admin/rating/batches/dot1/answers?game=1").json()
    assert "participant_id" in next(x for x in a["muc"] if x["item_code"] == ma) and v["tong"] == 6
    assert m["bai_ma"] == bai_cua_muc(he, ma) and {x["bai_ma"] for x in v["muc"]} == {"B-0001", "B-0002"}      # có cột bài
    loc = he["viewer"].get("/api/admin/rating/batches/dot1/answers?bai=B-0002").json()
    assert loc["tong"] == 5 and {x["bai_ma"] for x in loc["muc"]} == {"B-0002"} and [x["game"] for x in loc["muc"]] == [1, 1, 1, 3, 3]
    assert he["viewer"].get("/api/admin/rating/batches/dot1/answers?bai=B-0009").json()["tong"] == 0


def test_dong_thuan_qua_api_chua_du_va_du_du_lieu(he):
    cham_het(he, "r1")
    cham_het(he, "r2", nhom="B")
    d = he["viewer"].get("/api/admin/rating/batches/dot1/agreement").json()
    assert d["so_muc_ca_hai_cham"] == 10 and d["game1"] == {"du_du_lieu": False, "so_muc": 6}   # 6 < 20: chưa đủ
    d = he["viewer"].get("/api/admin/rating/batches/dot1/agreement?toi_thieu=4").json()
    assert d["game1"]["du_du_lieu"] and d["game1"]["dong_y_tho"] == 0 and len(d["muc_lech"]) == 6
    assert d["muc_lech"][0]["noi_dung"] and d["muc_lech"][0]["diem_a"] == {"nhom": "A"} and d["muc_lech"][0]["diem_b"] == {"nhom": "B"}
    assert he["viewer"].get("/api/admin/rating/batches/dot1/agreement?rater_a=cham1&rater_b=cham1").status_code == 422


# ---------- Xuất CSV ----------

def test_xuat_csv_diem_va_khoa_khong_co_email(he):
    cham_het(he, "r1")
    cham_het(he, "r2", nhom="C", diem3={"them_y_moi": 5, "khac_goc": "X", "kha_thi": 1})
    he["r1"].put(f"/api/rate/items/{ma_muc(he, 1)}/rating", json={"diem": {"nhom": "A"}, "ghi_chu": "=HYPERLINK(\"x\")"}, headers=GOC)
    r = he["admin"].get("/api/admin/rating/batches/dot1/export/ratings.csv")
    assert r.status_code == 200 and "text/csv" in r.headers["content-type"] and "attachment" in r.headers["content-disposition"]
    dong = list(csv.DictReader(io.StringIO(r.text.lstrip("﻿"))))
    assert len(dong) == 20 and {d["rater"] for d in dong} == {"cham1", "cham2"} and {d["bai_ma"] for d in dong} == {"B-0001", "B-0002"}
    g3 = next(d for d in dong if d["rater"] == "cham2" and d["game"] == "3")
    assert (g3["them_y_moi"], g3["khac_goc"], g3["kha_thi"], g3["nhom"]) == ("5", "X", "1", "")
    assert "'=HYPERLINK" in r.text and "participant" not in r.text and EMAIL not in r.text   # chống công thức Excel; không có người chơi
    k = he["admin"].get("/api/admin/rating/batches/dot1/export/key.csv")
    khoa = list(csv.DictReader(io.StringIO(k.text.lstrip("﻿"))))
    ids = {str(m["participant_id"]) for m in muc_cua(he["db"])}
    assert len(khoa) == 10 and {d["participant_id"] for d in khoa} == ids and {d["bai_ma"] for d in khoa} == {"B-0001", "B-0002"} and EMAIL not in k.text and "email" not in k.text.lower()
    assert he["db"]["audit_log"].count_documents({"action": {"$in": ["rating_export", "rating_key_export"]}}) == 2
    assert he["admin"].get("/api/admin/rating/batches/khong_co/export/key.csv").status_code == 404


# ---------- Dọn dữ liệu thử ----------

def test_don_du_lieu_thu_xoa_ca_muc_diem_va_dot_nhung_giu_nhan_that(he):
    db = he["db"]
    nguoi_choi(db, "that")                                                        # thêm một người để còn dự bị
    rut(db, nhan="that", ten_dot="dot_that", n_nguoi=1, toi_da_y1=2)
    cham_het(he, "r1")
    db["ratings"].insert_one({"item_code": muc_cua(db, "dot_that")[0]["item_code"], "rater": "cham1", "diem": {"nhom": "A"}, "hoan_tat": True, "rating_batch": "dot_that"})
    kq = du_lieu_thu.xem_truoc(db)
    assert kq["rating_items"] == 10 and kq["ratings"] == 10 and kq["rating_batches"] == 1   # dry-run: số riêng, không xóa gì
    assert db["rating_items"].count_documents({}) == 14
    du_lieu_thu.xoa(db, {"username": "a", "role": "admin"}, "XOA")
    assert db["rating_items"].count_documents({"data_label": "thu"}) == 0 and db["rating_batches"].count_documents({"name": "dot1"}) == 0
    assert db["ratings"].count_documents({"rating_batch": "dot1"}) == 0
    assert db["rating_items"].count_documents({"data_label": "that"}) == 4 and db["rating_batches"].count_documents({"name": "dot_that"}) == 1
    assert db["ratings"].count_documents({"rating_batch": "dot_that"}) == 1                # điểm của dữ liệu thật còn nguyên
    assert db["audit_log"].count_documents({"action": "test_data_delete", "collection": "ratings"}) == 1


def test_trang_xoa_nhac_xuat_csv_va_api_tra_so_rieng(he):
    ui = he["admin"].get("/api/auth/ui").json()
    assert "Xuất CSV điểm chấm trước khi xóa nếu cần giữ" in ui["don_dep"]["nhac_xuat"]
    d = he["admin"].get("/api/admin/test-data").json()
    assert {"rating_items", "ratings", "rating_batches"} <= set(d["bang"]) and d["bang"]["rating_items"] == 10


def test_moi_route_cham_deu_co_kiem_quyen_va_khong_doc_duoc_rating_nguoi_khac():
    from test_admin_auth import duyet_route, route_thieu_kiem_quyen
    assert route_thieu_kiem_quyen(main.app) == []
    cac = {d for d, r, _ in duyet_route(main.app.routes) if d.startswith(("/api/rate", "/api/admin/rating"))}
    assert {"/api/rate/items/{item_code}/rating", "/api/rate/bai", "/api/rate/bai/{bai_ma}", "/api/admin/rating/sample"} <= cac
    assert not any("ratings" in d and d.startswith("/api/rate") and "{item_code}" not in d for d in cac)   # không có route đọc điểm theo rater/người khác
    assert not any("participant" in d for d in cac if d.startswith("/api/rate"))
    assert admin_rating_api.router.prefix == "/api/admin/rating"


# ---------- Chỉnh sau phiên 3 ----------

def test_xoa_participant_keo_theo_muc_cham_va_diem_cua_nguoi_do(he):
    db = he["db"]
    cham_het(he, "r1")
    pid = muc_cua(db)[0]["participant_id"]
    cua_pid = [m["item_code"] for m in muc_cua(db) if m["participant_id"] == pid]
    khac = db["rating_items"].count_documents({}) - len(cua_pid)
    lq = he["admin"].get(f"/api/admin/data/participants/{pid}/lien-quan").json()["bang_con"]
    assert lq["rating_items"] == len(cua_pid) and lq["ratings"] == len(cua_pid)       # màn xác nhận hiện số từng loại
    r = he["admin"].delete(f"/api/admin/data/participants/{pid}?confirm={pid}", headers=GOC)
    assert r.status_code == 200 and r.json()["da_xoa_bang_con"]["ratings"] == len(cua_pid)
    assert db["rating_items"].count_documents({"participant_id": pid}) == 0 and db["ratings"].count_documents({"item_code": {"$in": cua_pid}}) == 0
    assert db["rating_items"].count_documents({}) == khac and db["ratings"].count_documents({}) == khac   # người khác còn nguyên
    log = db["audit_log"].find_one({"action": "data_delete", "collection": "participants"})
    assert log["detail"]["da_xoa_bang_con"]["rating_items"] == len(cua_pid)


def test_bang_moc_game3_va_nguong_do_dong_thuan(he):
    g3 = he["r1"].get("/api/rate/guide").json()["game3"]
    assert g3["tieu_chi"][0]["moc"]["3"] == "Có bổ sung một ý mới rõ ràng nhưng nội dung còn đơn giản, chưa có nhiều chi tiết" and g3["tieu_chi"][2]["moc"]["5"] == "Có thể thực hiện ngay, cách làm rõ ràng và không cần chuẩn bị nhiều"
    d = he["viewer"].get("/api/admin/rating/batches/dot1/agreement?toi_thieu=10").json()
    assert d["toi_thieu"] == 10 and d["toi_thieu_mac_dinh"] == 20
