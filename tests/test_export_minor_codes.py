"""Hàm lọc người dưới 18 cần xác nhận lại: dùng dữ liệu giả, mã kiểu TEST001."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sparkmind import consent_minors as cm  # noqa: E402

MA = {i: f"TEST{i:03d}" for i in range(1, 8)}


def test_loc_dung_nhom():
    nguoi = [
        {"code_id": 1, "grade": "3"},                                          # dưới 18, cần xác nhận
        {"code_id": 2, "grade": "7"},                                          # lớp 12, cần xác nhận
        {"code_id": 3, "grade": "5", "consent_reconfirmed": {"version": "v2"}},  # đã xác nhận lại
        {"code_id": 4, "grade": "8"},                                          # từ 18
        {"code_id": 5},                                                        # không rõ tuổi
        {"code_id": 6, "grade": "abc"},                                        # giá trị lạ = không rõ
    ]
    kq = cm.loc_can_xac_nhan(nguoi, MA)
    assert kq["ma"] == ["TEST001", "TEST002"]
    assert (kq["tong_v1"], kq["duoi_18"], kq["da_xac_nhan_lai"], kq["khong_ro_tuoi"]) == (6, 3, 1, 2)


def test_rong_va_ma_lap():
    assert cm.loc_can_xac_nhan([], MA)["ma"] == []
    kq = cm.loc_can_xac_nhan([{"code_id": 1, "grade": "2"}, {"code_id": 1, "grade": "2"}], MA)
    assert kq["ma"] == ["TEST001"]
