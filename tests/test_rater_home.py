"""Kiểm tra trải nghiệm người chấm: trang chủ thống kê cá nhân, hai phần riêng, hướng dẫn dạng slide, bảng mốc một nguồn. DB giả (mongomock)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_rating import GOC, MK, db, du_lieu, he, ma_muc, muc_cua, vao  # noqa: E402,F401
from server import main  # noqa: E402
from sparkmind import rating_content  # noqa: E402

GOC_REPO = Path(__file__).resolve().parents[1]
TU_CAM = ["data_label", "participant", "seed", "kappa", "ai_score", "nguon_khoa", "email", "ip_hash", "password"]


def luu(c, ma, diem, giay=20):
    r = c.put(f"/api/rate/items/{ma}/rating", json={"diem": diem, "thoi_gian_cham_giay": giay}, headers=GOC)
    assert r.status_code == 200
    return r


def phan(d, khoa):
    return next(p for p in d["dot"][0]["phan"] if p["ma"] == khoa)


def cham_vai(he):
    """cham1: xong 2 mục Phần 1 (20 giây/mục), một nháp ở Phần 2."""
    g1 = [m["item_code"] for m in muc_cua(he["db"]) if m["game"] == 1]
    g3 = [m["item_code"] for m in muc_cua(he["db"]) if m["game"] == 3]
    for ma in g1[:2]:
        luu(he["r1"], ma, {"nhom": "A"})
    luu(he["r1"], g3[0], {"them_y_moi": 3})
    return g1, g3


def test_trang_chu_dem_dung_theo_hai_phan(he):
    g1, g3 = cham_vai(he)
    d = he["r1"].get("/api/rate/home").json()
    p1, p2 = phan(d, "phan1"), phan(d, "phan2")
    assert (p1["tong"], p1["xong"], p1["nhap"], p1["chua"]) == (6, 2, 0, 4) and p1["ma_tiep"] == g1[2] and p1["ma_dau"] == g1[0]
    assert (p2["tong"], p2["xong"], p2["nhap"], p2["chua"]) == (4, 0, 1, 3) and p2["ma_tiep"] == g3[0]    # nháp chưa tính là xong, "tiếp tục" quay lại nháp
    assert d["dot"][0]["name"] == "dot1" and d["co_dot"] is True and d["ten"] == "cham1"


def test_thong_ke_ca_nhan_thoi_gian_hom_nay_lan_cuoi(he):
    cham_vai(he)
    ca = he["r1"].get("/api/rate/home").json()["ca_nhan"]
    assert ca["phan1"] == {"tb_giay": 20, "con_lai_giay": 80}        # 4 mục chưa xong x 20 giây
    assert ca["phan2"] == {"tb_giay": None, "con_lai_giay": None}    # chưa có mục xong nào: không bịa số
    assert ca["hom_nay"] == 2 and ca["lan_cuoi"]
    assert set(ca) == {"phan1", "phan2", "lan_cuoi", "hom_nay"}      # không có phân bố điểm hay trường lạ


def test_thong_ke_chi_cua_nguoi_goi_va_khong_ro_ri(he):
    cham_vai(he)
    he["r2"].put(f"/api/rate/items/{ma_muc(he, 1)}/rating", json={"diem": {"nhom": "E"}, "ghi_chu": "bí mật của người 2", "thoi_gian_cham_giay": 999}, headers=GOC)
    r1, r2 = he["r1"].get("/api/rate/home"), he["r2"].get("/api/rate/home")
    assert r1.json()["ca_nhan"]["hom_nay"] == 2 and r2.json()["ca_nhan"]["hom_nay"] == 1
    assert r2.json()["ca_nhan"]["phan1"]["tb_giay"] == 999 and r1.json()["ca_nhan"]["phan1"]["tb_giay"] == 20     # mỗi người một số
    assert phan(r2.json(), "phan1")["xong"] == 1 and phan(r2.json(), "phan2")["xong"] == 0
    for r in (r1, r2):
        for cam in TU_CAM:
            assert cam not in r.text.lower(), cam
    assert "cham2" not in r1.text and "cham1" not in r2.text and "bí mật" not in r1.text
    assert "them_y_moi" not in r1.text and '"nhom"' not in r1.text   # không trả điểm đã cho


def test_nguoi_cham_moi_va_dot_giao_rieng(he):
    vao(he["db"], "cham3", "rater", "10.0.0.9")
    c = TestClient(main.app, client=("10.0.0.9", 5))
    c.post("/api/auth/login", json={"username": "cham3", "password": MK}, headers=GOC)
    h = c.get("/api/rate/home").json()
    assert h["ca_nhan"]["hom_nay"] == 0 and h["ca_nhan"]["lan_cuoi"] is None and h["da_xem_huong_dan"] is False
    he["db"]["rating_batches"].update_one({"name": "dot1"}, {"$set": {"raters": ["cham1"]}})      # đợt giao riêng cho người khác
    h = c.get("/api/rate/home").json()
    assert h["dot"] == [] and h["co_dot"] is False


def test_phan_quyen_trang_chu_va_huong_dan(he):
    for duong in ("/api/rate/home", "/api/rate/rater-guide"):
        assert he["viewer"].get(duong).status_code == 403
        assert he["r1"].get(duong).status_code == 200 and he["admin"].get(duong).status_code == 200
        assert TestClient(main.app).get(duong).status_code == 401
    assert he["viewer"].post("/api/rate/guide-seen", json={}, headers=GOC).status_code == 403
    assert he["admin"].get("/api/rate/home").json()["dot"] == []                              # admin chỉ thấy dữ liệu của chính mình (không được giao đợt)
    assert he["r1"].post("/api/rate/guide-seen", json={}, headers={"Origin": "http://khac.example"}).status_code == 403   # sai Origin bị chặn


def test_da_xem_huong_dan_luu_theo_tai_khoan(he):
    assert he["r1"].get("/api/rate/home").json()["da_xem_huong_dan"] is False
    assert he["r1"].post("/api/rate/guide-seen", json={}, headers=GOC).json() == {"ok": True}
    lan_dau = he["db"]["users"].find_one({"username": "cham1"})["rater_guide_seen_at"]
    assert he["r1"].post("/api/rate/guide-seen", json={}, headers=GOC).status_code == 200      # gọi lại không lỗi
    assert he["r1"].get("/api/rate/home").json()["da_xem_huong_dan"] is True
    assert he["r2"].get("/api/rate/home").json()["da_xem_huong_dan"] is False                 # tài khoản khác không bị ảnh hưởng
    assert he["db"]["users"].find_one({"username": "cham1"})["rater_guide_seen_at"] == lan_dau   # giờ lần đầu giữ nguyên


def test_danh_sach_muc_co_trang_thai_va_dot(he):
    g1, g3 = cham_vai(he)
    d = he["r1"].get("/api/rate/items").json()
    tt = {m["item_code"]: m["trang_thai"] for m in d["muc"]}
    assert tt[g1[0]] == "xong" and tt[g3[0]] == "nhap" and tt[g1[5]] == "chua" and d["da_cham"] == 2
    assert {m["dot"] for m in d["muc"]} == {"dot1"}
    assert {m["trang_thai"] for m in he["r2"].get("/api/rate/items").json()["muc"]} == {"chua"}   # người kia không thấy trạng thái của cham1


# ---------- Hướng dẫn: một nguồn bảng ----------

def chuoi_cua(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if not k.startswith("_ghi_chu"):
                yield from chuoi_cua(v)
    elif isinstance(x, list):
        for v in x:
            yield from chuoi_cua(v)


def chu_cua_bang() -> list:
    rg = rating_content.huong_dan()
    return ([n["ten"] for n in rg["game1"]["nhom"]] + [n["vi_du"] for n in rg["game1"]["nhom"]]
            + [m for c in rg["game3"]["tieu_chi"] for m in c["moc"].values() if m != "Mức trung gian"])


def test_huong_dan_khong_chep_bang_nhom_va_bang_moc():
    hd = rating_content.huong_dan_nguoi_cham()
    cac_chuoi = list(chuoi_cua(hd))
    ngoai_vi_du = [c for sl in hd["slides"] for k in sl["khoi"] if k["loai"] != "vi_du" for c in chuoi_cua(k)]   # slide ví dụ do Trang soạn, được nhận xét bằng lời gần giống mốc
    van_ban_hd = "\n".join(ngoai_vi_du)
    for chu in chu_cua_bang():
        assert chu not in cac_chuoi, f"rater_guide.json chép lại chữ của rating_guide.json: {chu}"   # không chuỗi nào trùng hệt một ô của bảng
        assert len(chu) < 15 or chu not in van_ban_hd, f"rater_guide.json chép lại cụm dài của bảng: {chu}"
    khoi = [k for s in hd["slides"] for k in s["khoi"]]
    assert [k["loai"] for k in khoi].count("bang_nhom") == 1 and [k["loai"] for k in khoi].count("bang_moc") == 1
    assert all(set(k) == {"loai"} for k in khoi if k["loai"].startswith("bang_"))              # chỉ là chỗ đặt bảng, không có nội dung bảng


def test_api_huong_dan_tra_chu_va_bang_tu_rating_guide(he):
    d = he["r1"].get("/api/rate/rater-guide").json()
    assert [s["tieu_de"] for s in d["huong_dan"]["slides"]][:3] == ["Chào bạn, cảm ơn bạn đã giúp SparkMind", "Bạn sẽ chấm hai phần", "Quy tắc chung"]
    assert len(d["huong_dan"]["slides"]) == 10 and "_ghi_chu" not in json.dumps(d)
    assert d["bang"]["game1"]["nhom"] == rating_content.huong_dan()["game1"]["nhom"]
    assert d["bang"]["game3"]["tieu_chi"] == rating_content.huong_dan()["game3"]["tieu_chi"]


def test_slide_dung_chu_da_chot():
    hd = rating_content.huong_dan_nguoi_cham()
    assert [s["tieu_de"] for s in hd["slides"]] == ["Chào bạn, cảm ơn bạn đã giúp SparkMind", "Bạn sẽ chấm hai phần", "Quy tắc chung", "Phần 1: bạn sẽ thấy gì",
                                                    "Phần 1: chọn nhóm thế nào", "Phần 2: bạn sẽ thấy gì", "Bảng mốc điểm", "Ví dụ minh họa (không phải bài thật)",
                                                    "Cách dùng trang chấm", "Bảo mật và đạo đức"]
    van_ban = "\n".join(chuoi_cua(hd))
    for cau in ["Nghỉ ngắn sau mỗi 30 mục để điểm không bị lệch do mệt.", "Cấm bán mọi đồ nhựa trên cả nước.", "Mức 2 và 4 là mức trung gian giữa các mốc bên cạnh.",
                "Không cần biết trước về AI hay thống kê, chỉ cần đọc kỹ và chấm theo mô tả.", "Đây chỉ là ví dụ để hiểu cách dùng ba tiêu chí độc lập"]:
        assert cau in van_ban
    vd = next(k for s in hd["slides"] for k in s["khoi"] if k["loai"] == "vi_du")
    assert [y["goi_y"] for y in vd["y_tuong"]] == [[1, 1, 5], [4, 4, 4], [3, 4, 1]]
    assert not any(re.search(r"\d+\s*giờ|\d+\s*phút", c) for c in chuoi_cua(hd["thoi_gian"]))   # không viết cứng số giờ


# ---------- Giao diện ----------

def test_khong_con_chuoi_muc_i_tong_chung_va_chu_nam_trong_content():
    ui = json.loads((GOC_REPO / "content/admin_ui.json").read_text(encoding="utf-8"))
    cb = ui["cham_bai"]
    assert "muc_so" not in cb and "Mục {i}/{tong}" not in json.dumps(ui, ensure_ascii=False)
    assert cb["phan1_so"] == "Phần 1 · Ý {i}/{tong}" and cb["phan2_so"] == "Phần 2 · Bài {i}/{tong}"
    for js in (GOC_REPO / "web/admin/js").glob("*.js"):
        van_ban = js.read_text(encoding="utf-8")
        assert "muc_so" not in van_ban and not re.search(r"Mục\s*\{?i\}?\s*/", van_ban), js.name
    dh = ui["dieu_huong"]
    assert [dh[k] for k in ("trang_chu", "cham_bai", "huong_dan", "doi_mat_khau", "dang_xuat")] == ["Trang chủ", "Chấm bài", "Hướng dẫn", "Đổi mật khẩu", "Đăng xuất"]


def test_js_khong_viet_cung_chu_cua_bang_nhom_va_bang_moc():
    js = "\n".join(p.read_text(encoding="utf-8") for p in (GOC_REPO / "web/admin/js").glob("*.js"))
    for c in chu_cua_bang():
        assert c not in js, f"JS viết cứng chữ của bảng: {c}"
    trang = (GOC_REPO / "web/admin/js/page-rate.js").read_text(encoding="utf-8")
    assert "huongDan.game1" in trang and "huongDan.game3" in trang and "khung-huong-dan" not in trang   # ngăn kéo lấy từ rating_guide.json, khung gập cũ đã bỏ


def test_trang_khung_nap_du_script_va_route_moi_nam_trong_quet_quyen(he):
    from test_admin_auth import duyet_route, route_thieu_kiem_quyen
    trang = he["admin"].get("/admin/").text
    for f in ("rate-phan.js", "rate-bang.js", "rate-slide.js", "rate-noi-dung-hd.js", "rate-ngan-keo.js", "page-rate-guide.js", "page-rate-home.js", "page-rate.js"):
        assert f"js/{f}" in trang
    cac = {d for d, r, _ in duyet_route(main.app.routes)}
    assert {"/api/rate/home", "/api/rate/rater-guide", "/api/rate/guide-seen"} <= cac
    assert route_thieu_kiem_quyen(main.app) == []


@pytest.mark.skipif(shutil.which("node") is None, reason="không có node")
def test_slide_va_phan_cham_chay_tren_dom_gia():
    """Logic phần chấm (lọc, đếm, điều hướng trong phần) và bộ slide (Trước/Sau, phím, chấm tròn, vuốt, Bỏ qua) trên DOM giả."""
    lenh = [shutil.which("node"), str(Path(__file__).with_name("rater_ui_dom_test.js")), str(GOC_REPO / "web/admin"), str(GOC_REPO / "content/admin_ui.json"),
            str(GOC_REPO / "content/rater_guide.json"), str(GOC_REPO / "content/rating_guide.json")]
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
