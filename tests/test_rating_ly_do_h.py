"""Kiểm tra quy ước "chọn H (Khác) hoặc X thì BẮT BUỘC ghi lý do một dòng" (group_note trong collection ratings).
Dùng DB giả (mongomock); không chạm MongoDB thật. Dùng lại fixture và hàm hỗ trợ của test_rating.py."""
import csv
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from test_rating import GOC, bai_cua_muc, db, du_lieu, gui_bai, he, ma_muc, rating_cua, theo_bai  # noqa: E402,F401  (fixture dùng lại)
from sparkmind import ai_compare, rating_agreement, rating_content  # noqa: E402

LY_DO = "Ý này nói về cảm xúc, không phải công dụng"


def luu(he, ma, diem, **them):
    """Lưu một mục qua endpoint từng mục (cùng quy tắc với lưu cả bài)."""
    return he["r1"].put(f"/api/rate/items/{ma}/rating", json={"diem": diem, **them}, headers=GOC)


def doc_ratings(he, ma, nguoi="cham1"):
    return he["db"]["ratings"].find_one({"item_code": ma, "rater": nguoi})


# ---------- Thiếu lý do thì bị từ chối ----------

@pytest.mark.parametrize("them", [{}, {"group_note": ""}, {"group_note": "   "}, {"group_note": "abcd"}, {"group_note": " a \n b "}])
def test_chon_h_thieu_ly_do_bi_tu_choi(he, them):
    ma = ma_muc(he, 1)
    r = luu(he, ma, {"nhom": "H"}, **them)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "thieu_ly_do_h"
    assert he["db"]["ratings"].count_documents({}) == 0


def test_luu_ca_bai_thieu_ly_do_h_thi_khong_ghi_gi_ca_muc_khac(he):
    b1 = theo_bai(he["db"])["B-0001"]
    muc = [{"item_code": b1[0]["item_code"], "diem": {"nhom": "A"}}, {"item_code": b1[1]["item_code"], "diem": {"nhom": "H"}}]
    r = gui_bai(he["r1"], "B-0001", muc, 422)
    assert r.json()["detail"]["code"] == "thieu_ly_do_h" and he["db"]["ratings"].count_documents({}) == 0   # mục A hợp lệ cũng không được ghi


# ---------- Đủ lý do thì lưu ----------

def test_chon_h_du_ly_do_thi_luu_va_chi_nguoi_cham_do_thay(he):
    ma = ma_muc(he, 1)
    assert luu(he, ma, {"nhom": "H"}, group_note=f"  {LY_DO}\n  thêm  ").status_code == 200
    assert doc_ratings(he, ma)["group_note"] == LY_DO + " thêm"               # một dòng, bỏ khoảng trắng thừa
    assert rating_cua(he, "r1", ma)["group_note"] == LY_DO + " thêm" and doc_ratings(he, ma)["hoan_tat"] is True
    assert rating_cua(he, "r2", ma) is None                                   # người chấm kia không thấy gì


def test_luu_ca_bai_co_ly_do_h(he):
    b1 = theo_bai(he["db"])["B-0001"]
    gui_bai(he["r1"], "B-0001", [{"item_code": b1[0]["item_code"], "diem": {"nhom": "H"}, "group_note": LY_DO}])
    assert doc_ratings(he, b1[0]["item_code"])["group_note"] == LY_DO


@pytest.mark.parametrize("them", [{}, {"group_note": "   "}, {"group_note": "abcd"}, {"ghi_chu": "chỉ ghi ở ô Ghi chú"}])
def test_game1_chon_x_thieu_ly_do_bi_tu_choi(he, them):
    r = luu(he, ma_muc(he, 1), {"nhom": "X"}, **them)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "thieu_ly_do_h"
    assert he["db"]["ratings"].count_documents({}) == 0


def test_game1_chon_x_du_ly_do_thi_luu(he):
    ma = ma_muc(he, 1)
    assert luu(he, ma, {"nhom": "X"}, group_note=LY_DO).status_code == 200 and doc_ratings(he, ma)["group_note"] == LY_DO


@pytest.mark.parametrize("tieu_chi", ["them_y_moi", "khac_goc", "kha_thi"])
def test_game3_x_o_tung_tieu_chi_bat_buoc_ly_do(he, tieu_chi):
    ma, diem = ma_muc(he, 3), {"them_y_moi": 3, "khac_goc": 3, "kha_thi": 3, tieu_chi: "X"}
    r = luu(he, ma, diem)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "thieu_ly_do_h" and he["db"]["ratings"].count_documents({}) == 0
    assert luu(he, ma, {tieu_chi: "X"}).status_code == 422   # chấm dở (mới một ô X) cũng phải có lý do
    assert luu(he, ma, diem, group_note=LY_DO).status_code == 200 and doc_ratings(he, ma)["group_note"] == LY_DO


# ---------- Đổi H sang nhóm khác thì không lưu lý do ----------

def test_doi_h_sang_nhom_khac_xoa_ly_do_va_bo_qua_ly_do_gui_kem(he):
    ma = ma_muc(he, 1)
    luu(he, ma, {"nhom": "H"}, group_note=LY_DO)
    assert luu(he, ma, {"nhom": "B"}, group_note=LY_DO).status_code == 200      # giao diện không gửi, nhưng gửi thì server vẫn bỏ qua
    assert doc_ratings(he, ma)["group_note"] == "" and doc_ratings(he, ma)["diem"] == {"nhom": "B"}
    luu(he, ma, {"nhom": "C"}, group_note="x" * 500)                            # nhóm khác H: lý do dài cũng không bị lỗi, không được lưu
    assert doc_ratings(he, ma)["group_note"] == ""


def test_ghi_chu_thuong_van_giu_khi_doi_nhom(he):
    ma = ma_muc(he, 1)
    luu(he, ma, {"nhom": "H"}, group_note=LY_DO, ghi_chu="ghi chú chung")
    luu(he, ma, {"nhom": "A"}, ghi_chu="ghi chú chung")
    assert doc_ratings(he, ma)["ghi_chu"] == "ghi chú chung"                    # ghi_chu cũ vẫn là trường riêng, không bị lý do H thay thế


def test_game3_khong_co_x_thi_khong_luu_ly_do(he):
    ma = ma_muc(he, 3)
    r = luu(he, ma, {"them_y_moi": 3, "khac_goc": 3, "kha_thi": 3}, group_note=LY_DO)
    assert r.status_code == 200 and doc_ratings(he, ma)["group_note"] == ""


# ---------- Quá dài bị chặn ----------

def test_ly_do_toi_da_200_ky_tu(he):
    ma = ma_muc(he, 1)
    assert luu(he, ma, {"nhom": "H"}, group_note="a" * 200).status_code == 200
    r = luu(he, ma, {"nhom": "H"}, group_note="a" * 201)
    assert r.status_code == 422 and r.json()["detail"]["code"] == "ly_do_h_qua_dai"
    assert doc_ratings(he, ma)["group_note"] == "a" * 200                        # lần lưu hỏng không đổi bản đã lưu
    assert luu(he, ma, {"nhom": "H"}, group_note="a" * 2001).status_code == 422   # chặn cứng ở lớp nhận dữ liệu


def test_gioi_han_lay_tu_rating_guide():
    cau = rating_content.huong_dan()["game1"]["ly_do_h"]
    assert (cau["ma_nhom"], cau["toi_thieu"], cau["toi_da"]) == ("H", 5, 200)
    assert cau["ma_nhom"] in rating_content.ma_nhom_game1()


# ---------- Bản ghi cũ (pilot) vẫn đọc được ----------

def cai_ban_cu(he, nguoi="cham1"):
    """Bản chấm H cũ: không có trường group_note."""
    ma = ma_muc(he, 1)
    he["db"]["ratings"].insert_one({"item_code": ma, "rater": nguoi, "rating_batch": "dot1", "diem": {"nhom": "H"}, "hoan_tat": True,
                                    "ghi_chu": "", "thoi_gian_cham_giay": 5, "thoi_gian_sua_giay": 0})
    return ma


def test_ban_cu_h_khong_ly_do_van_doc_duoc_o_ca_ba_cho(he):
    ma = cai_ban_cu(he)
    assert rating_cua(he, "r1", ma)["group_note"] == ""                           # người chấm mở lại bài: không lỗi
    muc = he["admin"].get("/api/admin/rating/batches/dot1/answers?game=1")
    assert muc.status_code == 200 and next(x for x in muc.json()["muc"] if x["item_code"] == ma)["diem"]["cham1"]["diem"] == {"nhom": "H"}
    r = he["admin"].get("/api/admin/rating/batches/dot1/export/ratings.csv")
    dong = next(d for d in csv.DictReader(io.StringIO(r.text.lstrip("﻿"))) if d["item_code"] == ma)
    assert r.status_code == 200 and dong["group_note"] == ""


def test_trang_xem_tra_loi_hien_chua_co_ly_do_cho_ban_cu():
    """Chữ "(chưa có lý do)" nằm trong content và trang xem câu trả lời dùng nó khi H mà chưa có group_note."""
    import json
    goc = Path(__file__).resolve().parents[1]
    ui = json.loads((goc / "content" / "admin_ui.json").read_text(encoding="utf-8"))
    assert ui["xem_tra_loi"]["chua_co_ly_do"] == "(chưa có lý do)"
    js = (goc / "web" / "admin" / "js" / "page-rating-answers.js").read_text(encoding="utf-8")
    assert "chua_co_ly_do" in js and "innerHTML" not in js


def test_sua_ban_cu_h_thi_van_phai_co_ly_do(he):
    ma = cai_ban_cu(he)
    assert luu(he, ma, {"nhom": "H"}).status_code == 422                          # sửa lại mà vẫn H thì phải bổ sung lý do
    assert luu(he, ma, {"nhom": "H"}, group_note=LY_DO).status_code == 200


# ---------- Không ảnh hưởng kappa ----------

def test_kappa_khong_doi_khi_co_ly_do_h(he):
    ma1 = [m["item_code"] for m in he["db"]["rating_items"].find({"game": 1}).sort("item_code", 1)]
    for i, ma in enumerate(ma1):
        nhom = "H" if i % 2 == 0 else "A"
        luu(he, ma, {"nhom": nhom}, **({"group_note": LY_DO} if nhom == "H" else {}))
        he["r2"].put(f"/api/rate/items/{ma}/rating", json={"diem": {"nhom": "H" if i % 3 == 0 else "A"}, **({"group_note": LY_DO} if i % 3 == 0 else {})}, headers=GOC)
    truoc = rating_agreement.do_dong_thuan(he["db"], "dot1", "cham1", "cham2", 1)
    he["db"]["ratings"].update_many({}, {"$unset": {"group_note": ""}})            # bỏ hết lý do: kết quả đồng thuận phải y hệt
    sau = rating_agreement.do_dong_thuan(he["db"], "dot1", "cham1", "cham2", 1)
    assert truoc == sau and truoc["game1"]["so_muc"] == len(ma1)


# ---------- Xuất CSV: chỉ thêm cột ----------

def test_csv_xuat_diem_them_cot_group_note_o_cuoi_va_giu_cot_cu(he):
    ma = ma_muc(he, 1)
    luu(he, ma, {"nhom": "H"}, group_note="=HYPERLINK(\"x\") lý do", ghi_chu="gc")
    r = he["admin"].get("/api/admin/rating/batches/dot1/export/ratings.csv")
    tieu_de = next(csv.reader(io.StringIO(r.text.lstrip("﻿"))))
    assert tieu_de[:11] == ["item_code", "bai_ma", "game", "rating_batch", "rater", "nhom", "them_y_moi", "khac_goc", "kha_thi", "hoan_tat", "thoi_gian_cham_giay"]
    assert tieu_de[-2:] == ["ghi_chu", "group_note"]
    dong = next(d for d in csv.DictReader(io.StringIO(r.text.lstrip("﻿"))) if d["item_code"] == ma)
    assert dong["group_note"].startswith("'=HYPERLINK") and dong["ghi_chu"] == "gc"   # chống công thức Excel như các cột chữ khác


def test_ai_vs_human_them_cot_ly_do_h_o_cuoi(he):
    ma = ma_muc(he, 1)
    luu(he, ma, {"nhom": "H"}, group_note=LY_DO)
    d = {"item_code": ma, "game": 1, "noi_dung": {"do_vat": "gạch", "cong_dung": "x"}, "ai": {"scores": {"nhom": "A"}, "note": "n"},
         "nguoi": {"cham1": {"nhom": "H"}}, "ly_do_h": {"cham1": LY_DO}}
    dong = ai_compare.dong_csv([d], ["cham1"])[0]
    assert list(dong)[-1] == "cham1_ly_do_h" and dong["cham1_ly_do_h"] == LY_DO and list(dong)[-2] == "ai_note"
    d["nguoi"]["cham1"] = {"nhom": "B"}
    assert ai_compare.dong_csv([d], ["cham1"])[0]["cham1_ly_do_h"] is None       # không phải H thì không có lý do


# ---------- An toàn khi hiển thị lại ----------

def test_ly_do_chua_ma_html_duoc_luu_nguyen_van_va_giao_dien_khong_dung_innerhtml(he):
    ma = ma_muc(he, 1)
    doc = "<img src=x onerror=alert(1)> lý do\x00\x07"
    assert luu(he, ma, {"nhom": "H"}, group_note=doc).status_code == 200
    luu_lai = doc_ratings(he, ma)["group_note"]
    assert "\x00" not in luu_lai and "\x07" not in luu_lai and "<img" in luu_lai   # bỏ ký tự điều khiển; chữ hiện bằng textContent nên không chạy mã
    goc = Path(__file__).resolve().parents[1] / "web" / "admin" / "js"
    for ten in ("rate-muc.js", "page-rate.js", "page-rating-answers.js", "dom.js"):
        noi_dung = (goc / ten).read_text(encoding="utf-8")
        assert "innerHTML" not in noi_dung.replace("không dùng innerHTML", "")


# ---------- Người chấm không thấy AI ----------

def test_nguoi_cham_khong_thay_diem_ai_hay_co(he):
    ma = ma_muc(he, 1)
    luu(he, ma, {"nhom": "H"}, group_note=LY_DO)
    chu = he["r1"].get(f"/api/rate/bai/{bai_cua_muc(he, ma)}").text.lower()
    assert all(t not in chu for t in ("ai_scores", "flags", "flag_count", "data_label", "participant"))
    import inspect
    from sparkmind import rating_bai, rating_store
    assert "ai_scores" not in inspect.getsource(rating_store) + inspect.getsource(rating_bai).replace("Điểm AI nằm ở collection riêng", "")
