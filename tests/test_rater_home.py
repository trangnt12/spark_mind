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




def cham_muc(he, nguoi, m, diem, giay=20):
    """Lưu một mục qua API bài."""
    r = he[nguoi].put(f"/api/rate/bai/{m['bai_ma']}", json={"muc": [{"item_code": m["item_code"], "diem": diem, "thoi_gian_cham_giay": giay}]}, headers=GOC)
    assert r.status_code == 200
    return r


def cham_ca_bai(he, nguoi, bai_ma, giay_moi_muc=20):
    for m in muc_cua(he["db"]):
        if m["bai_ma"] == bai_ma:
            cham_muc(he, nguoi, m, {"nhom": "A"} if m["game"] == 1 else {"them_y_moi": 3, "khac_goc": 3, "kha_thi": 3}, giay_moi_muc)


def test_trang_chu_dem_dung_theo_bai(he):
    d = he["r1"].get("/api/rate/home").json()
    assert (d["tong"], d["xong"], d["dang_do"], d["chua"], d["tiep_ma"]) == (2, 0, 0, 2, "B-0001") and d["co_dot"] is True and d["ten"] == "cham1"
    cham_ca_bai(he, "r1", "B-0001")
    cham_muc(he, "r1", muc_cua(he["db"])[5], {"nhom": "A"})                          # bài 2 mới chấm một mục: đang dở
    d = he["r1"].get("/api/rate/home").json()
    assert (d["xong"], d["dang_do"], d["chua"], d["tiep_ma"]) == (1, 1, 0, "B-0002")   # "Tiếp tục chấm" quay lại bài đang dở
    assert [x["name"] for x in d["dot"]] == ["dot1"]


def test_thoi_gian_trung_binh_moi_bai_va_uoc_tinh_con_lai(he):
    d = he["r1"].get("/api/rate/home").json()
    assert d["tb_giay"] is None and d["con_lai_giay"] is None                         # chưa chấm xong bài nào: không bịa số
    cham_ca_bai(he, "r1", "B-0001", giay_moi_muc=20)                                  # 5 mục x 20 giây = 100 giây cho bài này
    d = he["r1"].get("/api/rate/home").json()
    assert d["tb_giay"] == 100 and d["con_lai_giay"] == 100                           # còn 1 bài x 100 giây


def test_trang_chu_chi_cua_nguoi_goi_va_khong_ro_ri(he):
    cham_ca_bai(he, "r1", "B-0001")
    cham_muc(he, "r2", muc_cua(he["db"])[0], {"nhom": "E"}, 999)
    r1, r2 = he["r1"].get("/api/rate/home"), he["r2"].get("/api/rate/home")
    assert r1.json()["xong"] == 1 and r2.json()["xong"] == 0 and r2.json()["dang_do"] == 1 and r2.json()["tb_giay"] is None   # mỗi người một số
    for r in (r1, r2):
        assert set(r.json()) == {"ten", "tong", "xong", "dang_do", "chua", "tb_giay", "con_lai_giay", "tiep_ma", "dot", "co_dot", "da_xem_huong_dan", "theo_ngay", "hom_nay", "phan1", "phan2"}
        for cam in TU_CAM:
            assert cam not in r.text.lower(), cam
    assert "cham2" not in r1.text and "cham1" not in r2.text and "them_y_moi" not in r1.text and '"nhom"' not in r1.text   # không trả điểm đã cho


def test_nguoi_cham_moi_va_dot_giao_rieng(he):
    vao(he["db"], "cham3", "rater", "10.0.0.9")
    c = TestClient(main.app, client=("10.0.0.9", 5))
    c.post("/api/auth/login", json={"username": "cham3", "password": MK}, headers=GOC)
    h = c.get("/api/rate/home").json()
    assert (h["xong"], h["tong"]) == (0, 2) and h["da_xem_huong_dan"] is False
    he["db"]["rating_batches"].update_one({"name": "dot1"}, {"$set": {"raters": ["cham1"]}})      # đợt giao riêng cho người khác
    h = c.get("/api/rate/home").json()
    assert h["dot"] == [] and h["co_dot"] is False and h["tong"] == 0 and h["tiep_ma"] is None


def test_phan_quyen_trang_chu_va_huong_dan(he):
    for duong in ("/api/rate/home", "/api/rate/rater-guide"):
        assert he["viewer"].get(duong).status_code == 403
        assert he["r1"].get(duong).status_code == 200 and he["admin"].get(duong).status_code == 200
        assert TestClient(main.app).get(duong).status_code == 401
    assert he["viewer"].post("/api/rate/guide-seen", json={}, headers=GOC).status_code == 403
    assert he["admin"].get("/api/rate/home").json()["dot"] == []                              # admin chỉ thấy dữ liệu của chính mình (không được giao đợt)
    assert he["admin"].get("/api/rate/home").json()["tong"] == 0
    assert he["r1"].post("/api/rate/guide-seen", json={}, headers={"Origin": "http://khac.example"}).status_code == 403   # sai Origin bị chặn


def test_da_xem_huong_dan_luu_theo_tai_khoan(he):
    assert he["r1"].get("/api/rate/home").json()["da_xem_huong_dan"] is False
    assert he["r1"].post("/api/rate/guide-seen", json={}, headers=GOC).json() == {"ok": True}
    lan_dau = he["db"]["users"].find_one({"username": "cham1"})["rater_guide_seen_at"]
    assert he["r1"].post("/api/rate/guide-seen", json={}, headers=GOC).status_code == 200      # gọi lại không lỗi
    assert he["r1"].get("/api/rate/home").json()["da_xem_huong_dan"] is True
    assert he["r2"].get("/api/rate/home").json()["da_xem_huong_dan"] is False                 # tài khoản khác không bị ảnh hưởng
    assert he["db"]["users"].find_one({"username": "cham1"})["rater_guide_seen_at"] == lan_dau   # giờ lần đầu giữ nguyên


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
    ten_nhom = {n["ten"] for n in rating_content.huong_dan()["game1"]["nhom"]}   # tên nhóm được nhắc trong câu ví dụ "Chọn C (Đồ dùng gia đình)"
    for chu in chu_cua_bang():
        assert chu not in cac_chuoi, f"rater_guide.json chép lại chữ của rating_guide.json: {chu}"   # không chuỗi nào trùng hệt một ô của bảng
        assert len(chu) < 15 or chu in ten_nhom or chu not in van_ban_hd, f"rater_guide.json chép lại cụm dài của bảng: {chu}"
    khoi = [k for s in hd["slides"] for k in s["khoi"]]
    assert [k["loai"] for k in khoi].count("bang_nhom") == 1 and [k["loai"] for k in khoi].count("bang_moc") == 1
    assert all(set(k) == {"loai"} for k in khoi if k["loai"].startswith("bang_"))              # chỉ là chỗ đặt bảng, không có nội dung bảng


def test_api_huong_dan_tra_chu_va_bang_tu_rating_guide(he):
    d = he["r1"].get("/api/rate/rater-guide").json()
    assert [s["tieu_de"] for s in d["huong_dan"]["slides"]][:3] == ["Chào bạn, cảm ơn bạn đã giúp SparkMind", "Bạn chấm theo từng bài", "Quy tắc chung"]
    assert len(d["huong_dan"]["slides"]) == 10 and "_ghi_chu" not in json.dumps(d)
    assert d["bang"]["game1"]["nhom"] == rating_content.huong_dan()["game1"]["nhom"]
    assert d["bang"]["game3"]["tieu_chi"] == rating_content.huong_dan()["game3"]["tieu_chi"]


def test_slide_dung_chu_da_chot():
    hd = rating_content.huong_dan_nguoi_cham()
    assert [s["tieu_de"] for s in hd["slides"]] == ["Chào bạn, cảm ơn bạn đã giúp SparkMind", "Bạn chấm theo từng bài", "Quy tắc chung", "Phần 1: xếp công dụng vào nhóm",
                                                    "Phần 1: chọn nhóm thế nào", "Phần 2: chấm điểm ý tưởng", "Bảng mốc điểm", "Ví dụ minh họa (không phải bài thật)",
                                                    "Cách dùng trang chấm", "Bảo mật và đạo đức"]
    van_ban = "\n".join(chuoi_cua(hd))
    for cau in ["Nghỉ ngắn sau vài bài để điểm không bị lệch do mệt.", "Chấm từng ý độc lập: đừng để một ý hay làm bạn cho điểm cao các ý còn lại của cùng bài.", "Thêm góc cho mượn sạc laptop vào buổi tối.", "Khả thi có mô tả riêng cho từng mức.",
                "Không cần biết trước về AI hay thống kê, chỉ cần đọc kỹ và chấm theo mô tả.", "Đây chỉ là ví dụ để hiểu cách dùng ba tiêu chí độc lập"]:
        assert cau in van_ban
    vd = next(k for s in hd["slides"] for k in s["khoi"] if k["loai"] == "vi_du")
    assert [y["goi_y"] for y in vd["y_tuong"]] == [[1, 1, 3], [2, 4, 3], [4, 2, 4]]
    assert not any(re.search(r"\d+\s*giờ|\d+\s*phút", c) for c in chuoi_cua(hd["thoi_gian"]))   # không viết cứng số giờ


def test_mo_ta_x_trich_dung_chu_tren_de_bai():
    """Chữ công dụng trong mô tả X (người chấm và AI đọc) phải đúng chữ màn hình game 1 đang hiển thị."""
    g1 = json.loads((GOC_REPO / "content/games/game1.json").read_text(encoding="utf-8"))
    mo_ta = rating_content.huong_dan()["game1"]["khong_cham_duoc"]["mo_ta"]
    slide = "\n".join(chuoi_cua(rating_content.huong_dan_nguoi_cham()))
    for dv in g1["do_vat"]:
        assert f'"{dv["cach_dung_thuong"]}"' in mo_ta and f'"{dv["cach_dung_thuong"]}"' in slide


def test_vi_du_khong_trung_tinh_huong_game3():
    """Ví dụ trong hướng dẫn chấm và quy ước AI không được dùng lại hai tình huống thật của game 3."""
    from sparkmind import ai_prompt
    chu = ai_prompt.dung_system("g1") + ai_prompt.dung_system("g3") + "\n".join(chuoi_cua(rating_content.huong_dan_nguoi_cham()))
    for tu in ("rác thải", "căng tin", "nhựa trên cả nước", "làm quen", "năm nhất", "ngày hội", "giao lưu"):
        assert tu not in chu.lower(), tu


# ---------- Giao diện ----------

def test_chu_giao_dien_theo_bai_nam_trong_content_va_menu_dung_nam_muc():
    ui = json.loads((GOC_REPO / "content/admin_ui.json").read_text(encoding="utf-8"))
    cb = ui["cham_bai"]
    assert cb["bai_so"] == "Bài {i} / {tong}" and [cb[k] for k in ("bai_truoc", "luu", "luu_tiep", "bang_moc")] == ["Bài trước", "Lưu", "Lưu và bài tiếp theo", "Bảng mốc"]
    assert ui["rate_list"]["loc"] == {"tat_ca": "Tất cả", "chua": "Chưa chấm", "dang_do": "Đang dở", "xong": "Xong"}
    assert ui["rate_list"]["cot"]["ma"] == "Mã bài" and ui["rate_home"]["tiep_tuc"] == "Tiếp tục chấm" and ui["rate_home"]["con_lai"] == "Ước tính còn lại"
    for js in (GOC_REPO / "web/admin/js").glob("*.js"):
        van_ban = js.read_text(encoding="utf-8")
        assert "muc_so" not in van_ban and not re.search(r"Mục\s*\{?i\}?\s*/", van_ban), js.name
    dh = ui["dieu_huong"]
    assert [dh[k] for k in ("trang_chu", "cham_bai", "huong_dan", "doi_mat_khau", "dang_xuat")] == ["Trang chủ", "Chấm bài", "Hướng dẫn", "Đổi mật khẩu", "Đăng xuất"]
    app = (GOC_REPO / "web/admin/js/app.js").read_text(encoding="utf-8")
    assert all(f'duong: "{d}"' in app for d in ("/rate-home", "/rate", "/rate-guide", "/password"))   # mục menu của người chấm


def test_js_khong_viet_cung_chu_cua_bang_nhom_va_bang_moc():
    js = "\n".join(p.read_text(encoding="utf-8") for p in (GOC_REPO / "web/admin/js").glob("*.js"))
    for c in chu_cua_bang():
        assert c not in js, f"JS viết cứng chữ của bảng: {c}"
    trang = (GOC_REPO / "web/admin/js/page-rate.js").read_text(encoding="utf-8") + (GOC_REPO / "web/admin/js/rate-muc.js").read_text(encoding="utf-8")
    assert "huongDan.game1" in trang and "huongDan.game3" in trang and "khung-huong-dan" not in trang   # ngăn kéo và ô chấm lấy từ rating_guide.json


def test_trang_khung_nap_du_script_va_route_moi_nam_trong_quet_quyen(he):
    from test_admin_auth import duyet_route, route_thieu_kiem_quyen
    trang = he["admin"].get("/admin/").text
    for f in ("rate-bai.js", "rate-do-gio.js", "rate-bang.js", "rate-slide.js", "rate-chu-de.js", "rate-home-bieu-do.js", "rate-so-do.js", "rate-noi-dung-hd.js", "rate-ngan-keo.js", "rate-nut-chon.js", "rate-muc.js", "page-rate-guide.js", "page-rate-home.js", "page-rate-list.js", "page-rate.js"):
        assert f"js/{f}" in trang
    cac = {d for d, r, _ in duyet_route(main.app.routes)}
    assert {"/api/rate/home", "/api/rate/rater-guide", "/api/rate/guide-seen", "/api/rate/bai", "/api/rate/bai/{bai_ma}"} <= cac
    assert not (GOC_REPO / "web/admin/js/rate-phan.js").exists()
    assert route_thieu_kiem_quyen(main.app) == []


@pytest.mark.skipif(shutil.which("node") is None, reason="không có node")
def test_slide_va_phan_cham_chay_tren_dom_gia():
    """Logic phần chấm (lọc, đếm, điều hướng trong phần) và bộ slide (Trước/Sau, phím, chấm tròn, vuốt, Bỏ qua) trên DOM giả."""
    lenh = [shutil.which("node"), str(Path(__file__).with_name("rater_ui_dom_test.js")), str(GOC_REPO / "web/admin"), str(GOC_REPO / "content/admin_ui.json"),
            str(GOC_REPO / "content/rater_guide.json"), str(GOC_REPO / "content/rating_guide.json")]
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="không có node")
def test_trang_chu_day_du_khi_rong_va_khung_app_tren_dom_gia():
    """Trang chủ luôn đủ thẻ và biểu đồ khi dữ liệu rỗng; rater mở trang gốc vào Trang chủ; thanh trên không còn Đăng xuất/Đổi mật khẩu, thanh bên có."""
    lenh = [shutil.which("node"), str(Path(__file__).with_name("rater_home_dom_test.js")), str(GOC_REPO / "web/admin"), str(GOC_REPO / "content/admin_ui.json")]
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def test_thong_ke_trang_chu_theo_ngay_va_hai_phan(he):
    """Số bài chấm xong theo ngày (7 ngày), hôm nay, tiến độ Phần 1/Phần 2: chỉ của người gọi, bài xong mới tính."""
    d = he["r1"].get("/api/rate/home").json()
    assert len(d["theo_ngay"]) == 7 and all(x["n"] == 0 for x in d["theo_ngay"]) and d["hom_nay"] == 0
    assert d["phan1"] == {"xong": 0, "tong": 6} and d["phan2"] == {"xong": 0, "tong": 4}
    cham_ca_bai(he, "r1", "B-0001")
    cham_muc(he, "r1", muc_cua(he["db"])[5], {"nhom": "A"})                          # bài 2 mới dở: không tính vào số bài xong
    d = he["r1"].get("/api/rate/home").json()
    assert d["hom_nay"] == 1 and d["theo_ngay"][-1]["n"] == 1 and sum(x["n"] for x in d["theo_ngay"]) == 1
    assert d["phan1"] == {"xong": 4, "tong": 6} and d["phan2"] == {"xong": 2, "tong": 4}
    d2 = he["r2"].get("/api/rate/home").json()
    assert d2["hom_nay"] == 0 and d2["phan1"]["xong"] == 0
    assert he["admin"].get("/api/rate/home").json()["theo_ngay"] == []               # admin xem thử: không có bài
