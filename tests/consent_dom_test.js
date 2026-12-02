// Kiểm tra màn đồng ý hướng 2: "Xem chi tiết" (consent_chi_tiet.js) và markdown an toàn (markdown.js) trên DOM giả.
// Dùng: node consent_dom_test.js <thư mục gốc dự án>
// Hàm h, oTich, nutQuayLai, khungNut được CẮT NGUYÊN VĂN từ web/app.js (không viết lại), phần còn lại của app.js được thay bằng bản giả tối thiểu.
const fs = require("fs");
const path = require("path");
const { taoMoiTruong, boKiem } = require("./fake_dom");
const goc = process.argv[2];
const doc = (p) => fs.readFileSync(path.join(goc, p), "utf-8").split("\r\n").join("\n");   // file trên Windows có thể dùng CRLF
const UI = JSON.parse(doc("content/research_ui.json"));
const MD = doc("content/consent_details_v2.md");
const { kiem, ketThuc } = boKiem();

function cat(ten) {            // lấy nguyên văn một hàm cấp cao trong app.js
  const app = doc("web/app.js"), i = app.indexOf("function " + ten + "(");
  if (i < 0) throw new Error("không thấy " + ten);
  return app.slice(i, app.indexOf("\n}\n", i) + 3);
}

const mt = taoMoiTruong({ ids: ["man-hinh", "chan-trang"], api: { "/api/content/consent-details": { status: 200, body: { version: "v2", text: MD } } } });
global.history = { pushState: (s, t, u) => { location.hash = u; }, replaceState: (s, t, u) => { location.hash = ""; } };
const truoc = `
const tt = { ui: UI, tl: {}, ma: "ABCD2345", token: "", demo: false, dangChiTiet: false };
const goc = document.getElementById("man-hinh");
function hienThi(b, ...n) { goc.replaceChildren(...n.flat()); }
function tieuDe(k, c) { return h("h1", {}, c); }
async function goiApi(u) { const r = await fetch(u); return { status: r.status, du_lieu: await r.json() }; }
function docMan() { return { man: "thong_tin" }; }
function manThongTin() {   // bản giả của màn đồng ý: dùng đúng oTich thật và liên kết thật
  tt.dangChiTiet = false;
  hienThi(2, tieuDe("dong_y", "x"), h("div", { class: "the" }, oTich("dongY", UI.dong_y.o_dong_y, lienKetChiTiet()), oTich("nguoiLon", UI.dong_y.o_nguoi_lon)));
}
`;
const sau = "\nreturn { tt, goc, mdRender, manThongTin, laDiaChiChiTiet };";
const code = truoc + ["h", "oTich", "nutQuayLai", "khungNut"].map(cat).join("\n") + doc("web/markdown.js") + doc("web/consent_chi_tiet.js") + sau;
const api = new Function("UI", code)(UI);
const { tt, goc: man, mdRender } = api;
const tim = (f, g = man) => g.find(f);
const nutQuay = () => [...tim((n) => n.tag === "button" && n.textContent === UI.giao_dien.nut_quay_lai, mt.theo["man-hinh"]), ...mt.theo["chan-trang"].find((n) => n.tag === "button")][0];

(async () => {
  // --- markdown an toàn ---
  const xau = "# Tiêu đề\n<script>alert(1)</script>\n<img src=x onerror=alert(2)>\n[a](javascript:alert(3)) [b](data:text/html,x) [c](https://ok.vn/x)\n**đậm <b>**\n\n- một\n- hai\n\n1. ba";
  const kq = mdRender(xau);
  const the = (t) => kq.find((n) => n.tag === t);
  kiem(the("script").length === 0 && the("img").length === 0 && the("b").length === 0, "HTML thô không thành phần tử");
  kiem(kq.textContent.includes("<script>alert(1)</script>"), "HTML thô hiện thành chữ");
  const lk = the("a");
  kiem(lk.length === 1 && lk[0].attrs.href === "https://ok.vn/x" && lk[0].attrs.target === "_blank" && lk[0].attrs.rel === "noopener noreferrer", "chỉ liên kết https, mở tab mới, noopener noreferrer");
  kiem(the("a").every((a) => !/^javascript|^data/i.test(a.attrs.href)) && kq.textContent.includes("javascript:alert(3)"), "javascript:/data: chỉ là chữ");
  kiem(the("h2").length === 1 && the("strong").length === 1 && the("ul")[0].find((n) => n.tag === "li").length === 2 && the("ol").length === 1, "tiêu đề, đậm, danh sách");
  kiem(kq.find((n) => Object.keys(n.attrs || {}).some((k) => k.startsWith("on"))).length === 0, "không thuộc tính on*");

  // --- văn bản thật ---
  const that = mdRender(MD);
  kiem(that.find((n) => n.tag === "h2").length === 1 && that.find((n) => n.tag === "h3").length === 8, "file v2: 1 tiêu đề lớn, 8 mục");
  const ngoai = that.find((n) => n.tag === "a");
  kiem(ngoai.length >= 2 && ngoai.every((a) => /^https:/.test(a.attrs.href) && a.attrs.target === "_blank" && a.attrs.rel === "noopener noreferrer"), "liên kết ngoài trong file v2 mở tab mới");
  kiem(that.find((n) => n.tag === "strong").length >= 2 && that.find((n) => n.tag === "li").length >= 2, "file v2: có in đậm và danh sách");
  kiem(that.find((n) => n.tag === "script").length === 0, "file v2 không có script");

  // --- chữ ô tick ---
  kiem(UI.dong_y.o_dong_y === "Tôi đồng ý với Điều khoản sử dụng, bao gồm việc chia sẻ dữ liệu nghiên cứu với nhóm nghiên cứu, người chấm và dịch vụ AI để đánh giá câu trả lời.", "chữ ô 1 đúng");
  kiem(UI.dong_y.o_nguoi_lon === "Tôi dưới 18 tuổi và xác nhận cha mẹ hoặc người giám hộ của tôi đã đọc phần “Xem chi tiết” và đồng ý cho tôi tham gia.", "chữ ô 2 (phụ huynh) đúng, khóa o_nguoi_lon giữ nguyên");

  // --- màn chi tiết không làm mất trạng thái tick ---
  api.manThongTin();
  const o = () => tim((n) => n.tag === "input", man);
  const [o1, o2] = o();
  o1.checked = true; o1.dispatch("change");
  kiem(tt.tl.dongY === true && !tt.tl.nguoiLon, "tick ô 1, ô 2 chưa tick");
  const lien = tim((n) => n.tag === "a" && n.textContent === UI.dong_y.xem_chi_tiet, man);
  kiem(lien.length === 1 && lien[0].attrs.href === "#/consent-details", "có liên kết Xem chi tiết");
  let chan = false; lien[0].dispatch("click", { preventDefault() { chan = true; } });
  kiem(chan && tt.dangChiTiet && location.hash === "#/consent-details", "bấm liên kết: sang màn riêng, địa chỉ #/consent-details");
  await mt.nho();
  kiem(tim((n) => n.tag === "input", man).length === 0 && man.find((n) => n.tag === "h3").length === 8, "màn chi tiết hiện văn bản, không còn ô tick (không popup)");
  kiem(tt.tl.dongY === true, "đang xem chi tiết: trạng thái tick vẫn nằm trong bộ nhớ");
  const quay = [...man.find((n) => n.tag === "button"), ...mt.theo["chan-trang"].find((n) => n.tag === "button")].find((b) => b.textContent === UI.giao_dien.nut_quay_lai);
  kiem(!!quay, "có nút Quay lại");
  quay.click();
  const [p1, p2] = o();
  kiem(!tt.dangChiTiet && location.hash === "" && p1.checked === true && !p2.checked, "Quay lại: ô 1 vẫn tick, ô 2 giữ nguyên chưa tick");
  p2.checked = true; p2.dispatch("change");
  kiem(tt.tl.nguoiLon === true && tt.tl.dongY === true, "ô 2 hoạt động độc lập như cũ");

  // --- nút Back của trình duyệt ---
  tt.tl.dongY = true; api.manThongTin();
  tim((n) => n.tag === "a" && n.textContent === UI.dong_y.xem_chi_tiet, man)[0].dispatch("click");
  location.hash = ""; mt.ham.popstate();
  kiem(!tt.dangChiTiet && o().length === 2 && o()[0].checked === true, "Back của trình duyệt về màn đồng ý, giữ tick");
  ketThuc();
})();
