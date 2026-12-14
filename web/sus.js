// Phiếu SUS (/sus). Mọi chữ lấy từ API (content/sus_form.json). Chữ đưa vào trang bằng textContent.
// Dùng lại h(), banner(), dongMoTa(), phaoGiay()... của app.js (app.js không tự khởi động vì có TRANG_RIENG; `goc` cũng khai báo ở đó).
// Không thu họ tên, email, mã tham gia. Gửi xong đặt cookie phiên (mất khi đóng trình duyệt) để không gửi lại.
"use strict";

const COOKIE_DA_GUI = "sparkmind_sus_da_gui";
const chan = document.getElementById("chan-trang");
const thamSo = new URLSearchParams(location.search);
const laThu = thamSo.get("thu") === "1";   // /sus?thu=1: phiếu gắn nhãn thử, được gửi nhiều lần

function daGui() {
  return !laThu && document.cookie.split("; ").includes(COOKIE_DA_GUI + "=1");
}

/** Màn kết thúc (cảm ơn, đóng, lỗi tải): banner và thẻ bên dưới, không còn nút gửi. */
function manKetThuc(bieuTuongChu, tieuDeChu, ...trongThe) {
  chan.classList.add("an");
  chan.replaceChildren();
  goc.replaceChildren(banner(h("span", { class: "emo" }, bieuTuongChu), tieuDeChu),
    trongThe.length ? h("div", { class: "the cam-on-h1" }, ...trongThe.flat()) : "");
  danhDauGioiThieu();
  window.scrollTo(0, 0);
}

/** Lời cảm ơn: banner như các phần khác, các đoạn chữ và câu kết in đậm. */
function manCamOnSus(nd, vuaGui) {
  const u = nd.giao_dien.cam_on;
  manKetThuc(u.bieu_tuong, u.tieu_de, u.doan.map((d) => h("p", { class: "mo-ta" }, d)), h("p", { class: "mo-ta" }, h("strong", {}, u.ket)));
  if (vuaGui && !giamChuyenDong()) phaoGiay();   // pháo giấy chỉ ở lần vừa gửi
}

/** Một lựa chọn dạng thẻ (câu 1). */
function luaChon(o) {
  return h("label", { class: "lua-chon" }, h("input", { type: "radio", name: "nhom_doi_tuong", value: o.ma }), h("span", {}, o.chu));
}

/** Một nhận định với 5 nút 1–5 (câu 2.x). */
function hangNhanDinh(cau, thang) {
  const nut = thang.map((nhan, i) => h("label", { class: "nut-so" },
    h("input", { type: "radio", name: cau.id, value: i + 1, "aria-label": nhan }), String(i + 1)));
  return h("div", { class: "hang-luoi", id: "hang-" + cau.id }, h("p", {}, cau.chu),
    h("div", { class: "thang", role: "radiogroup", "aria-label": cau.chu }, nut));
}

function phan1(p) {
  return h("div", { class: "the" }, h("h2", {}, p.tieu_de),
    h("div", { class: "truong", id: "hang-nhom_doi_tuong" }, h("p", { class: "cau-hoi" }, p.cau, h("span", { class: "sao" }, " *")),
      h("div", { class: "ds-lua-chon" }, p.lua_chon.map(luaChon))));
}

function phan2(p) {
  return h("div", { class: "the" }, h("h2", {}, p.tieu_de), h("p", { class: "cau-hoi" }, p.cau, h("span", { class: "sao" }, " *")),
    h("ul", { class: "chu-giai" }, p.thang.map((t) => h("li", {}, t))), p.nhan_dinh.map((c) => hangNhanDinh(c, p.thang)));
}

function phan3(p, toiDa) {
  return h("div", { class: "the" }, h("h2", {}, p.tieu_de), h("label", { class: "cau-hoi", for: "gop-y" }, p.cau),
    h("textarea", { id: "gop-y", rows: 4, maxlength: toiDa, placeholder: p.goi_y_o_nhap }));
}

/** Mã lựa chọn đang chọn của một câu, hoặc null. */
function giaTri(ten) {
  const o = goc.querySelector(`input[name="${ten}"]:checked`);
  return o ? o.value : null;
}

/** Thu bài gửi; thiếu câu bắt buộc thì tô đỏ từng câu, hiện toast, cuộn tới câu đầu tiên và trả null. */
function thuBai(nd) {
  const body = { nhom_doi_tuong: giaTri("nhom_doi_tuong"), src: thamSo.get("src") === "ket_qua" ? "ket_qua" : "", thu: laThu };
  nd.phan_2.nhan_dinh.forEach((c) => { const v = giaTri(c.id); body[c.id] = v === null ? null : Number(v); });
  const thieu = ["nhom_doi_tuong", ...nd.phan_2.nhan_dinh.map((c) => c.id)].filter((id) => body[id] === null);
  xoaLoiCau();
  thieu.forEach((id) => loiTai(id, nd.giao_dien.cau_chua_chon));
  if (thieu.length) { baoLoi(null, nd.giao_dien.thieu_cau); cuonDenLoi(); return null; }
  body.gop_y = document.getElementById("gop-y").value;
  return body;
}

/** Bấm gửi: khóa nút khi đang gửi; thành công thì cảm ơn, phiếu vừa bị đóng thì báo chưa mở. Lỗi hiện dạng toast. */
async function guiPhieu(nd, nut) {
  const u = nd.giao_dien, body = thuBai(nd);
  if (body === null) return;
  baoLoi(null, "");
  nut.disabled = true; nut.textContent = u.dang_gui;
  const r = await fetch("/api/sus/submit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .catch(() => ({ status: 0 }));
  if (r.status === 200) {
    if (!laThu) document.cookie = COOKIE_DA_GUI + "=1; path=/; SameSite=Strict";
    manCamOnSus(nd, true);
  } else if (r.status === 423) manKetThuc("🔒", nd.chua_mo);
  else { nut.disabled = false; nut.textContent = u.nut_gui; baoLoi(null, u.loi_gui); }
}

/** Đầu phiếu: banner chuyển động và 4 đoạn mô tả, mỗi đoạn một biểu tượng, hiện lần lượt. */
function dauPhieu(nd) {
  return [banner(h("span", { class: "emo" }, nd.bieu_tuong), nd.tieu_de),
    h("div", { class: "the" }, laThu ? h("p", { class: "loi" }, nd.giao_dien.che_do_thu) : "",
      nd.mo_ta.map((d, i) => dongMoTa(nd.bieu_tuong_mo_ta[i] + " " + d)))];
}

function veForm(nd) {
  const nut = h("button", { type: "button" }, nd.giao_dien.nut_gui);
  nut.addEventListener("click", () => guiPhieu(nd, nut));
  goc.replaceChildren(...dauPhieu(nd), phan1(nd.phan_1), phan2(nd.phan_2), phan3(nd.phan_3, nd.gop_y_toi_da));
  chan.replaceChildren(h("div", { class: "thanh-nut" }, nut));
  chan.classList.remove("an");
  danhDauGioiThieu();   // bật hiệu ứng giống các màn giới thiệu khác (CSS tự tắt nếu máy bật "giảm chuyển động")
  goc.addEventListener("change", boDauLoi);   // chọn rồi thì bỏ dấu lỗi của câu đó
}

async function khoiDongSus() {
  const trangThai = await (await fetch("/api/sus/status")).json();
  if (!trangThai.mo) { manKetThuc("🔒", trangThai.chua_mo); return; }
  const r = await fetch("/api/sus/noi-dung");
  if (r.status === 423) { manKetThuc("🔒", trangThai.chua_mo); return; }
  const nd = await r.json();
  if (daGui()) manCamOnSus(nd, false); else veForm(nd);
}

// Chưa có chữ từ máy chủ nên dòng báo lỗi này viết sẵn
khoiDongSus().catch(() => { goc.textContent = "Không tải được nội dung. Bạn tải lại trang sau vài giây."; });
