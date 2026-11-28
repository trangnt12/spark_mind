// Chạy Trang chủ người chấm và khung ứng dụng (app.js) trên DOM giả:
//  - Trang chủ luôn đủ 6 thẻ, biểu đồ vòng, biểu đồ cột 7 ngày, hai thanh tiến độ, kể cả khi dữ liệu rỗng.
//  - Người chấm mở trang gốc luôn vào Trang chủ; thanh trên không còn Đổi mật khẩu / Đăng xuất, thanh bên có.
// Dùng: node rater_home_dom_test.js <thư mục web/admin> <admin_ui.json>
const fs = require("fs");
const path = require("path");
const { taoMoiTruong, boKiem } = require("./fake_dom");
const [, , thuMuc, uiFile] = process.argv;
const UI = JSON.parse(fs.readFileSync(uiFile, "utf-8"));
const { kiem, ketThuc } = boKiem();
const ma = (f) => fs.readFileSync(path.join(thuMuc, "js", f), "utf-8");
const tim = (goc, f) => goc.find(f);
const lop = (n, c) => (n.attrs.class || "").split(" ").includes(c);
const theoLop = (goc, c) => tim(goc, (n) => lop(n, c));
const cho = () => new Promise((r) => setTimeout(r, 15));
const moi = (mt) => new (global.document.createElement("div").constructor)("div", mt);

const mt = taoMoiTruong({ ids: ["goc"], api: {} });
global.document.querySelectorAll = () => [];
global.document.getElementById = (i) => (i === "goc" ? mt.theo.goc : mt.theo.goc.find((n) => n.attrs.id === i)[0]);   // tìm cả phần tử do app.js dựng (main#noi-dung)
(0, eval)(["dom.js", "api.js", "charts.js", "rating-chung.js", "rate-chu-de.js", "rate-home-bieu-do.js", "page-rate-home.js"].map(ma).join("\n"));
const SM = global.window.SM;
SM.ui = UI;
SM.chuLoi = (m) => "LOI:" + m;
SM.trang = SM.trang || {};
SM.trang.tongQuan = () => {};   // trang tổng quan của admin không thuộc phạm vi bài kiểm tra này

const RONG = { ten: "Lan", tong: 0, xong: 0, dang_do: 0, chua: 0, tb_giay: null, con_lai_giay: null, tiep_ma: null, dot: [], co_dot: false, da_xem_huong_dan: true,
  theo_ngay: [], hom_nay: 0, phan1: { xong: 0, tong: 0 }, phan2: { xong: 0, tong: 0 } };
const ngay = (i) => "2026-11-" + String(20 + i).padStart(2, "0");
const CO = Object.assign({}, RONG, { tong: 4, xong: 2, dang_do: 1, chua: 1, tb_giay: 100, con_lai_giay: 200, tiep_ma: "B-0003", co_dot: true, hom_nay: 1,
  theo_ngay: [0, 1, 2, 3, 4, 5, 6].map((i) => ({ ngay: ngay(i), n: i === 6 ? 1 : i === 3 ? 1 : 0 })), phan1: { xong: 8, tong: 12 }, phan2: { xong: 3, tong: 8 } });

async function veTrangChu(du) {
  SM.api = () => Promise.resolve({ ok: true, data: du });
  const g = moi(mt);
  SM.trang.rateHome(g); await cho();
  return g;
}

(async () => {
  const T = UI.rate_home;
  // --- trang chủ khi chưa có dữ liệu: vẫn đủ mọi khối ---
  let g = await veTrangChu(RONG);
  const the = theoLop(g, "the-so");
  kiem(the.length === 6, "6 thẻ thống kê khi rỗng: " + the.length);
  for (const nhan of [T.xong, T.dang_do, T.chua, T.tb_bai, T.con_lai, T.hom_nay]) kiem(the.some((n) => n.textContent.includes(nhan)), "có thẻ: " + nhan);
  kiem(the.every((n) => tim(n, (x) => x.tag === "svg").length >= 1), "mỗi thẻ có biểu tượng SVG");
  kiem(theoLop(g, "bieu-do-vong").length === 1 && tim(g, (n) => lop(n, "vong-nen")).length === 1, "có biểu đồ vòng với vòng xám nền");
  kiem(tim(g, (n) => n.tag === "circle" && /vong-(xong|dang-do|chua)/.test(n.attrs.class || "")).length === 0, "tổng 0: không có cung màu nào");
  kiem(tim(g, (n) => n.tag === "rect" && lop(n, "cot")).length === 7, "biểu đồ cột có đủ 7 cột (bằng 0)");
  kiem(tim(g, (n) => n.tag === "text" && lop(n, "chu-bd")).length >= 5, "trục biểu đồ cột vẫn hiện");
  kiem(theoLop(g, "thanh-phan").length === 2 && g.textContent.includes(T.phan1) && g.textContent.includes(T.phan2), "hai thanh tiến độ Phần 1 và Phần 2");
  kiem(g.textContent.includes(T.chua_co_du_lieu), "có dòng nhỏ 'Chưa có dữ liệu'");
  kiem(g.textContent.includes(T.khong_co_bai), "chưa được giao bài: có dòng 'Chưa có bài nào được giao cho bạn'");
  const nutTiep = tim(g, (n) => n.tag === "button" && n.textContent === T.tiep_tuc)[0];
  kiem(nutTiep && nutTiep.disabled, "nút Tiếp tục chấm bị khóa khi không có bài");

  // --- trang chủ có dữ liệu ---
  g = await veTrangChu(CO);
  kiem(theoLop(g, "the-so").length === 6 && g.textContent.includes("2 phút") && g.textContent.includes("3 phút"), "6 thẻ có số thật và thời gian");
  kiem(tim(g, (n) => n.tag === "circle" && /vong-(xong|dang-do|chua)/.test(n.attrs.class || "")).length === 3, "biểu đồ vòng có 3 cung màu");
  kiem(!g.textContent.includes(T.khong_co_bai) && !g.textContent.includes(T.chua_co_du_lieu), "có dữ liệu: không còn dòng báo thiếu");
  const tp = theoLop(g, "thanh-phan");
  kiem(tp[0].attrs.value === "8" && tp[0].attrs.max === "12" && tp[1].attrs.value === "3" && tp[1].attrs.max === "8", "thanh tiến độ hai phần đúng số");
  const tiep = tim(g, (n) => n.tag === "a" && lop(n, "nut-lon"))[0];
  kiem(tiep && tiep.attrs.href === "#/rate/B-0003", "nút Tiếp tục chấm mở bài dở");

  // --- khung ứng dụng: trang mặc định, thanh trên, thanh bên ---
  const phan = (vaiTro) => ({ "/api/auth/ui": UI, "/api/auth/me": { username: "u", display_name: "Lan", role: vaiTro, csrf_token: "t", must_change_password: false },
    "/api/rate/home": RONG, "/api/admin/data": { bang: [] } });
  async function moApp(vaiTro, hash) {
    const bang = phan(vaiTro);
    global.fetch = async (url) => ({ ok: true, status: 200, json: async () => bang[url] || {} });
    global.location.hash = hash;
    (0, eval)(["api.js", "page-auth.js", "page-rate-guide.js", "rate-slide.js", "app.js"].map(ma).join("\n"));
    await cho(); await cho(); await cho();
    return mt.theo.goc;
  }
  let goc = await moApp("rater", "");
  kiem(global.location.hash === "#/rate-home", "người chấm không có hash: vào Trang chủ (" + global.location.hash + ")");
  const tren = tim(goc, (n) => n.tag === "header")[0], ben = tim(goc, (n) => n.tag === "aside")[0];
  kiem(tren && !tren.textContent.includes(UI.dieu_huong.dang_xuat) && !tren.textContent.includes(UI.dieu_huong.doi_mat_khau), "thanh trên không còn Đổi mật khẩu và Đăng xuất");
  kiem(tim(tren, (n) => n.tag === "a" || (n.tag === "button" && !lop(n, "nut-menu"))).length === 0, "thanh trên chỉ còn nút mở menu và tên người dùng");
  kiem(tren.textContent.includes("Lan"), "thanh trên có tên người đăng nhập");
  const mucBen = (c) => tim(ben, (n) => (n.tag === "a" || n.tag === "button") && n.textContent === c);
  kiem(mucBen(UI.dieu_huong.dang_xuat).length === 1 && mucBen(UI.dieu_huong.doi_mat_khau).length === 1, "thanh bên có Đổi mật khẩu và Đăng xuất");
  const cuoi = tim(ben, (n) => lop(n, "menu-cuoi"))[0];
  kiem(cuoi && ben.kids.includes(cuoi) && cuoi.textContent.includes(UI.dieu_huong.dang_xuat), "hai mục nằm trong khối cuối của menu bên");
  global.location.hash = "#/"; mt.ham.hashchange(); await cho(); await cho();
  kiem(global.location.hash === "#/rate-home", "người chấm mở #/ cũng vào Trang chủ (" + global.location.hash + ")");

  for (const vt of ["admin", "viewer"]) {
    goc = await moApp(vt, "");
    const t2 = tim(goc, (n) => n.tag === "header")[0], b2 = tim(goc, (n) => n.tag === "aside")[0];
    kiem(global.location.hash === "#/", vt + " vẫn vào trang mặc định cũ (#/): " + global.location.hash);
    kiem(!t2.textContent.includes(UI.dieu_huong.dang_xuat) && tim(b2, (n) => n.tag === "button" && n.textContent === UI.dieu_huong.dang_xuat).length === 1, vt + " vẫn đăng xuất được ở thanh bên");
  }
  ketThuc();
})();
