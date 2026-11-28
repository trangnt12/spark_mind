// Chạy logic phần chấm và bộ slide của người chấm trên DOM giả (web/admin/js/rate-phan.js, rate-bang.js, rate-slide.js, rate-noi-dung-hd.js).
// Dùng: node rater_ui_dom_test.js <thư mục web/admin> <admin_ui.json> <rater_guide.json> <rating_guide.json>
const fs = require("fs");
const path = require("path");
const { taoMoiTruong, boKiem } = require("./fake_dom");
const [, , thuMuc, uiFile, hdFile, bangFile] = process.argv;
const doc = (f) => JSON.parse(fs.readFileSync(f, "utf-8"));
const UI = doc(uiFile), HD = doc(hdFile), BANG = doc(bangFile);
const { kiem, ketThuc } = boKiem();
const ma = (f) => fs.readFileSync(path.join(thuMuc, "js", f), "utf-8");

const mt = taoMoiTruong({ ids: [], api: {} });
(0, eval)(["dom.js", "rate-phan.js", "rate-bang.js", "rate-slide.js", "rate-noi-dung-hd.js"].map(ma).join("\n"));
const SM = global.window.SM;
SM.ui = UI;

const tim = (goc, f) => goc.find(f);
const nut = (goc, chu) => tim(goc, (n) => n.tag === "button" && n.textContent === chu)[0];
const chams = (goc) => tim(goc, (n) => (n.attrs.class || "").includes("slide-cham-nut"));
const dang = (goc) => tim(goc, (n) => n.tag === "h2" && (n.attrs.class || "").includes("slide-tieu-de"))[0].textContent;

// --- logic phần chấm ---
const P = SM.ratePhan;
const muc = [
  { item_code: "a", game: 1, dot: "d1", trang_thai: "xong" }, { item_code: "b", game: 3, dot: "d1", trang_thai: "chua" },
  { item_code: "c", game: 1, dot: "d1", trang_thai: "nhap" }, { item_code: "d", game: 1, dot: "d2", trang_thai: "chua" },
  { item_code: "e", game: 1, dot: "d1", trang_thai: "chua" }, { item_code: "f", game: 3, dot: "d1", trang_thai: "xong" },
];
const p1 = P.loc(muc, "d1", 1);
kiem(p1.map((m) => m.item_code).join() === "a,c,e", "một phần chỉ gồm mục cùng đợt và cùng game, giữ thứ tự: " + p1.map((m) => m.item_code));
kiem(P.loc(muc, "d1", 3).length === 2 && P.loc(muc, "d2", 1).length === 1, "phần 2 và đợt khác tách riêng");
kiem(P.viTri(p1, "e") === 2 && P.viTri(p1, "b") === -1, "vị trí tính trong phần, mục ngoài phần là -1");
kiem(P.dauChuaXong(p1) === 1, "mục đầu tiên chưa xong là mục nháp");
kiem(P.dauChuaXong([muc[0], muc[5]]) === -1, "xong hết thì -1");
kiem(JSON.stringify(P.dem(p1)) === '{"xong":1,"nhap":1,"chua":1}', "đếm trạng thái");
kiem(P.tieuDe(UI.cham_bai, 1, 5, 20) === "Phần 1 · Ý 5/20" && P.tieuDe(UI.cham_bai, 3, 5, 20) === "Phần 2 · Bài 5/20", "tiêu đề đếm theo từng phần");
kiem(P.khac(1) === 3 && P.khac(3) === 1, "phần kia");
kiem(p1[P.viTri(p1, "c") + 1].item_code === "e", "điều hướng sang mục kế trong cùng phần, không nhảy sang game khác");

// --- bảng từ rating_guide.json ---
const bn = SM.rateBang.nhom(BANG.game1, UI.rate_guide);
kiem(tim(bn, (n) => n.tag === "tr").length === 1 + 9, "bảng nhóm: đầu bảng + A–H + X");
kiem(BANG.game1.nhom.every((n) => bn.textContent.includes(n.ten) && bn.textContent.includes(n.vi_du)), "bảng nhóm có đủ chữ từ rating_guide.json");
const bm = SM.rateBang.moc(BANG.game3);
kiem(BANG.game3.tieu_chi.every((c) => bm.textContent.includes(c.moc["1"]) && bm.textContent.includes(c.moc["5"])), "bảng mốc có đủ chữ từ rating_guide.json");

// --- slide ---
const tt = UI.rate_guide;
const slides = HD.slides.map((s) => ({ tieu_de: s.tieu_de, noi_dung: SM.noiDungHuongDan.cuaSlide(s, BANG, tt) }));
kiem(slides.length === 10, "10 slide");
let boQua = 0, xong = 0, doi = [];
const s = SM.slide({ t: tt, nhan: "x", slides, khiBoQua: () => boQua++, khiXong: () => xong++, khiDoi: (i) => doi.push(i) });
const el = s.el;
kiem(dang(el) === HD.slides[0].tieu_de && s.vi() === 0, "mở ở slide đầu");
kiem(chams(el).length === 10 && chams(el)[0].attrs["aria-current"] === "true" && !("aria-current" in chams(el)[1].attrs), "10 chấm tròn, chấm đầu là hiện tại");
kiem(nut(el, tt.truoc).disabled, "slide đầu: nút Trước bị khóa");
nut(el, tt.sau).click(); kiem(s.vi() === 1 && dang(el) === HD.slides[1].tieu_de, "bấm Sau sang slide 2");
kiem(!nut(el, tt.truoc).disabled, "hết khóa nút Trước");
nut(el, tt.truoc).click(); kiem(s.vi() === 0, "bấm Trước quay lại");
el.dispatch("keydown", { key: "ArrowRight" }); el.dispatch("keydown", { key: "ArrowRight" }); kiem(s.vi() === 2, "mũi tên phải đi tới");
el.dispatch("keydown", { key: "ArrowLeft" }); kiem(s.vi() === 1, "mũi tên trái lùi");
el.dispatch("keydown", { key: "ArrowLeft" }); el.dispatch("keydown", { key: "ArrowLeft" }); kiem(s.vi() === 0, "không lùi quá slide đầu");
chams(el)[6].click(); kiem(s.vi() === 6 && dang(el) === HD.slides[6].tieu_de, "bấm chấm tròn nhảy tới slide");
kiem(chams(el)[6].attrs["aria-current"] === "true" && !("aria-current" in chams(el)[0].attrs), "chấm hiện tại cập nhật");
kiem(el.textContent.includes(BANG.game3.tieu_chi[0].moc["1"]), "slide bảng mốc hiện chữ lấy từ rating_guide.json");
kiem(el.textContent.includes(tt.slide_so.replace("{i}", "7").replace("{tong}", "10")), "hiện 'Slide 7/10'");
el.dispatch("touchstart", { touches: [{ clientX: 300 }] }); el.dispatch("touchend", { changedTouches: [{ clientX: 120 }] }); kiem(s.vi() === 7, "vuốt trái sang slide sau");
el.dispatch("touchstart", { touches: [{ clientX: 100 }] }); el.dispatch("touchend", { changedTouches: [{ clientX: 280 }] }); kiem(s.vi() === 6, "vuốt phải lùi lại");
el.dispatch("touchstart", { touches: [{ clientX: 100 }] }); el.dispatch("touchend", { changedTouches: [{ clientX: 110 }] }); kiem(s.vi() === 6, "vuốt ngắn thì không chuyển");
s.den(9); kiem(nut(el, tt.xong) !== undefined && !nut(el, tt.sau), "slide cuối: nút Sau thành Xong");
kiem(doi[doi.length - 1] === 9, "khiDoi báo slide cuối");
const truocXong = xong; nut(el, tt.xong).click(); kiem(xong === truocXong + 1, "bấm Xong gọi khiXong");
nut(el, tt.xem_lai).click(); kiem(s.vi() === 0, "Xem lại từ đầu về slide 1");
nut(el, tt.bo_qua).click(); kiem(boQua === 1, "Bỏ qua gọi khiBoQua");
const khongBoQua = SM.slide({ t: tt, nhan: "y", slides: slides.slice(0, 2) });
kiem(!nut(khongBoQua.el, tt.bo_qua), "không truyền khiBoQua thì không có nút Bỏ qua");

// --- nội dung đúng chữ ---
const toanBo = slides.map((x) => x.tieu_de).join("|");
for (const t of ["Chào bạn, cảm ơn bạn đã giúp SparkMind", "Bạn sẽ chấm hai phần", "Quy tắc chung", "Phần 1: bạn sẽ thấy gì", "Phần 1: chọn nhóm thế nào",
  "Phần 2: bạn sẽ thấy gì", "Bảng mốc điểm", "Ví dụ minh họa (không phải bài thật)", "Cách dùng trang chấm", "Bảo mật và đạo đức"]) kiem(toanBo.includes(t), "có tiêu đề slide: " + t);
s.den(7);
kiem(el.textContent.includes("Giảm rác thải nhựa trong căng tin trường.") && el.textContent.includes("Gợi ý: Thêm ý mới 1, Khác bản gốc 1, Khả thi 5") && el.textContent.includes("Gợi ý: Thêm ý mới 3, Khác bản gốc 4, Khả thi 1"), "slide ví dụ có tình huống và gợi ý điểm");
s.den(3); kiem(el.textContent.includes(BANG.game1.nhom[7].ten) && el.textContent.includes("Không chấm được"), "slide Phần 1 hiện bảng nhóm A–H và X từ rating_guide.json");
ketThuc();
