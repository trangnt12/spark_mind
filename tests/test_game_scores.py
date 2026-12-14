"""Điểm game hướng 2: trôi chảy, linh hoạt, điểm gộp game 3, thứ hạng trong đồ vật (dữ liệu giả)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sparkmind import game_score_table as bang_diem, game_scores as gs  # noqa: E402

TC = ("them_y_moi", "khac_goc", "kha_thi")


def th(a, b, c):
    return dict(zip(TC, (a, b, c)))


def test_troi_chay_dem_ca_y_bi_cham_x_nhung_bo_y_khong_qua_loc():
    y = ["xây tường nhà", "xây tường nhà", "gạch", "làm ghế ngồi"]     # trùng và chỉ tên đồ vật bị loại
    assert gs.do_troi_chay(y, "Viên gạch") == 2
    assert bang_diem.khoa_y({"answer": {"ideas": y}}, "Viên gạch") == ["y0", "y3"]


def test_linh_hoat_khong_tinh_x_va_thieu_diem_thi_trong():
    diem = {("r", "y0"): {"nhom": "A"}, ("r", "y1"): {"nhom": "A"}, ("r", "y2"): {"nhom": "X"}, ("r", "y3"): {"nhom": "C"}}
    assert gs.do_linh_hoat("r", ["y0", "y1", "y2", "y3"], diem) == 2
    assert gs.do_linh_hoat("r", ["y2"], diem) == 0 and gs.do_linh_hoat("r", [], diem) == 0
    assert gs.do_linh_hoat("r", ["y0", "y9"], diem) is None


def test_game3_bo_x_theo_tieu_chi_va_theo_tinh_huong():
    khoa = ["g3_t1", "g3_t2"]
    d = lambda t1, t2: {("r", "g3_t1"): t1, ("r", "g3_t2"): t2}
    # tình huống 1: (4+2)/2 = 3; tình huống 2: 5 -> trung bình 4 (không gộp 5 số thành một)
    assert gs.diem_game3("r", khoa, d(th(4, "X", 2), th(5, 5, 5))) == pytest.approx(4.0)
    assert gs.diem_game3("r", khoa, d(th("X", "X", "X"), th(1, 2, 3))) == pytest.approx(2.0)
    assert gs.diem_game3("r", khoa, d(th("X", "X", "X"), th("X", "X", "X"))) is None
    assert gs.diem_game3("r", khoa, {("r", "g3_t1"): th(5, 5, 5)}) is None   # chưa chấm đủ khác với X


def test_thu_hang_tinh_trong_cung_do_vat():
    bang = pd.DataFrame({"do_vat": ["gach"] * 3 + ["chai"] * 2, "g1_troi_chay": [1, 2, 3, 10, 20],
                         "g1_linh_hoat": [2, 2, None, 0, 1]})
    kq = bang_diem.them_thu_hang(bang)
    assert kq["g1_troi_chay_hang"].tolist() == pytest.approx([1 / 3, 2 / 3, 1, 0.5, 1])
    assert kq["g1_linh_hoat_hang"].iloc[:2].tolist() == pytest.approx([0.75, 0.75])   # bằng điểm: hạng trung bình
    assert pd.isna(kq["g1_linh_hoat_hang"].iloc[2])


def bai(pid, game, answer, **them):
    return {"_id": f"{pid}-{game}", "participant_id": pid, "game": game, "answer": answer, "submitted_at": 1, **them}


def du_lieu():
    g3 = {"tinh_huong": [{"tinh_huong_id": "g3_t1"}, {"tinh_huong_id": "g3_t2"}]}
    bai_ds = [bai("p1", 1, {"ideas": ["xây tường nhà", "làm ghế ngồi"]}, prompt_id="vien_gach"),
              bai("p1", 2, {"score": 4}), bai("p1", 3, g3)]
    ai = [{"nguon": "toan_bo", "status": "ok", "model": "m", "prompt_version": "v1", "response_id": r, "khoa": k, "scores": s}
          for r, k, s in [("p1-1", "y0", {"nhom": "A"}), ("p1-1", "y1", {"nhom": "B"}),
                          ("p1-3", "g3_t1", th(3, 3, 3)), ("p1-3", "g3_t2", th(1, 1, 1))]]
    return bai_ds, ai


def test_bang_diem_tu_diem_ai_chi_lay_dung_nguon():
    bai_ds, ai = du_lieu()
    cu = dict(ai[0], prompt_version="v0", scores={"nhom": "H"})       # phiên bản khác bị bỏ qua
    b = bang_diem.lap_bang(["p1"], bai_ds, gs.diem_ai([cu, *ai], "m", "v1")).iloc[0]
    assert (b.g1_troi_chay, b.g1_linh_hoat, b.g2_diem, b.g3_diem) == (2, 2, 4, 2.0)
    assert b.ma_an_danh.startswith("H2-") and "p1" not in b.ma_an_danh


def test_bang_diem_tu_nguoi_cham_chi_tren_y_co_trong_mau():
    bai_ds, _ = du_lieu()
    muc = [{"participant_id": "p1", "game": 1, "nguon_khoa": "y1", "item_code": "G1-1"}]   # mẫu chỉ lấy một ý
    cham = [{"rater": "r1", "item_code": "G1-1", "hoan_tat": True, "diem": {"nhom": "B"}},
            {"rater": "r2", "item_code": "G1-1", "hoan_tat": False, "diem": {}}]
    for rater, mong in (("r1", 1), ("r2", None)):
        diem, khoa = gs.diem_nguoi(muc, cham, bai_ds, rater)
        b = bang_diem.lap_bang(["p1"], bai_ds, diem, khoa).iloc[0]
        assert (None if pd.isna(b.g1_linh_hoat) else b.g1_linh_hoat) == mong and pd.isna(b.g3_diem)
