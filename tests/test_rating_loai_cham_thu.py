"""Mẫu chấm thật phải loại người đã chấm thử (có mục trong đợt nhãn pilot). Dùng DB giả (mongomock)."""
import pytest

from test_rating import db, nguoi_choi, rut  # noqa: F401  (db là fixture dùng chung)
from sparkmind import rating_sample


@pytest.fixture
def da_cham_thu(db):  # noqa: F811
    """3 người được chấm thử rồi đổi nhãn pilot -> that (như scripts/relabel_pilot_to_that.py), cộng 5 người thật."""
    thu = {nguoi_choi(db, "pilot") for _ in range(3)}
    rut(db, nhan="pilot", ten_dot="dot_thu", n_nguoi=3)
    for bang in ("participants", "game_responses"):
        db[bang].update_many({"data_label": "pilot"}, {"$set": {"data_label": "that"}})
    for _ in range(5):
        nguoi_choi(db, "that")
    return db, thu


def nguoi_trong_dot(d, dot):
    return set(d["rating_items"].distinct("participant_id", {"rating_batch": dot}))


def test_nhan_ra_nguoi_cham_thu_theo_du_lieu(da_cham_thu):
    d, thu = da_cham_thu
    assert rating_sample.nguoi_da_cham_thu(d) == thu


@pytest.mark.parametrize("seed", [1, 2, 3, 2711])
def test_khong_bao_gio_vao_mau_that(da_cham_thu, seed):
    d, thu = da_cham_thu
    rut(d, nhan="that", ten_dot="mau_that", n_nguoi=4, seed=seed)            # 5 người rút được, chừa 1 dự bị
    danh_sach = d["rating_batches"].find_one({"name": "mau_that"})["thu_tu_rut"]
    assert len(nguoi_trong_dot(d, "mau_that")) == 4 and len(danh_sach) == 5
    assert not set(danh_sach) & thu


def test_so_du_dieu_kien_giam_dung_bang_so_nguoi_cham_thu(da_cham_thu):
    d, thu = da_cham_thu
    kq = rut(d, nhan="that", ten_dot="mau_that", n_nguoi=5000, dry_run=True)
    assert (kq["du_dieu_kien_truoc_loai"], kq["loai_cham_thu"], kq["du_dieu_kien"]) == (8, len(thu), 8 - len(thu))
    assert kq["so_nguoi"] == 5 and not nguoi_trong_dot(d, "mau_that")   # xem trước không ghi gì


def test_audit_ghi_so_nguoi_bi_loai(da_cham_thu):
    d, thu = da_cham_thu
    rut(d, nhan="that", ten_dot="mau_that", n_nguoi=2)
    dong = d["audit_log"].find_one({"action": "rating_sample", "doc_id": "mau_that"})
    assert dong["detail"]["loai_cham_thu"] == {"bat": True, "so_nguoi": len(thu)}
    assert dong["detail"]["seed"] == 7


def test_tat_tham_so_thi_khong_loai(da_cham_thu):
    d, _ = da_cham_thu
    kq = rating_sample.rut_mau(d, "that", "mau_that", 5000, None, 7, dry_run=True, loai_cham_thu=False)
    assert kq["so_nguoi"] == 8 and kq["loai_cham_thu"] == 0


def test_mau_nhan_khac_khong_bi_anh_huong(db):  # noqa: F811
    for _ in range(3):
        nguoi_choi(db, "pilot")
    rut(db, nhan="pilot", ten_dot="thu_1", n_nguoi=3)
    kq = rut(db, nhan="pilot", ten_dot="thu_2", n_nguoi=3, dry_run=True)
    assert kq["so_nguoi"] == 3 and kq["loai_cham_thu"] == 0


def test_mau_that_chi_lay_nguoi_ai_cham_duoc(db):  # noqa: F811
    """v2 và v1 đã xác nhận lại vào mẫu; v1 chưa xác nhận lại bị loại và được đếm."""
    v2 = nguoi_choi(db, "that")
    xac_nhan, chua = nguoi_choi(db, "that", dong_y="v1"), nguoi_choi(db, "that", dong_y="v1")
    db["participants"].update_one({"_id": xac_nhan}, {"$set": {"consent_reconfirmed": {"version": "v2"}}})
    kq = rut(db, nhan="that", ten_dot="mau_that", n_nguoi=1)
    assert set(db["rating_batches"].find_one({"name": "mau_that"})["thu_tu_rut"]) == {v2, xac_nhan} == rating_sample.nguoi_vao_mau_that(db)
    assert chua not in nguoi_trong_dot(db, "mau_that")
    assert (kq["du_dieu_kien_truoc_loai"], kq["loai_cham_thu"], kq["loai_khong_ai"], kq["du_dieu_kien"]) == (3, 0, 1, 2)
    assert db["audit_log"].find_one({"action": "rating_sample"})["detail"]["loai_khong_ai"] == 1


def test_mau_thu_khong_loc_theo_dong_y(db):  # noqa: F811
    nguoi_choi(db, "thu", dong_y="v1")
    kq = rut(db, nhan="thu", ten_dot="dot_thu_v1", n_nguoi=5, dry_run=True)
    assert kq["so_nguoi"] == 1 and kq["loai_khong_ai"] == 0
