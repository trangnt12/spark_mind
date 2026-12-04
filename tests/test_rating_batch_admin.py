"""Kiểm tra hai chức năng quản trị đợt chấm: sửa danh sách người chấm và xóa đợt. Dùng DB giả (mongomock), không chạm MongoDB thật."""
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from server import main  # noqa: E402
from sparkmind import rating_batch_admin  # noqa: E402
from sparkmind.research_store import LoiNghiepVu  # noqa: E402
from test_rating import GOC, cham_het, db, du_lieu, he, muc_cua, nguoi_choi, rut, vao  # noqa: E402,F401  (fixture dùng chung)

SUA = "/api/admin/rating/batches/{}/raters"
XOA = "/api/admin/rating/delete-batch"


def sua(c, dot, raters, chac=False):
    return c.put(SUA.format(dot), json={"raters": raters, "xac_nhan_bo": chac}, headers=GOC)


def xoa(c, dot, confirm=None):
    return c.post(XOA, json={"name": dot, "confirm": dot if confirm is None else confirm}, headers=GOC)


def dem(db):
    """Số bản ghi các bảng KHÔNG ĐƯỢC đụng khi xóa đợt."""
    return {b: db[b].count_documents({}) for b in ("game_responses", "participants", "survey_form1")}


def tao_dot(db, ten, nhan, **them):
    db["rating_batches"].insert_one({"name": ten, "data_label": nhan, "raters": [], "locked": False, "locked_at": None,
                                     "created_at": datetime.datetime(2026, 11, 28), **them})


def dot_co_diem(he, ten, nhan, nguoi="r1"):
    """Rút một đợt nhãn nhan (cần người chơi cùng nhãn) rồi cho một người chấm hết."""
    nguoi_choi(he["db"], nhan)
    rut(he["db"], nhan=nhan, ten_dot=ten, n_nguoi=1, toi_da_y1=2)
    for m in muc_cua(he["db"], ten):
        diem = {"nhom": "A"} if m["game"] == 1 else {"them_y_moi": 3, "khac_goc": 3, "kha_thi": 3}
        assert he[nguoi].put(f"/api/rate/items/{m['item_code']}/rating", json={"diem": diem}, headers=GOC).status_code == 200


# ---------- Sửa danh sách người chấm ----------

def test_sua_danh_sach_hop_le_chuan_hoa_va_ghi_audit(he):
    r = sua(he["admin"], "dot1", [" Cham1 ", "cham2", "cham1"])
    assert r.status_code == 200 and r.json()["raters"] == ["cham1", "cham2"]
    assert he["db"]["rating_batches"].find_one({"name": "dot1"})["raters"] == ["cham1", "cham2"]
    a = he["db"]["audit_log"].find_one({"action": "rating_raters_edit"})
    assert a["username"] == "admin1" and a["doc_id"] == "dot1" and a["detail"]["moi"] == ["cham1", "cham2"]
    assert sua(he["admin"], "dot1", []).status_code == 200                       # để trống = mọi người chấm
    assert he["db"]["rating_batches"].find_one({"name": "dot1"})["raters"] == []


def test_sua_danh_sach_ten_khong_phai_rater_bi_tu_choi(he):
    vao(he["db"], "cham3", "rater", "10.0.0.9")
    he["db"]["users"].update_one({"username": "cham3"}, {"$set": {"is_active": False}})
    for xau in ("admin1", "viewer1", "khong_co_that", "cham3"):                   # admin, viewer, không tồn tại, rater đã khóa
        r = sua(he["admin"], "dot1", ["cham1", xau])
        assert r.status_code == 422 and r.json()["detail"] == {"code": "nguoi_cham_khong_hop_le", "ten": [xau]}
    assert he["db"]["rating_batches"].find_one({"name": "dot1"})["raters"] == []   # không lưu gì
    assert sua(he["admin"], "dot_khong_co", []).status_code == 404


def test_khong_sua_duoc_dot_khoa(he):
    he["admin"].post("/api/admin/rating/batches/dot1/lock", json={}, headers=GOC)
    r = sua(he["admin"], "dot1", ["cham1"])
    assert r.status_code == 423 and r.json()["detail"]["code"] == "dot_da_khoa"


def test_bo_nguoi_da_cham_phai_xac_nhan_va_diem_van_con(he):
    db = he["db"]
    assert sua(he["admin"], "dot1", ["cham1", "cham2"]).status_code == 200
    cham_het(he, "r2")
    so_diem = db["ratings"].count_documents({"rater": "cham2"})
    assert so_diem == 10
    r = sua(he["admin"], "dot1", ["cham1"])
    assert r.status_code == 409 and r.json()["detail"] == {"code": "bo_nguoi_da_cham", "ten": {"cham2": 10}}   # cảnh báo rõ, chưa lưu
    assert db["rating_batches"].find_one({"name": "dot1"})["raters"] == ["cham1", "cham2"]
    assert sua(he["admin"], "dot1", ["cham1"], chac=True).status_code == 200
    assert db["ratings"].count_documents({"rater": "cham2"}) == so_diem          # điểm KHÔNG bị xóa
    assert he["r2"].get("/api/rate/bai").json()["tong"] == 0                   # nhưng người đó không còn thấy đợt
    assert he["r1"].get("/api/rate/bai").json()["tong"] == 2
    assert list(db["audit_log"].find({"action": "rating_raters_edit"}))[-1]["detail"]["bo_da_cham"] == {"cham2": 10}   # dòng nhật ký mới nhất


def test_bo_nguoi_chua_cham_khong_can_xac_nhan(he):
    sua(he["admin"], "dot1", ["cham1", "cham2"])
    assert sua(he["admin"], "dot1", ["cham1"]).status_code == 200


# ---------- Xóa đợt ----------

def test_xoa_dot_rong(he):
    tao_dot(he["db"], "dot_rong", "thu")
    r = xoa(he["admin"], "dot_rong")
    assert r.status_code == 200 and (r.json()["so_muc"], r.json()["so_diem"]) == (0, 0)
    assert he["db"]["rating_batches"].count_documents({"name": "dot_rong"}) == 0
    assert he["db"]["rating_batches"].count_documents({"name": "dot1"}) == 1


def test_xoa_dot_chua_co_diem_xoa_ca_muc_nhung_khong_dung_bai_lam(he):
    db = he["db"]
    truoc = dem(db)
    r = xoa(he["admin"], "dot1")
    assert r.status_code == 200 and (r.json()["so_muc"], r.json()["so_diem"]) == (10, 0)
    assert db["rating_items"].count_documents({"rating_batch": "dot1"}) == 0 and db["rating_batches"].count_documents({"name": "dot1"}) == 0
    assert dem(db) == truoc and truoc["game_responses"] > 0
    a = db["audit_log"].find_one({"action": "rating_batch_delete"})
    assert a["username"] == "admin1" and a["detail"] == {"dot": "dot1", "nhan": "thu", "so_muc": 10, "so_diem": 0}


def test_xoa_dot_pilot_co_diem_xoa_ca_muc_va_diem_chi_cua_dot_do(he):
    db = he["db"]
    cham_het(he, "r1")                                                          # điểm của dot1 (thu) phải còn nguyên
    dot_co_diem(he, "dot_p", "pilot")
    truoc = dem(db)
    r = xoa(he["admin"], "dot_p")
    assert r.status_code == 200 and r.json()["so_muc"] == 4 and r.json()["so_diem"] == 4
    assert db["rating_items"].count_documents({"rating_batch": "dot_p"}) == 0 and db["ratings"].count_documents({"rating_batch": "dot_p"}) == 0
    assert db["ratings"].count_documents({"rating_batch": "dot1"}) == 10 and db["rating_items"].count_documents({"rating_batch": "dot1"}) == 10
    assert dem(db) == truoc
    assert db["audit_log"].find_one({"action": "rating_batch_delete"})["detail"]["so_diem"] == 4


def test_khong_bao_gio_xoa_dot_that_co_diem(he):
    db = he["db"]
    dot_co_diem(he, "dot_that", "that")
    bang = ("rating_batches", "rating_items", "ratings", "game_responses")
    truoc = {b: db[b].count_documents({}) for b in bang}
    r = xoa(he["admin"], "dot_that")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "dot_that_co_diem"
    assert {b: db[b].count_documents({}) for b in bang} == truoc
    db["rating_batches"].update_one({"name": "dot_that"}, {"$unset": {"data_label": ""}})   # thiếu nhãn coi như that
    assert xoa(he["admin"], "dot_that").status_code == 409
    db["rating_batches"].update_one({"name": "dot_that"}, {"$set": {"data_label": "that"}})
    db["ratings"].delete_many({"rating_batch": "dot_that"})                      # chỉ khi chưa có điểm mới xóa được
    assert xoa(he["admin"], "dot_that").status_code == 200


def test_that_diem_lot_vao_luc_xoa_thi_dung_lai_dot(he, monkeypatch):
    """Điểm lọt vào giữa lúc kiểm tra và lúc xóa: đợt that được dựng lại, không mất điểm nào."""
    db = he["db"]
    nguoi_choi(db, "that")
    nguoi_choi(db, "that")                                                        # dự bị
    rut(db, nhan="that", ten_dot="dot_that", n_nguoi=1, toi_da_y1=2)
    ma = muc_cua(db, "dot_that")[0]["item_code"]
    goc, lan = rating_batch_admin.dem_noi_dung_dot, []

    def gia(d, ten):
        lan.append(1)
        if len(lan) == 2:   # sau lúc đã xóa đợt, một điểm xuất hiện
            d["ratings"].insert_one({"item_code": ma, "rater": "cham1", "rating_batch": ten, "diem": {"nhom": "A"}, "hoan_tat": True})
        return goc(d, ten)
    monkeypatch.setattr(rating_batch_admin, "dem_noi_dung_dot", gia)
    with pytest.raises(LoiNghiepVu) as e:
        rating_batch_admin.xoa_dot(db, "dot_that", "dot_that")
    assert e.value.noi_dung == "dot_that_co_diem"
    assert db["rating_batches"].count_documents({"name": "dot_that"}) == 1 and db["ratings"].count_documents({"rating_batch": "dot_that"}) == 1
    assert db["rating_items"].count_documents({"rating_batch": "dot_that"}) == 4


def test_khong_xoa_duoc_dot_khoa(he):
    tao_dot(he["db"], "dot_rong_khoa", "thu", locked=True)
    he["admin"].post("/api/admin/rating/batches/dot1/lock", json={}, headers=GOC)
    for ten in ("dot_rong_khoa", "dot1"):
        r = xoa(he["admin"], ten)
        assert r.status_code == 423 and r.json()["detail"]["code"] == "dot_da_khoa"
    assert he["db"]["rating_batches"].count_documents({}) == 2 and he["db"]["rating_items"].count_documents({"rating_batch": "dot1"}) == 10


def test_xoa_phai_go_lai_dung_ten_dot(he):
    for sai in ("", "DOT1", "dot", "dot1 "):
        r = xoa(he["admin"], "dot1", confirm=sai)
        assert r.status_code == 422 and r.json()["detail"]["code"] == "xac_nhan_ten_dot_sai"
    assert he["db"]["rating_items"].count_documents({"rating_batch": "dot1"}) == 10
    assert xoa(he["admin"], "khong_co").status_code == 404


# ---------- Quyền, CSRF, quét route ----------

def test_chi_admin_duoc_sua_va_xoa(he):
    for nguoi in ("viewer", "r1"):
        assert sua(he[nguoi], "dot1", ["cham1"]).status_code == 403
        assert xoa(he[nguoi], "dot1").status_code == 403
    assert TestClient(main.app).put(SUA.format("dot1"), json={"raters": []}, headers=GOC).status_code == 401
    assert TestClient(main.app).post(XOA, json={"name": "dot1", "confirm": "dot1"}, headers=GOC).status_code == 401
    assert he["db"]["rating_items"].count_documents({"rating_batch": "dot1"}) == 10
    assert he["db"]["audit_log"].count_documents({"action": {"$in": ["rating_raters_edit", "rating_batch_delete"]}}) == 0


def test_sua_va_xoa_phai_co_csrf_va_origin(he):
    sach = TestClient(main.app, client=("10.0.1.1", 5), cookies=he["admin"].cookies)   # có phiên nhưng thiếu X-CSRF-Token
    assert sach.put(SUA.format("dot1"), json={"raters": []}, headers=GOC).status_code == 403
    assert sach.post(XOA, json={"name": "dot1", "confirm": "dot1"}, headers=GOC).status_code == 403
    assert he["admin"].put(SUA.format("dot1"), json={"raters": []}).status_code == 403                  # thiếu Origin
    assert he["admin"].post(XOA, json={"name": "dot1", "confirm": "dot1"}).status_code == 403
    assert he["db"]["rating_batches"].count_documents({"name": "dot1"}) == 1


def test_quet_route_quyen_van_dat_va_co_route_moi():
    from test_admin_auth import duyet_route, route_thieu_kiem_quyen
    assert route_thieu_kiem_quyen(main.app) == []
    cac = {d for d, r, _ in duyet_route(main.app.routes)}
    assert {"/api/admin/rating/batches/{ten}/raters", "/api/admin/rating/delete-batch"} <= cac


def test_trang_quan_tri_co_chu_va_nut_moi(he):
    ui = he["admin"].get("/api/auth/ui").json()["mau_cham"]
    assert ui["sua_nguoi"] == "Sửa người chấm" and ui["xoa_dot"] == "Xóa đợt" and "{muc}" in ui["xoa_mo_ta"] and "{diem}" in ui["xoa_mo_ta"]
    assert "page-rating-batch-admin.js" in he["admin"].get("/admin/").text
    d = he["admin"].get("/api/admin/rating/batches").json()["dot"][0]
    assert d["raters_goc"] == [] and d["tong"] == 10


# ---------- Ô chọn người chấm và rút mẫu ----------

MAU = "/api/admin/rating/sample"


def rut_web(c, dot, raters, thu=False, nhan="thu"):
    return c.post(MAU, json={"data_label": nhan, "rating_batch": dot, "n_nguoi": 2, "toi_da_y1": 1, "seed": 3, "dry_run": thu, "raters": raters}, headers=GOC)


def test_danh_sach_rater_chi_co_rater_dang_hoat_dong_va_chi_username(he):
    vao(he["db"], "cham_khoa", "rater", "10.0.0.8")
    he["db"]["users"].update_one({"username": "cham_khoa"}, {"$set": {"is_active": False}})
    r = he["admin"].get("/api/admin/rating/raters")
    assert r.status_code == 200 and r.json() == {"raters": ["cham1", "cham2"]}      # không admin, viewer, rater đã khóa; chỉ có username
    assert "password" not in r.text and "email" not in r.text
    for nguoi in ("viewer", "r1"):
        assert he[nguoi].get("/api/admin/rating/raters").status_code == 403
    assert TestClient(main.app).get("/api/admin/rating/raters").status_code == 401


def test_rut_mau_ten_khong_hop_le_bi_tu_choi_va_khong_luu_gi(he):
    db = he["db"]
    truoc = (db["rating_batches"].count_documents({}), db["rating_items"].count_documents({}), db["audit_log"].count_documents({"action": "rating_sample"}))
    for thu in (True, False):                                                       # kể cả xem trước cũng kiểm tra tên
        r = rut_web(he["admin"], "dot_moi", ["cham1", "test_rateý là c"], thu)
        assert r.status_code == 422 and r.json()["detail"] == {"code": "nguoi_cham_khong_hop_le", "ten": ["test_rateý là c"]}
        assert rut_web(he["admin"], "dot_moi", ["admin1"], thu).status_code == 422   # tài khoản có thật nhưng không phải rater
    assert (db["rating_batches"].count_documents({}), db["rating_items"].count_documents({}), db["audit_log"].count_documents({"action": "rating_sample"})) == truoc


def test_rut_mau_chon_nhieu_ten_va_de_trong_la_moi_nguoi(he):
    db = he["db"]
    assert rut_web(he["admin"], "dot_hai", ["cham2", "cham1"]).status_code == 200
    assert db["rating_batches"].find_one({"name": "dot_hai"})["raters"] == ["cham1", "cham2"]
    assert rut_web(he["admin"], "dot_moi_nguoi", []).status_code == 200
    assert db["rating_batches"].find_one({"name": "dot_moi_nguoi"})["raters"] == []
    assert he["r1"].get("/api/rate/bai").json()["tong"] == 2 + 2 + 2                # dot1 (mọi người) + hai đợt mới, mỗi đợt 2 bài
    assert db["audit_log"].find_one({"action": "rating_sample", "doc_id": "dot_hai"})["detail"]["raters"] == ["cham1", "cham2"]


def test_xem_truoc_khong_ghi_gi_va_co_so_lieu_theo_nguoi(he):
    db = he["db"]
    truoc = {b: db[b].count_documents({}) for b in ("rating_batches", "rating_items", "ratings", "audit_log")}
    r = rut_web(he["admin"], "dot_xem", ["cham1"], thu=True)
    d = r.json()
    assert r.status_code == 200 and d["dry_run"] is True and (d["so_nguoi"], d["thieu"], d["tong_y1"], d["tong_bai2"], d["tb_y1"]) == (2, 0, 2, 4, 1)
    assert {b: db[b].count_documents({}) for b in truoc} == truoc


def test_giao_dien_co_o_chon_nguoi_cham_va_chu_moi(he):
    ui = he["admin"].get("/api/auth/ui").json()["mau_cham"]
    for khoa in ("chon_tat_ca", "bo_chon", "chon_de_trong", "canh_bao_de_trong_that", "xac_nhan_rut", "chon_khong_ton_tai", "ket_qua_xem_truoc", "ket_qua_that", "canh_bao_thieu"):
        assert ui[khoa]
    ui_chung = he["admin"].get("/api/auth/ui").json()
    for khoa in ("mau_cham", "xem_tra_loi", "tien_do_cham"):
        assert ui_chung[khoa]["kieu_cu"] == "Đợt này rút theo kiểu cũ, hãy xóa và rút lại."          # cảnh báo đợt rút theo mục
    assert ui["n_nguoi"] == "Số người (bài)" and ui["toi_da_y1"] == "Tối đa số ý game 1 mỗi người (để trống = lấy hết)"
    assert ui_chung["xem_tra_loi"]["cot_bai"] == "Bài" and ui_chung["xem_tra_loi"]["loc_bai"]
    assert ui["chon_tat_ca"] == "Chọn tất cả" and ui["bo_chon"] == "Bỏ chọn tất cả" and "mọi người chấm" in ui["chon_de_trong"]
    assert "rating-nguoi-cham.js" in he["admin"].get("/admin/").text
    mau = (Path(__file__).resolve().parents[1] / "web/admin/js/page-rating-samples.js").read_text(encoding="utf-8")
    assert 'id: "raters"' not in mau and 'o(t.raters' not in mau                       # không còn ô gõ tên tự do


@pytest.mark.skipif(shutil.which("node") is None, reason="không có node")
def test_o_chon_nguoi_cham_chay_tren_dom_gia():
    """Ô chọn nhiều người chấm: lọc, chọn/bỏ, chip, chọn tất cả, bàn phím, giá trị gửi lên, không bao giờ hiện chuỗi [object."""
    goc = Path(__file__).resolve().parents[1]
    ui = json.loads((goc / "content/admin_ui.json").read_text(encoding="utf-8"))["mau_cham"]
    r = subprocess.run([shutil.which("node"), str(Path(__file__).with_name("nguoi_cham_dom_test.js")), str(goc / "web/admin"), json.dumps(ui)],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
