"""Kiểm tra trang admin "Mã tham gia": nút mắt xem câu trả lời của mã (chỉ admin, riêng tư, có audit) và bộ lọc "Đang bị đánh cờ".
Dùng DB giả (mongomock); không chạm MongoDB thật. Dùng lại fixture của test_admin_data.py."""
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from test_admin_data import EMAIL, GOC, admin, db, nap_nguoi, vao, viewer  # noqa: E402,F401  (fixture dùng lại)
from server import main  # noqa: E402
from sparkmind import flags  # noqa: E402
from sparkmind.thoi_gian import utc_now  # noqa: E402

SDT = "0912345678"
EMAIL_TRONG_VAN_BAN = "ban.be.cua.em@gmail.com"
TRUONG_CAM = ("participant_id", "email", "ip_hash", "ip", "user_agent", "session_token", "school_name", "school_id", "guardian_consent", "grade", "gender")


def nap_day_du(db, label="that", cac_co=None):
    """Một người đã làm đủ form B, C1–C5, game 1–3 (có email và số điện thoại lẫn trong văn bản tự do)."""
    pid = nap_nguoi(db, label)
    db["participants"].update_one({"_id": pid}, {"$set": {"flags": cac_co or [], "flag_count": flags.dem_co(cac_co or []), "completed_at": utc_now()}})
    db["behavior_answers"].insert_one({"participant_id": pid, "data_label": label, "a4": "2", "b1": "1,3", "b1_other": f"gửi mail {EMAIL_TRONG_VAN_BAN}", "b2_frequency": "3",
                                       "b4_1": 5, "b4_2": 4, "b4_7": 2, "b5_duration": "2", "b7_after_answer": "1", "duration_sec": 91, "thoi_gian_cau": {"tong_ms": 9}})
    db["self_assessment"].insert_one({"participant_id": pid, "data_label": label, "c1": 4, "c2": 3, "c3": 5, "c4": 2, "c5": 4, "c6": f"gọi em {SDT}", "creativity_score": 3.6})
    db["game_responses"].insert_many([
        {"participant_id": pid, "game": 1, "prompt_id": "g1_gach", "data_label": label, "submitted_at": utc_now(), "duration_sec": 60, "answer": {"ideas": ["làm bàn", f"gửi {EMAIL_TRONG_VAN_BAN}"], "n_ideas": 2}},
        {"participant_id": pid, "game": 2, "prompt_id": "game2", "data_label": label, "submitted_at": utc_now(), "duration_sec": 30, "answer": {"selected_ids": ["a", "b"], "score": 4, "n_correct": 4, "n_wrong": 1}},
        {"participant_id": pid, "game": 3, "prompt_id": "game3", "data_label": label, "submitted_at": utc_now(), "duration_sec": 200, "paste_count": 1, "answer": {"tinh_huong": [
            {"tinh_huong_id": "g3_t1", "noi_dung": f"ý một, liên hệ {SDT}", "so_tu": 5, "so_lan_dan": 0, "so_lan_roi_tab": 1, "thoi_gian_lam": 40, "nop_luc": "x"},
            {"tinh_huong_id": "g3_t2", "noi_dung": "ý hai", "so_tu": 2, "so_lan_dan": 1, "so_lan_roi_tab": 0, "thoi_gian_lam": 30}]}}])
    return pid, db["participants"].find_one({"_id": pid})["code_id"]


# ---------- Quyền ----------

def test_chua_dang_nhap_bi_tu_choi_va_khong_ghi_audit(db):
    _, ma = nap_day_du(db)
    r = TestClient(main.app).get(f"/api/admin/codes/{ma}/answers")
    assert r.status_code == 401 and db["audit_log"].count_documents({"action": "code_answers_view"}) == 0


def test_viewer_va_nguoi_cham_bi_cam(db, viewer):
    _, ma = nap_day_du(db)
    nguoi_cham = vao(db, "rater", "10.0.0.9")
    assert viewer.get(f"/api/admin/codes/{ma}/answers").status_code == 403
    assert nguoi_cham.get(f"/api/admin/codes/{ma}/answers").status_code == 403
    assert db["audit_log"].count_documents({"action": "code_answers_view"}) == 0


def test_ma_khong_co_tra_404_va_khong_ghi_audit(db, admin):
    r = admin.get("/api/admin/codes/64b7f0f0f0f0f0f0f0f0f0f0/answers")
    assert r.status_code == 404 and db["audit_log"].count_documents({"action": "code_answers_view"}) == 0


# ---------- Nội dung và riêng tư ----------

def test_xem_du_cau_tra_loi_nhan_va_co(db, admin):
    cac_co = ["lam_qua_nhanh:game1", "bi_gian_doan:form_b"]
    _, ma = nap_day_du(db, label="pilot", cac_co=cac_co)
    d = admin.get(f"/api/admin/codes/{ma}/answers").json()
    code = db["access_codes"].find_one({"_id": ma})["code"]
    assert d["ma"] == code and d["nhan"] == "pilot" and d["da_dung"] and d["hoan_thanh"]
    assert d["co"] == cac_co and d["so_co"] == 1                                  # bi_gian_doan chỉ tham khảo, không tính vào số cờ
    b = {f["khoa"]: f["gia_tri"] for f in d["form_b"]}
    assert b["b4_1"] == 5 and b["a4"] == "2" and b["duration_sec"] == 91
    c = {f["khoa"]: f["gia_tri"] for f in d["tu_danh_gia"]}
    assert [c[f"c{i}"] for i in range(1, 6)] == [4, 3, 5, 2, 4]
    assert d["game1"]["tra_loi"]["ideas"][0] == "làm bàn" and d["game2"]["tra_loi"]["score"] == 4 and d["game2"]["da_nop"]
    assert [m["tinh_huong_id"] for m in d["game3"]["tra_loi"]["tinh_huong"]] == ["g3_t1", "g3_t2"]
    assert d["game3"]["tra_loi"]["tinh_huong"][0]["so_lan_roi_tab"] == 1


def test_khung_xem_khong_chua_truong_cam_va_che_email_sdt(db, admin):
    pid, ma = nap_day_du(db)
    r = admin.get(f"/api/admin/codes/{ma}/answers")
    chu = r.text
    assert str(pid) not in chu and EMAIL not in chu and EMAIL_TRONG_VAN_BAN not in chu and SDT not in chu
    assert "0123456789abcdef" not in chu and "Mozilla" not in chu and "TOKEN-BI-MAT" not in chu and "Trường A" not in chu
    assert "[đã ẩn]" in chu                                                       # email/SĐT trong văn bản tự do bị che bằng hàm có sẵn
    khoa = set()

    def thu(v):
        if isinstance(v, dict):
            for k, x in v.items():
                khoa.add(k)
                thu(x)
        elif isinstance(v, list):
            for x in v:
                thu(x)
    thu(r.json())
    assert not (khoa & set(TRUONG_CAM)), khoa & set(TRUONG_CAM)
    assert not any("thoi_gian_cau" == k or k == "nop_luc" for k in khoa)           # số đo thời gian thô và dấu giờ không đưa ra


def test_ma_chua_dung_khong_co_noi_dung(db, admin):
    ma = db["access_codes"].insert_one({"code": "CHUADUNG", "source": "volunteer", "is_used": False, "data_label": "thu"}).inserted_id
    d = admin.get(f"/api/admin/codes/{ma}/answers").json()
    assert d["da_dung"] is False and d["nhan"] == "thu" and d["co"] == [] and d["form_b"] is None and d["game3"] is None


def test_moi_lan_xem_ghi_audit_khong_ghi_noi_dung(db, admin):
    _, ma = nap_day_du(db)
    admin.get(f"/api/admin/codes/{ma}/answers")
    admin.get(f"/api/admin/codes/{ma}/answers")
    dong = list(db["audit_log"].find({"action": "code_answers_view"}))
    assert len(dong) == 2 and all(d["username"] == "admin1" and d["role"] == "admin" and d["doc_id"] == str(ma) and d["collection"] == "access_codes" and d["at"] for d in dong)
    ma_that = db["access_codes"].find_one({"_id": ma})["code"]
    tho = json.dumps(dong, default=str, ensure_ascii=False)
    assert ma_that not in tho and "làm bàn" not in tho and EMAIL not in tho         # chỉ ghi mã đã che, không ghi nội dung hay mã đầy đủ


# ---------- Bộ lọc cờ và cột cờ ----------

def tao_vai_nguoi(db):
    a = nap_day_du(db, cac_co=["lam_qua_nhanh:game2", "mot_dap_an:form_b"])[1]
    b = nap_day_du(db, cac_co=["bi_gian_doan:khoi_c"])[1]
    c = nap_day_du(db, cac_co=["copy_ai_goc:game3"])[1]
    d = nap_day_du(db, cac_co=[])[1]
    chua = db["access_codes"].insert_one({"code": "KHONGAI", "source": "volunteer", "is_used": False, "data_label": "that"}).inserted_id
    return {"a": a, "b": b, "c": c, "d": d, "chua": chua}


def ds(c, loc=""):
    r = c.get(f"/api/admin/data/access_codes?ex_test=false&size=100{loc}")
    assert r.status_code == 200, r.text
    return r.json()


def test_loc_tat_ca_co_bat_ky_va_tung_loai_co(db, admin):
    m = tao_vai_nguoi(db)
    tat_ca = ds(admin)
    assert tat_ca["tong"] == 5
    bat_ky = {d["_id"] for d in ds(admin, "&f.co=any")["dong"]}
    assert bat_ky == {str(m["a"]), str(m["b"]), str(m["c"])}                        # có cờ bất kỳ, kể cả cờ tham khảo (bi_gian_doan)
    assert {d["_id"] for d in ds(admin, "&f.co=lam_qua_nhanh:game2")["dong"]} == {str(m["a"])}
    assert {d["_id"] for d in ds(admin, "&f.co=copy_ai_goc:game3")["dong"]} == {str(m["c"])}
    assert ds(admin, "&f.co=mot_dap_an:khoi_c")["tong"] == 0                        # cờ hợp lệ nhưng chưa ai bị
    assert ds(admin, "&f.co=")["tong"] == 5                                         # chọn "Tất cả"
    assert admin.get("/api/admin/data/access_codes?f.co=khong_co_loai_nay").status_code == 422   # không bịa loại cờ


def test_cot_co_hien_co_cua_tung_ma_va_ket_hop_loc_khac(db, admin):
    m = tao_vai_nguoi(db)
    theo_ma = {d["_id"]: d["flags"] for d in ds(admin)["dong"]}
    assert theo_ma[str(m["a"])] == ["lam_qua_nhanh:game2", "mot_dap_an:form_b"] and theo_ma[str(m["d"])] == [] and theo_ma[str(m["chua"])] == []
    assert ds(admin, "&f.co=any&f.is_used=true")["tong"] == 3
    assert ds(admin, "&f.co=any&f.is_used=false")["tong"] == 0
    assert ds(admin, "&f.co=any&size=2&page=2")["dong"][0]["flags"]                 # phân trang vẫn đúng với bộ lọc cờ


def test_loai_co_trong_bo_loc_lay_tu_flags_khong_tu_bia(admin):
    meta = next(b for b in admin.get("/api/admin/data").json()["bang"] if b["khoa"] == "access_codes")
    loc_co = next(f for f in meta["loc"] if f["khoa"] == "co")
    assert loc_co["lua_chon"] == ["any", "none"] + flags.tat_ca_co_co_the() and "lam_qua_nhanh:game2" in loc_co["lua_chon"]
    assert any(c["khoa"] == "flags" for c in meta["cot"])


def test_nut_mat_chi_admin_viewer_van_loc_duoc_nhung_khong_co_nut(db, admin, viewer):
    m = tao_vai_nguoi(db)
    meta = lambda c: next(b for b in c.get("/api/admin/data").json()["bang"] if b["khoa"] == "access_codes")   # noqa: E731
    assert meta(admin)["co_xem_tra_loi"] is True and meta(viewer)["co_xem_tra_loi"] is False
    assert {d["_id"] for d in ds(viewer, "&f.co=any")["dong"]} == {str(m["a"]), str(m["b"]), str(m["c"])}
    assert all(next(b for b in c.get("/api/admin/data").json()["bang"] if b["khoa"] == "participants").get("co_xem_tra_loi") is False for c in (admin, viewer))


def test_xuat_csv_co_cot_co_va_van_khong_co_email(db, admin):
    tao_vai_nguoi(db)
    r = admin.get("/api/admin/data/access_codes/export.csv?ex_test=false&f.co=any")
    assert r.status_code == 200 and "lam_qua_nhanh:game2" in r.text and len(r.text.strip().splitlines()) == 4 and EMAIL not in r.text


# ---------- Giao diện ----------

def test_giao_dien_khong_dung_innerhtml_va_co_chu_trong_content():
    goc = Path(__file__).resolve().parents[1]
    js = (goc / "web/admin/js/modal-tra-loi-ma.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js.replace("không innerHTML", "") and "/api/admin/codes/" in js
    ui = json.loads((goc / "content/admin_ui.json").read_text(encoding="utf-8"))
    assert {"nut_xem", "tieu_de", "rieng_tu", "form_b", "game1", "game2", "game3", "game2_truong"} <= set(ui["xem_ma"]) and ui["du_lieu"]["loc_co"]["any"]
    assert "modal-tra-loi-ma.js" in (goc / "web/admin/index.html").read_text(encoding="utf-8")


def test_khung_xem_chay_tren_dom_gia_voi_json_that_cua_server(db, admin, tmp_path):
    """Chạy khung xem bằng node với đúng JSON server trả; kiểm tra không hiện các chuỗi bị cấm."""
    import shutil
    import subprocess
    pid, ma = nap_day_du(db, cac_co=["lam_qua_nhanh:game1"])
    tep = tmp_path / "tra_loi.json"
    tep.write_text(admin.get(f"/api/admin/codes/{ma}/answers").text, encoding="utf-8")
    goc = Path(__file__).resolve().parents[1]
    cam = "|".join([str(pid), EMAIL, EMAIL_TRONG_VAN_BAN, SDT, "participant_id", "ip_hash", "session_token", "Mozilla"])
    lenh = [shutil.which("node"), str(Path(__file__).with_name("modal_tra_loi_ma_dom_test.js")), str(goc / "web/admin"), str(goc / "content/admin_ui.json"), str(tep), cam]
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def test_loc_co_tat_ca_bao_gom_ca_khong_bi_danh_va_option_khong_bi_danh(db, admin):
    m = tao_vai_nguoi(db)
    tat_ca = {d["_id"] for d in ds(admin, "&f.co=")["dong"]}
    bat_ky = {d["_id"] for d in ds(admin, "&f.co=any")["dong"]}
    khong = {d["_id"] for d in ds(admin, "&f.co=none")["dong"]}
    assert khong == {str(m["d"]), str(m["chua"])}                       # người không có cờ + mã chưa ai dùng
    assert bat_ky | khong == tat_ca and not (bat_ky & khong) and len(tat_ca) == 5   # "Tất cả" = có cờ + không có cờ
    assert ds(admin, "&f.co=none&f.is_used=true")["tong"] == 1          # kết hợp bộ lọc khác
    cfg = admin.get("/api/admin/data").json()
    loc_co = next(x for b in cfg["bang"] if b["khoa"] == "access_codes" for x in b["loc"] if x["khoa"] == "co")
    assert loc_co["lua_chon"][:2] == ["any", "none"]


def test_loc_ngay_tao_va_ngay_dung(db, admin):
    from datetime import datetime
    mocs = {"cu": datetime(2026, 11, 20, 5), "giua": datetime(2026, 12, 1, 23, 59), "moi": datetime(2026, 12, 2, 0, 0, 1)}
    for ten, t in mocs.items():
        db["access_codes"].insert_one({"code": ten.upper() * 2, "source": "volunteer", "is_used": ten != "cu", "data_label": "that", "created_at": t, "used_at": t if ten != "cu" else None})
    db["access_codes"].insert_one({"code": "KHONGNGAY", "source": "volunteer", "is_used": False, "data_label": "that"})   # bản ghi cũ không có created_at
    ma = lambda loc: {d["code"] for d in ds(admin, loc)["dong"]}  # noqa: E731
    assert ma("&f.created_at_tu=2026-12-01&f.created_at_den=2026-12-01") == {"GIUAGIUA"}          # cả ngày 1/12 (đến ngày: gồm luôn ngày đó)
    assert ma("&f.created_at_tu=2026-12-01") == {"GIUAGIUA", "MOIMOI"}
    assert ma("&f.created_at_den=2026-11-30") == {"CUCU"}
    assert ma("&f.created_at_tu=2026-11-20&f.created_at_den=2026-12-02") == {"CUCU", "GIUAGIUA", "MOIMOI"}
    assert ma("&f.used_at_tu=2026-12-02") == {"MOIMOI"}
    assert ma("&f.created_at_tu=2026-12-01T17:00:00.000Z&f.created_at_den=2026-12-02T17:00:00.000Z") == {"GIUAGIUA", "MOIMOI"}   # mốc giờ từ trình duyệt (ngày 2/12 giờ VN = từ 17:00 UTC hôm trước)
    assert ma("&f.created_at_tu=") >= {"CUCU", "KHONGNGAY"}                                         # để trống = không lọc
    for xau in ("&f.created_at_tu=hom-qua", "&f.created_at_den=2026-13-45"):
        assert admin.get(f"/api/admin/data/access_codes?{xau[1:]}").status_code == 422
    assert admin.get("/api/admin/data/access_codes?f.code_tu=2026-12-01").status_code == 422    # chỉ trường khai báo kiểu ngày mới lọc được


def test_loc_ngay_co_trong_cau_hinh_bang_ma_va_khong_o_bang_khac(db, admin):
    cfg = admin.get("/api/admin/data").json()
    loc = {b["khoa"]: [(x["khoa"], x["kieu"]) for x in b["loc"]] for b in cfg["bang"]}
    assert ("created_at", "ngay") in loc["access_codes"] and ("used_at", "ngay") in loc["access_codes"]
    assert all(k != "ngay" for t, ds_ in loc.items() if t != "access_codes" for _, k in ds_)
