"""Trang tổng kết theo câu A4: chỉ người ĐANG dùng AI (A4 = 1, 2) nhận dự đoán; A4 = 3, 4 chỉ thấy cảm ơn và nút xem lại."""
import json

import pytest

from tests.test_game2 import client  # noqa: F401  (fixture máy chủ thử)
from tests.test_predict import nguoi_xong
from tests.test_result_page import chay_node


def ket_qua(c, token):
    return c.get("/api/research/result", headers={"X-Session-Token": token})


@pytest.mark.parametrize("a4", ["1", "2"])
def test_dang_dung_ai_nhan_du_doan(client, a4):
    c, db = client
    r = ket_qua(c, nguoi_xong(db, xong=True, a4=a4))
    assert r.status_code == 200 and "muc" in r.json() and "co_du_doan" not in r.json()


@pytest.mark.parametrize("a4,co_b4", [("3", True), ("4", False)])
def test_khong_dang_dung_ai_khong_du_doan_khong_loi(client, a4, co_b4):
    c, db = client
    r = ket_qua(c, nguoi_xong(db, xong=True, co_b4=co_b4, a4=a4))
    assert r.status_code == 200 and r.json() == {"co_du_doan": False, "che_do": "research"}


@pytest.mark.parametrize("a4", ["3", "4"])
def test_chua_xong_van_409(client, a4):
    c, db = client
    assert ket_qua(c, nguoi_xong(db, xong=False, a4=a4)).status_code == 409


def test_node_trang_chi_cam_on_va_nut_xem_lai():
    kq = chay_node(r"""
(async () => {
  chay('web/result.js');
  const ve = [];
  ctx.hienThi = (b, ...els) => ve.push(els.map((e) => e.tt.class));
  ctx.danhDauGioiThieu = () => {};
  ctx.tt.ui.hoan_thanh = { bieu_tuong: 'x', tieu_de: 't', mo_ta: 'm', email: 'e', chuc: 'c' };
  ctx.tt.ui.xem_lai.nut_xem_lai = 'Xem lại';
  ctx.tt.kq = { dang_tinh: '...' };
  ctx.phanHoi = { status: 200, du_lieu: { co_du_doan: false, che_do: 'research' } };
  await vm.runInContext('manHoanThanh()', ctx);
  console.log(JSON.stringify({ ve, lop: [...lop] }));
})();
""")
    assert kq["ve"][-1] == ["the cam-on", "khung-xem-lai", "lien-ket-sus an"] and "man-ket-qua" in kq["lop"]
    assert json.dumps(kq["ve"]).count("the-kq") == 0
