"""Kiểm tra phiếu SUS: cách tính điểm, công tắc đóng/mở, kiểm tra bài gửi, lưu trữ (không dữ liệu nhận dạng),
trang quản trị chỉ đọc. Dùng DB giả (mongomock): KHÔNG ghi gì lên MongoDB thật."""
import csv
import io
import sys
from datetime import datetime
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
sys.path.insert(0, str(GOC / "src"))
from server import main, sus_api  # noqa: E402
from sparkmind import settings_store, sus_store  # noqa: E402
from tests.test_admin_auth import GOC as ORIGIN, dang_nhap_ok, db, duyet_route  # noqa: E402,F401
from tests.test_game2 import client  # noqa: E402,F401
from tests.test_settings import CAI_DAT, body as body_cai_dat, dat_cai_dat  # noqa: E402

SUBMIT, NOI_DUNG, STATUS, QT = "/api/sus/submit", "/api/sus/noi-dung", "/api/sus/status", "/api/admin/sus"


def bai(le=4, chan=2, **sua):
    """Bài gửi hợp lệ: câu lẻ chọn `le`, câu chẵn chọn `chan`."""
    diem = {f"c2_{i}": le if i % 2 else chan for i in range(1, 11)}
    return {"nhom_doi_tuong": "sinh_vien", **diem, **sua}


@pytest.fixture
def mo(client):
    """Phiếu SUS đã mở, bộ đếm tốc độ sạch."""
    c, d = client
    dat_cai_dat(d, sus_mo=True)
    sus_api.gioi_han_gui.xoa()
    yield c, d
    sus_api.gioi_han_gui.xoa()


# ---------- Cách tính điểm ----------

@pytest.mark.parametrize("le,chan,diem", [(5, 5, 50.0), (5, 1, 100.0), (1, 5, 0.0), (3, 3, 50.0), (4, 2, 75.0)])
def test_tinh_diem(le, chan, diem):
    assert sus_store.tinh_diem(bai(le, chan)) == diem


def test_diem_tung_cau_dung_chieu():
    nen = bai(1, 5)                                              # 0 điểm
    assert sus_store.tinh_diem({**nen, "c2_1": 2}) == 2.5        # câu lẻ tăng 1 thì điểm tăng
    assert sus_store.tinh_diem({**nen, "c2_10": 4}) == 2.5       # câu chẵn giảm 1 thì điểm tăng


# ---------- Nội dung phiếu ----------

def test_noi_dung_dung_thu_tu_va_nguyen_van(mo):
    d = mo[0].get(NOI_DUNG).json()
    assert [c["id"] for c in d["phan_2"]["nhan_dinh"]] == list(sus_store.CAU)
    assert all(c["chu"].startswith(f"Câu 2.{i}. ") for i, c in enumerate(d["phan_2"]["nhan_dinh"], 1))
    assert [o["chu"] for o in d["phan_1"]["lua_chon"]] == ["Học sinh THCS", "Học sinh THPT", "Sinh viên", "Khác"]
    assert len(d["mo_ta"]) == 4 == len(d["bieu_tuong_mo_ta"]) and d["gop_y_toi_da"] == 500 and "_ghi_chu" not in d
    assert len(d["giao_dien"]["cam_on"]["doan"]) == 3 and d["giao_dien"]["cam_on"]["ket"] == "Trân trọng cảm ơn!"
    assert mo[0].get(STATUS).json()["lien_ket"] == "Góp ý trải nghiệm"


# ---------- Công tắc đóng/mở ----------

def test_mac_dinh_dong_api_tu_choi_va_khong_ghi_gi(client):
    c, d = client
    assert settings_store.MAC_DINH["sus_mo"] is False
    assert c.get(STATUS).json()["mo"] is False
    assert c.get(NOI_DUNG).status_code == 423
    r = c.post(SUBMIT, json=bai())
    assert r.status_code == 423 and r.json()["detail"] == "Phiếu đánh giá hiện chưa mở."
    assert d[sus_store.COL_SUS].count_documents({}) == 0


def test_trang_khung_mo_duoc_va_khong_chua_cau_hoi(client):
    r = client[0].get("/sus")
    assert r.status_code == 200 and "sus.js" in r.text and "Câu 2.1" not in r.text


def test_admin_bat_cong_tac_va_khong_doi_cai_dat_khac(db):
    c = dang_nhap_ok(db, "trang", "admin")
    r = c.put(CAI_DAT, json=body_cai_dat(sus_mo=True), headers=ORIGIN)
    assert r.status_code == 200 and r.json()["sus_mo"] is True and r.json()["thay_doi"] == ["sus_mo"]
    assert c.get(STATUS).json()["mo"] is True
    cu = c.put(CAI_DAT, json=body_cai_dat(), headers=ORIGIN)        # giao diện cũ không gửi sus_mo: giữ nguyên
    assert cu.json()["sus_mo"] is True and cu.json()["thay_doi"] == []


# ---------- Gửi và lưu ----------

def test_luu_du_truong_va_khong_co_du_lieu_nhan_dang(mo):
    c, d = mo
    r = c.post(SUBMIT, json=bai(5, 1, src="ket_qua", gop_y="  Gọi tôi 0912 345 678 hoặc a.b@gmail.com  "))
    assert r.status_code == 200 and r.json() == {"ok": True}
    p = d[sus_store.COL_SUS].find_one()
    assert set(p) == {"_id", "nhom_doi_tuong", *sus_store.CAU, "diem_sus", "gui_luc", "nguon", "data_label", "gop_y"}
    assert p["diem_sus"] == 100.0 and p["nguon"] == "trang_ket_qua" and p["data_label"] == "that"
    assert p["gop_y"] == "Gọi tôi [đã ẩn] hoặc [đã ẩn]"


def test_ban_thu_mang_nhan_thu_va_nguon_lien_ket(mo):
    c, d = mo
    assert c.post(SUBMIT, json=bai(thu=True)).status_code == 200
    p = d[sus_store.COL_SUS].find_one()
    assert p["data_label"] == "thu" and p["nguon"] == "lien_ket" and "gop_y" not in p


@pytest.mark.parametrize("sua", [{"c2_3": 0}, {"c2_3": 6}, {"c2_3": "4"}, {"c2_3": 2.5}, {"c2_3": True}, {"c2_3": None},
                                 {"nhom_doi_tuong": "giao_vien"}, {"gop_y": "a" * 501}, {"email": "a@b.vn"}])
def test_bai_sai_bi_tu_choi(mo, sua):
    c, d = mo
    assert c.post(SUBMIT, json=bai(**sua)).status_code == 422
    assert d[sus_store.COL_SUS].count_documents({}) == 0


@pytest.mark.parametrize("thieu", ["nhom_doi_tuong", "c2_1", "c2_10"])
def test_thieu_cau_bi_tu_choi(mo, thieu):
    c, d = mo
    assert c.post(SUBMIT, json={k: v for k, v in bai().items() if k != thieu}).status_code == 422
    assert d[sus_store.COL_SUS].count_documents({}) == 0


def test_gop_y_dung_500_ky_tu_van_nhan(mo):
    assert mo[0].post(SUBMIT, json=bai(gop_y="a" * 500)).status_code == 200


def test_gioi_han_toc_do(mo, monkeypatch):
    monkeypatch.setattr(sus_api.gioi_han_gui, "toi_da", 2)
    assert [mo[0].post(SUBMIT, json=bai()).status_code for _ in range(3)] == [200, 200, 429]


# ---------- Trang quản trị ----------

def them(d, le, chan, **sua):
    d[sus_store.COL_SUS].insert_one(sus_store.tao_ban_ghi(bai(le, chan, **sua)))


def test_thong_ke_theo_nhan(db):
    them(db, 5, 1, nhom_doi_tuong="thpt", gop_y="Ổn")            # 100
    them(db, 3, 3)                                               # 50
    db[sus_store.COL_SUS].update_one({"diem_sus": 100.0}, {"$set": {"gui_luc": datetime(2026, 1, 1)}})   # phiếu 100 cũ hơn
    them(db, 1, 5, thu=True)                                     # 0, nhãn thử: không lẫn vào "that"
    c = dang_nhap_ok(db, "xem", "viewer")
    kq = c.get(QT).json()
    assert (kq["so_phieu"], kq["trung_binh"], kq["trung_vi"], kq["nho_nhat"], kq["lon_nhat"]) == (2, 75.0, 75.0, 50.0, 100.0)
    assert kq["do_lech_chuan"] == 35.36 and kq["cau"][0]["trung_binh"] == 4.0 and kq["cau"][1]["trung_binh"] == 2.0
    assert [v["so_phieu"] for v in kq["vai_tro"]] == [0, 1, 1, 0]
    assert [set(p) for p in kq["phieu"]] == [{"gui_luc", "nhom_doi_tuong", "diem_sus", "nguon", "gop_y", "tra_loi"}] * 2   # không có ID
    moi_nhat = kq["phieu"][0]
    assert moi_nhat["nhom_doi_tuong"] == "Sinh viên" and moi_nhat["gop_y"] == "" and set(moi_nhat["tra_loi"]) == set(sus_store.CAU)
    assert len(kq["thang"]) == 5 and kq["cau_1"].startswith("Câu 1.") and kq["cau_3"].startswith("Câu 3.")
    assert c.get(QT + "?nhan=thu").json()["so_phieu"] == 1
    assert c.get(QT + "?nhan=abc").status_code == 422


def test_khong_co_phieu(db):
    kq = dang_nhap_ok(db, "trang", "admin").get(QT).json()
    assert kq["so_phieu"] == 0 and kq["trung_binh"] is None and kq["do_lech_chuan"] is None and kq["phieu"] == []


def test_csv_khong_co_cot_nhan_dang(db):
    them(db, 4, 2, gop_y="=1+1")
    c = dang_nhap_ok(db, "xem", "viewer")
    r = c.get(QT + "/export.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    dong = list(csv.reader(io.StringIO(r.text.lstrip("﻿"))))
    assert dong[0] == ["gui_luc_utc", "nhom_doi_tuong", *sus_store.CAU, "diem_sus", "gop_y", "nguon", "data_label"]
    assert dong[1][1] == "Sinh viên" and dong[1][-3] == "'=1+1"                  # chặn công thức Excel
    assert db["audit_log"].count_documents({"action": "data_export", "collection": sus_store.COL_SUS}) == 1


def test_quan_tri_chi_doc_va_can_quyen(db):
    them(db, 4, 2)
    routes = [(duong, r) for duong, r, _ in duyet_route(main.app.routes) if duong.startswith(QT)]
    assert len(routes) == 2 and all(r.methods == {"GET"} for _, r in routes)     # không có đường sửa hay xóa
    admin = dang_nhap_ok(db, "trang", "admin")
    assert admin.delete(QT, headers=ORIGIN).status_code == 405
    assert dang_nhap_ok(db, "cham", "rater", ip="2.2.2.2").get(QT).status_code == 403
    from fastapi.testclient import TestClient
    assert TestClient(main.app).get(QT).status_code == 401
    assert db[sus_store.COL_SUS].count_documents({}) == 1


def test_don_du_lieu_thu_khong_dung_phieu_sus(db):
    from sparkmind import du_lieu_thu
    them(db, 4, 2, thu=True)
    du_lieu_thu.xoa(db, {"_id": "u", "username": "trang", "role": "admin"}, "XOA")
    assert db[sus_store.COL_SUS].count_documents({}) == 1


def test_trang_ket_qua_co_lien_ket_chi_khi_mo():
    kq, h1 = ((GOC / "web" / f).read_text(encoding="utf-8") for f in ("result.js", "survey1.js"))
    assert 'goiApi("/api/sus/status")' in kq and "!r.du_lieu.mo) return" in kq and "/sus?src=ket_qua" in kq
    assert kq.count("lienKetSus()") == 3 and "goc.append(lienKetSus())" in h1   # hàm + 2 màn kết quả; thêm màn cảm ơn hướng 1
