"""Gợi ý thói quen dùng AI: quy tắc chọn (hàm thuần), nội dung đúng nguyên văn, API và thẻ trên trang kết quả."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sparkmind.suggestions import CAU_B4, chon_goi_y  # noqa: E402
from tests.test_predict import DUNG, client, demo, nguoi_xong  # noqa: F401  (client: fixture máy chủ thử)
from tests.test_result_page import chay_node, doc, nd

ND = nd("suggestions_v1.json")
CHUNG = ND["goi_y_chung"]["noi_dung"]
THEO_CAU = {g["cau"]: g["noi_dung"] for g in ND["goi_y"]}


def b4(**doi):
    """7 câu đều 3 (không câu nào thỏa), đổi những câu cần thử."""
    return {**{c: 3 for c in CAU_B4}, **doi}


def cau_hien(tra_loi):
    return [m["noi_dung"] for m in chon_goi_y(tra_loi, ND)["muc"]]


def test_khong_cau_nao_thoa_thi_goi_y_chung():
    kq = chon_goi_y(b4(), ND)
    assert [m["noi_dung"] for m in kq["muc"]] == [CHUNG] and kq["muc"][0]["nguon"] == "Tham khảo: UNESCO (2023)"


def test_nam_cau_thoa_thi_dung_ba_cau_uu_tien_cao_nhat():
    tra_loi = b4(B4_1=1, B4_2=1, B4_4=1, B4_6=5, B4_3=5)                  # 5 câu thỏa
    assert cau_hien(tra_loi) == [THEO_CAU[c] for c in ("B4_3", "B4_6", "B4_4")]


def test_chi_b4_6_bang_5_thi_dung_goi_y_2():
    assert cau_hien(b4(B4_6=5)) == [THEO_CAU["B4_6"]]


@pytest.mark.parametrize("cau,diem", [("B4_3", 4), ("B4_6", 4), ("B4_5", 2), ("B4_4", 2), ("B4_2", 2), ("B4_7", 2), ("B4_1", 2)])
def test_dung_nguong_thi_hien(cau, diem):
    assert cau_hien(b4(**{cau: diem})) == [THEO_CAU[cau]]


@pytest.mark.parametrize("cau", CAU_B4)
def test_diem_3_khong_hien(cau):
    assert cau_hien(b4(**{cau: 3})) == [CHUNG]


def test_khong_dao_chieu():
    assert cau_hien(b4(B4_3=1, B4_6=1, B4_1=5, B4_2=5, B4_4=5, B4_5=5, B4_7=5)) == [CHUNG]


@pytest.mark.parametrize("tra_loi", [None, {}, {c: None for c in CAU_B4}])
def test_khong_co_b4_thi_khong_hien_khu_vuc(tra_loi):
    assert chon_goi_y(tra_loi, ND) is None


def test_noi_dung_dung_nguyen_van():
    assert ND["tieu_de"] == "Gợi ý thói quen sử dụng AI chủ động"
    assert ND["ghi_chu"].strip() == ("Lưu ý: Các gợi ý dưới đây là những thói quen sử dụng AI chủ động được khuyến nghị trong các nghiên cứu, mang tính tham khảo. "
                             "Chúng không phải kết luận rút ra từ mô hình và không bảo đảm làm tăng năng lực sáng tạo.")
    assert [(g["uu_tien"], g["cau"], g.get("tu_diem"), g.get("den_diem"), g["nguon"]) for g in ND["goi_y"]] == [
        (1, "B4_3", 4, None, "Lee và cộng sự (2025)"), (2, "B4_6", 4, None, "Zhai và cộng sự (2024)"),
        (3, "B4_5", None, 2, "Bastani và cộng sự (2025)"), (4, "B4_4", None, 2, "Doshi và Hauser (2024)"),
        (5, "B4_2", None, 2, "Kumar và cộng sự (2025)"), (6, "B4_7", None, 2, "Lee và Chung (2024)"),
        (7, "B4_1", None, 2, "UNESCO (2023)")]
    assert CHUNG == "Hãy tiếp tục kết hợp ý của mình với gợi ý của AI và kiểm tra lại các thông tin quan trọng."


def test_api_demo_tra_goi_y(client):
    c, db = client
    truoc = {n: db[n].count_documents({}) for n in db.list_collection_names()}
    d = demo(c, b4(B4_6=5)).json()
    assert d["goi_y"]["tieu_de"] == ND["tieu_de"] and [m["noi_dung"] for m in d["goi_y"]["muc"]] == [THEO_CAU["B4_6"]]
    assert {n: db[n].count_documents({}) for n in db.list_collection_names()} == truoc


def test_api_nghien_cuu_tra_goi_y_giong_demo(client):
    c, db = client
    token = nguoi_xong(db, xong=True)
    d = c.get("/api/research/result", headers={"X-Session-Token": token}).json()
    assert d["goi_y"] == demo(c, DUNG).json()["goi_y"] and d["goi_y"]["muc"]


@pytest.mark.parametrize("a4,co_b4", [("3", True), ("4", False)])
def test_api_khong_dang_dung_ai_khong_co_goi_y(client, a4, co_b4):
    c, db = client
    token = nguoi_xong(db, xong=True, co_b4=co_b4, a4=a4)
    assert "goi_y" not in c.get("/api/research/result", headers={"X-Session-Token": token}).json()


def test_js_khong_viet_cung_chu_va_dat_cuoi_ket_qua():
    js = doc("web/result.js")
    assert ND["tieu_de"] not in js and "Tham khảo:" not in js and "UNESCO" not in js
    assert "theXacSuat(kq), theGoiY(kq.goi_y),\n    theLuuY()" in js


def test_node_the_goi_y_hien_du_chu_va_an_khi_khong_co():
    goi_y = json.dumps(chon_goi_y(b4(B4_3=5), ND), ensure_ascii=False)
    kq = chay_node("chay('web/result.js'); ctx.g = " + goi_y + ";\n"
                   "console.log(JSON.stringify({ co: vm.runInContext('theGoiY(g)', ctx), khong: vm.runInContext('theGoiY(null)', ctx) }));")
    chu = json.dumps(kq["co"], ensure_ascii=False)
    assert kq["khong"] == [] and kq["co"]["tt"]["class"] == "the dong-gop the-goi-y"
    assert ND["tieu_de"] in chu and "Tham khảo: Lee và cộng sự (2025)" in chu
