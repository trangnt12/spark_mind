"""Danh sách thứ tự theo seed, thay người rút dữ liệu, không cấp lại mã, xóa người kèm điểm AI, đợt cũ không bị ảnh hưởng.
Dùng DB giả (mongomock); không chạm MongoDB thật."""
import sys
from pathlib import Path

import pytest
from bson import ObjectId

from test_rating import db, nguoi_choi, rut  # noqa: F401  (db là fixture dùng chung)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import replace_withdrawn as script  # noqa: E402
from sparkmind import admin_crud, admin_registry, du_lieu_thu, rating_batch_admin, rating_replace, rating_sample  # noqa: E402
from sparkmind.research_store import LoiNghiepVu  # noqa: E402

QT = {"_id": 1, "username": "admin", "role": "admin"}


def them_nguoi(d, so, nhan="that"):
    return [nguoi_choi(d, nhan) for _ in range(so)]


def rut_that(d, n=3, ten="mau", seed=7, **kw):
    return rut(d, nhan="that", ten_dot=ten, n_nguoi=n, seed=seed, **kw)


def dot(d, ten="mau"):
    return d["rating_batches"].find_one({"name": ten})


def muc(d, ten="mau"):
    return list(d["rating_items"].find({"rating_batch": ten}).sort("thu_tu", 1))


def nguoi_theo_bai(d, ten="mau"):
    """participant_id theo thứ tự bài."""
    return list(dict.fromkeys(m["participant_id"] for m in sorted(muc(d, ten), key=lambda m: m["thu_tu_bai"])))


def xoa_nguoi(d, pid):
    """Xóa đúng như nút xóa ở trang quản trị."""
    return admin_crud.xoa(d, "participants", admin_registry.BANG["participants"], QT, str(pid), str(pid))


def cham_ai(d, ten="mau"):
    d["ai_scores"].insert_many([{"item_code": m["item_code"], "model": "m", "prompt_version": "v0", "status": "ok"} for m in muc(d, ten)])


# ---------- Danh sách thứ tự ----------

def test_luu_danh_sach_day_du_va_dung_lai_duoc_theo_seed(db):  # noqa: F811
    them_nguoi(db, 8)
    rut_that(db)
    ung_vien = rating_sample._ung_vien_rut(db, "that", True)[0]
    luu = dot(db)
    assert len(luu["thu_tu_rut"]) == 8 and (luu["seed"], luu["vi_tri"]) == (7, 3)
    assert rating_sample.thu_tu_theo_seed(ung_vien, 7) == luu["thu_tu_rut"] == rating_sample.thu_tu_theo_seed(ung_vien[::-1], 7)
    assert rating_sample.thu_tu_theo_seed(ung_vien, 8) != luu["thu_tu_rut"]
    assert nguoi_theo_bai(db) == luu["thu_tu_rut"][:3] == luu["trong_mau"]


def test_rut_nhieu_hay_it_deu_la_phan_dau_cua_cung_danh_sach(db):  # noqa: F811
    them_nguoi(db, 8)
    rut_that(db, n=2, ten="a", toi_da_y1=2)
    rut_that(db, n=6, ten="b", toi_da_y1=2)
    assert dot(db, "a")["thu_tu_rut"] == dot(db, "b")["thu_tu_rut"] and nguoi_theo_bai(db, "b")[:2] == nguoi_theo_bai(db, "a")
    y = lambda ten, p: [m["nguon_khoa"] for m in muc(db, ten) if m["participant_id"] == p]   # noqa: E731
    assert all(y("a", p) == y("b", p) for p in nguoi_theo_bai(db, "a"))        # chọn bớt ý không phụ thuộc số người rút


@pytest.mark.parametrize("n", [4, 5, 5000])
def test_mau_that_phai_chua_du_bi(db, n):  # noqa: F811
    them_nguoi(db, 4)
    xem = rut_that(db, n=n, dry_run=True)
    assert xem["du_bi"] == 0 and xem["can_du_bi"]
    with pytest.raises(LoiNghiepVu) as e:
        rut_that(db, n=n)
    assert e.value.noi_dung == "khong_con_du_bi" and dot(db) is None and not muc(db)
    assert rut_that(db, n=3)["du_bi"] == 1


# ---------- Thay người rút dữ liệu ----------

def test_thay_bang_nguoi_ke_tiep_noi_cuoi_dot_va_ghi_so_luong(db):  # noqa: F811
    them_nguoi(db, 7)
    rut_that(db)
    thu_tu = dot(db)["thu_tu_rut"]
    giu = [m["item_code"] for m in muc(db) if m["participant_id"] != thu_tu[1]]
    xoa_nguoi(db, thu_tu[1])
    kq = rating_replace.ap_dung(db, rating_replace.ke_hoach(db, "mau"))
    assert (kq["so_rut"], kq["so_thay"], kq["so_khong_thay"], len(kq["bai_moi"])) == (1, 1, 0, 1)
    assert nguoi_theo_bai(db) == [thu_tu[0], thu_tu[2], thu_tu[3]]             # người thay đứng cuối đợt
    assert [m["item_code"] for m in muc(db)][:len(giu)] == giu                  # bài cũ không đổi
    sau = dot(db)
    assert sau["trong_mau"] == [thu_tu[0], thu_tu[2], thu_tu[3]] and thu_tu[1] not in sau["thu_tu_rut"] and sau["vi_tri"] == 3
    assert (sau["so_da_thay"], sau["so_khong_thay"], len(sau["thay_the"])) == (1, 0, 1)
    log = db["audit_log"].find_one({"action": "rating_replace_withdrawn"})
    assert log["detail"]["so_thay"] == 1 and str(thu_tu[1]) not in str(log) and str(thu_tu[3]) not in str(log)
    assert not rating_replace.ke_hoach(db, "mau")["rut"]                        # chạy lại: không còn gì để thay


def test_nguoi_nop_sau_luc_rut_khong_duoc_dung_va_het_du_bi_thi_dem(db):  # noqa: F811
    them_nguoi(db, 4)
    rut_that(db)
    thu_tu = dot(db)["thu_tu_rut"]
    muon = set(them_nguoi(db, 3))                                               # nộp bài SAU lúc rút
    for p in thu_tu[:2]:
        xoa_nguoi(db, p)
    kq = rating_replace.ap_dung(db, rating_replace.ke_hoach(db, "mau"))
    assert (kq["so_rut"], kq["so_thay"], kq["so_khong_thay"]) == (2, 1, 1)
    assert not muon & set(nguoi_theo_bai(db)) and nguoi_theo_bai(db) == [thu_tu[2], thu_tu[3]]
    assert (dot(db)["so_da_thay"], dot(db)["so_khong_thay"]) == (1, 1)


def test_bo_qua_du_bi_da_xoa_hoac_khong_con_dieu_kien(db):  # noqa: F811
    them_nguoi(db, 7)
    rut_that(db)
    thu_tu = dot(db)["thu_tu_rut"]
    xoa_nguoi(db, thu_tu[3])                                                    # dự bị đầu tiên cũng rút
    db["participants"].update_one({"_id": thu_tu[4]}, {"$set": {"consent_version": "v1"}})   # AI không được chấm
    assert not rating_replace.ke_hoach(db, "mau")["rut"]                        # người dự bị rút thì chưa phải thay ai
    xoa_nguoi(db, thu_tu[0])
    rating_replace.ap_dung(db, rating_replace.ke_hoach(db, "mau"))
    assert nguoi_theo_bai(db)[-1] == thu_tu[5] and dot(db)["trong_mau"][-1] == thu_tu[5]
    xoa_nguoi(db, thu_tu[1])
    rating_replace.ap_dung(db, rating_replace.ke_hoach(db, "mau"))
    assert nguoi_theo_bai(db)[-1] == thu_tu[6] and dot(db)["so_da_thay"] == 2


def test_dot_khoa_hoac_khong_co_thi_khong_thay(db):  # noqa: F811
    them_nguoi(db, 4)
    rut_that(db)
    db["rating_batches"].update_one({"name": "mau"}, {"$set": {"locked": True}})
    for ten, ma in (("mau", "dot_da_khoa"), ("khong_co", "dot_khong_co")):
        with pytest.raises(LoiNghiepVu) as e:
            rating_replace.ke_hoach(db, ten)
        assert e.value.noi_dung == ma


def test_script_mac_dinh_khong_ghi_va_apply_can_sao_luu_va_xac_nhan(db, monkeypatch, capsys):  # noqa: F811
    them_nguoi(db, 5)
    rut_that(db)
    pid = dot(db)["thu_tu_rut"][0]
    xoa_nguoi(db, pid)
    monkeypatch.setattr(script, "lay_db", lambda: db)
    anh = lambda: (list(db["rating_batches"].find()), muc(db), db["audit_log"].count_documents({}))   # noqa: E731
    truoc = anh()
    script.main(["--batch", "mau"])
    ra = capsys.readouterr().out
    assert anh() == truoc and "DRY-RUN" in ra and "Sẽ thay: 1" in ra and str(pid) not in ra and "vidu" not in ra and "@" not in ra
    for sao_luu, tra_loi in ((None, rating_replace.CAU_XAC_NHAN), ("co", "sai")):
        monkeypatch.setattr(script.rp, "ban_sao_luu_gan_day", lambda d, s=sao_luu: s)
        monkeypatch.setattr("builtins.input", lambda _, t=tra_loi: t)
        with pytest.raises(SystemExit):
            script.main(["--batch", "mau", "--apply"])
        assert anh() == truoc
    monkeypatch.setattr("builtins.input", lambda _: rating_replace.CAU_XAC_NHAN)
    script.main(["--batch", "mau", "--apply"])
    assert "thay 1" in capsys.readouterr().out and len(nguoi_theo_bai(db)) == 3


def test_tim_id_theo_ma_tham_gia_chi_doc(db, monkeypatch, capsys):  # noqa: F811
    them_nguoi(db, 3)
    rut_that(db, n=2)
    pid = nguoi_theo_bai(db)[0]
    ma = ObjectId()
    db["access_codes"].insert_one({"_id": ma, "code": "ABCD2345"})
    db["participants"].update_one({"_id": pid}, {"$set": {"code_id": ma}})
    monkeypatch.setattr(script, "lay_db", lambda: db)
    truoc = (muc(db), dot(db))
    script.main(["--find-code", "abcd-2345"])
    ra = capsys.readouterr().out
    assert str(pid) in ra and "mau" in ra and "ABCD2345" not in ra and "@" not in ra and (muc(db), dot(db)) == truoc
    with pytest.raises(SystemExit):
        script.main(["--find-code", "KHONGCO1"])


# ---------- Không cấp lại mã, xóa kèm điểm AI ----------

def so_cua(ds, truong):
    return {m[truong] for m in ds}


def test_khong_cap_lai_ma_khi_nguoi_giu_ma_lon_nhat_bi_xoa(db):  # noqa: F811
    them_nguoi(db, 5)
    rut_that(db)
    cu = muc(db)
    xoa_nguoi(db, nguoi_theo_bai(db)[-1])                                       # người giữ mã và thứ tự lớn nhất
    rating_replace.ap_dung(db, rating_replace.ke_hoach(db, "mau"))
    moi = [m for m in muc(db) if m["item_code"] not in so_cua(cu, "item_code")]
    assert len(moi) == 5
    for truong in ("item_code", "bai_ma", "thu_tu_bai", "thu_tu"):
        assert not so_cua(moi, truong) & so_cua(cu, truong), truong


def test_khong_cap_lai_ma_cua_dot_cu_chua_co_bo_dem(db):  # noqa: F811
    """Đợt ghi trước khi có rating_counters: xóa người giữ mã lớn nhất rồi rút đợt mới vẫn không trùng mã."""
    them_nguoi(db, 3, "pilot")
    rut(db, nhan="pilot", ten_dot="cu", n_nguoi=3)
    db["rating_counters"].drop()
    cu = muc(db, "cu")
    xoa_nguoi(db, nguoi_theo_bai(db, "cu")[-1])
    them_nguoi(db, 3)
    rut_that(db, n=2)
    assert not so_cua(muc(db), "item_code") & so_cua(cu, "item_code") and not so_cua(muc(db), "bai_ma") & so_cua(cu, "bai_ma")


def test_xoa_dot_roi_rut_lai_khong_cap_lai_ma(db):  # noqa: F811
    them_nguoi(db, 3, "thu")
    rut(db, ten_dot="x", n_nguoi=2)
    cu = muc(db, "x")
    db["rating_counters"].drop()
    rating_batch_admin.xoa_dot(db, "x", "x")
    rut(db, ten_dot="y", n_nguoi=2)
    assert not so_cua(muc(db, "y"), "item_code") & so_cua(cu, "item_code")


def test_xoa_nguoi_xoa_ca_diem_ai_cua_rieng_nguoi_do(db):  # noqa: F811
    them_nguoi(db, 5)
    rut_that(db)
    cham_ai(db)
    pid = nguoi_theo_bai(db)[1]
    cua_ho = {m["item_code"] for m in muc(db) if m["participant_id"] == pid}
    con = {m["item_code"] for m in muc(db)} - cua_ho
    assert xoa_nguoi(db, pid)["da_xoa_bang_con"]["ai_scores"] == len(cua_ho)
    assert {a["item_code"] for a in db["ai_scores"].find()} == con


def test_don_du_lieu_thu_xoa_diem_ai_cua_nguoi_bi_xoa_nhung_giu_cua_nguoi_that(db):  # noqa: F811
    them_nguoi(db, 2, "pilot")
    rut(db, nhan="pilot", ten_dot="p", n_nguoi=2)
    cham_ai(db, "p")
    giu = nguoi_theo_bai(db, "p")[0]
    db["participants"].update_one({"_id": giu}, {"$set": {"data_label": "that"}})   # như người pilot đã đổi sang that
    cua_giu = {m["item_code"] for m in muc(db, "p") if m["participant_id"] == giu}
    du_lieu_thu.xoa(db, QT, "XOA")
    assert {a["item_code"] for a in db["ai_scores"].find()} == cua_giu


# ---------- Đợt cũ không bị ảnh hưởng ----------

def tao_pilot_cu(d):
    """Giống pilot_28_11: rút trước khi có danh sách thứ tự (đợt không có thu_tu_rut), đã có điểm người và điểm AI."""
    them_nguoi(d, 3, "pilot")
    rut(d, nhan="pilot", ten_dot="pilot_28_11", n_nguoi=3)
    bo = ("seed", "toi_da_y1", "thu_tu_rut", "vi_tri", "trong_mau", "so_da_thay", "so_khong_thay", "thay_the")
    d["rating_batches"].update_one({"name": "pilot_28_11"}, {"$unset": {k: "" for k in bo}})
    d["participants"].update_many({"data_label": "pilot"}, {"$set": {"data_label": "that"}})
    d["ratings"].insert_many([{"item_code": m["item_code"], "rater": "cham1", "rating_batch": "pilot_28_11"} for m in muc(d, "pilot_28_11")])
    cham_ai(d, "pilot_28_11")


def anh_pilot(d):
    ma = [m["item_code"] for m in muc(d, "pilot_28_11")]
    return (dot(d, "pilot_28_11"), muc(d, "pilot_28_11"), list(d["ratings"].find({"item_code": {"$in": ma}})),
            list(d["ai_scores"].find({"item_code": {"$in": ma}})))


def test_dot_cu_khong_bi_anh_huong(db):  # noqa: F811
    tao_pilot_cu(db)
    truoc = anh_pilot(db)
    them_nguoi(db, 5)
    rut_that(db)
    cham_ai(db)
    xoa_nguoi(db, nguoi_theo_bai(db)[0])
    rating_replace.ap_dung(db, rating_replace.ke_hoach(db, "mau"))
    for goi in (lambda: rating_replace.ke_hoach(db, "pilot_28_11"), lambda: rut(db, nhan="pilot", ten_dot="pilot_28_11", n_nguoi=1)):
        with pytest.raises(LoiNghiepVu) as e:
            goi()
        assert e.value.noi_dung == "dot_khong_co_thu_tu"
    assert anh_pilot(db) == truoc
    assert not set(dot(db)["thu_tu_rut"]) & {m["participant_id"] for m in truoc[1]}   # người chấm thử không vào mẫu thật, kể cả dự bị
