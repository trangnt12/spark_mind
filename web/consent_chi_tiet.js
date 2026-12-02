// Màn "Xem chi tiết" của ô đồng ý (hướng 2): hiện đầy đủ văn bản đồng ý, KHÔNG dùng popup.
// Là một màn riêng trong trang, có địa chỉ #/consent-details. Nút "Quay lại" (hoặc nút Back của trình duyệt) về màn đồng ý.
// Chữ đã tick/đã nhập nằm sẵn trong biến tt.tl (bộ nhớ trang) nên không bị mất khi chuyển qua lại; màn này không ghi gì vào tt.tl.
// Nội dung markdown lấy từ GET /api/content/consent-details (file content/consent_details_v2.md), vẽ bằng markdown.js (an toàn).
"use strict";

const DIA_CHI_CHI_TIET = "#/consent-details";

function laDiaChiChiTiet() { return location.hash === DIA_CHI_CHI_TIET; }

/** Bỏ #/consent-details khỏi địa chỉ, không thêm lịch sử. */
function boDiaChiChiTiet() {
  if (laDiaChiChiTiet()) history.replaceState(null, "", location.pathname + location.search);
}

/** Liên kết "Xem chi tiết" đặt cạnh ô đồng ý. Bấm thì sang màn chi tiết (không mở popup, không tick/bỏ tick ô). */
function lienKetChiTiet() {
  const mo = (e) => { e.preventDefault(); history.pushState({ tu: "dong_y" }, "", DIA_CHI_CHI_TIET); manChiTietDongY(); };
  return h("a", { href: DIA_CHI_CHI_TIET, class: "xem-chi-tiet", onclick: mo }, tt.ui.dong_y.xem_chi_tiet);
}

/** Màn chứa ô đồng ý để quay về. Hướng 2: manThongTin. Hướng 1 đặt tt.chiTiet = { ten: "s1_a", ve: manPhanA }. */
function veManDongY() { return (tt.chiTiet ? tt.chiTiet.ve : manThongTin)(); }

/** Nút Quay lại: về màn đồng ý (giữ nguyên những gì đã nhập). */
function quayLaiTuChiTiet() {
  boDiaChiChiTiet();
  veManDongY();
}

/** Vẽ màn chi tiết rồi tải văn bản. Không gọi datMan: tải lại trang (F5) vẫn về đúng màn đồng ý với chữ đã gõ. */
async function manChiTietDongY() {
  const u = tt.ui.dong_y.chi_tiet;
  tt.dangChiTiet = true;
  const noiDung = h("div", { class: "the van-ban" }, h("p", { class: "mo-ta" }, u.dang_tai));
  hienThi(2, tieuDe("dong_y", u.tieu_de), noiDung, khungNut(nutQuayLai(quayLaiTuChiTiet)));
  const r = await goiApi("/api/content/consent-details");
  if (!tt.dangChiTiet) return;                 // người dùng đã quay lại trong lúc chờ tải
  noiDung.replaceChildren(r.status === 200 && typeof r.du_lieu.text === "string"
    ? mdRender(r.du_lieu.text) : h("p", { class: "loi" }, u.loi_tai));
}

/** Nút Back/Forward của trình duyệt: khớp màn với địa chỉ, chỉ khi đang ở bước đồng ý (đã có mã, chưa có token). */
window.addEventListener("popstate", () => {
  const dangODongY = tt.chiTiet ? (docMan() || {}).man === tt.chiTiet.ten
    : !(tt.token || tt.demo || !tt.ma || (docMan() || {}).man !== "thong_tin");
  if (!dangODongY) return;
  if (laDiaChiChiTiet() && !tt.dangChiTiet) manChiTietDongY();
  else if (!laDiaChiChiTiet() && tt.dangChiTiet) veManDongY();
});
