// Chạy giao diện chấm BÀI của người chấm trên DOM giả: logic thuần (rate-bai.js), bộ đo giờ từng mục (rate-do-gio.js), ô chấm (rate-muc.js),
// trang chấm một bài (page-rate.js: Lưu, Lưu và bài tiếp theo, Bài trước, lỗi lưu, cảnh báo rời trang), danh sách bài (page-rate-list.js) và bộ slide hướng dẫn.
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
(0, eval)(["dom.js", "charts.js", "rating-chung.js", "rate-bai.js", "rate-do-gio.js", "rate-bang.js", "rate-slide.js", "rate-chu-de.js", "rate-home-bieu-do.js", "page-rate-home.js", "page-rate-guide.js", "rate-noi-dung-hd.js", "rate-ngan-keo.js", "rate-muc.js", "page-rate.js", "page-rate-list.js"].map(ma).join("\n"));
const SM = global.window.SM;
SM.ui = UI;
SM.chuLoi = (m) => "LOI:" + m;

const tim = (goc, f) => goc.find(f);
const nut = (goc, chu) => tim(goc, (n) => n.tag === "button" && n.textContent === chu)[0];
const chams = (goc) => tim(goc, (n) => (n.attrs.class || "").includes("slide-cham-nut"));
const dang = (goc) => tim(goc, (n) => n.tag === "h2" && (n.attrs.class || "").includes("slide-tieu-de"))[0].textContent;
const cho = () => new Promise((r) => setTimeout(r, 10));

// --- logic thuần của bài ---
const B = SM.rateBai;
const ds = [{ bai_ma: "B-1", trang_thai: "xong" }, { bai_ma: "B-2", trang_thai: "chua" }, { bai_ma: "B-3", trang_thai: "dang_do" }, { bai_ma: "B-4", trang_thai: "chua" }];
kiem(B.loc(ds, "chua").map((b) => b.bai_ma).join() === "B-2,B-4", "lọc Chưa chấm giữ thứ tự bài");
kiem(B.loc(ds, "tat_ca").length === 4 && B.loc(ds, "xong").length === 1 && B.loc(ds, "dang_do")[0].bai_ma === "B-3", "lọc Tất cả, Xong, Đang dở");
kiem(JSON.stringify(B.dem(ds)) === '{"tat_ca":4,"chua":2,"dang_do":1,"xong":1}', "đếm trạng thái bài");
const muc = [{ game: 1, item_code: "G1-1" }, { game: 1, item_code: "G1-2" }, { game: 3, item_code: "G3-1" }];
const ph = B.chiaPhan(muc);
kiem(ph.p1.length === 2 && ph.p2.length === 1 && ph.p2[0].item_code === "G3-1", "chia Phần 1 (game 1) và Phần 2 (game 3)");
kiem(B.khoaDiem(1, BANG).join() === "nhom" && B.khoaDiem(3, BANG).join() === "them_y_moi,khac_goc,kha_thi", "khóa điểm lấy từ rating_guide.json");
kiem(B.duDiem(["nhom"], { nhom: "A" }) && !B.duDiem(["nhom"], {}) && B.duDiem(["a", "b"], { a: 1, b: "X" }) && !B.duDiem(["a", "b"], { a: 1 }), "đủ điểm: X cũng là một giá trị, thiếu ô thì chưa đủ");

// --- bộ đo giờ từng mục ---
let gio = 0, an = false;
const dg = SM.rateDoGio({ now: () => gio, an: () => an });
dg.chon("a"); gio += 10000; dg.chon("b"); gio += 5000;
kiem(dg.giay("a") === 10 && dg.giay("b") === 5, "giờ tính cho mục đang được chú ý");
an = true; mt.phat("visibilitychange", {}); gio += 60000; an = false; mt.phat("visibilitychange", {}); gio += 2000;
kiem(dg.giay("b") === 7, "lúc ẩn tab không tính giờ (5 + 2 giây, không có 60 giây ẩn): " + dg.giay("b"));
dg.tru("b", 7); kiem(dg.giay("b") === 0, "trừ giờ đã gửi thành công");
dg.xong();

// --- bảng từ rating_guide.json ---
const bn = SM.rateBang.nhom(BANG.game1, UI.rate_guide);
kiem(tim(bn, (n) => n.tag === "tr").length === 1 + 9, "bảng nhóm: đầu bảng + A–H + X");
kiem(BANG.game1.nhom.every((n) => bn.textContent.includes(n.ten) && bn.textContent.includes(n.vi_du)), "bảng nhóm có đủ chữ từ rating_guide.json");
const bm = SM.rateBang.moc(BANG.game3);
kiem(BANG.game3.tieu_chi.every((c) => bm.textContent.includes(c.moc["1"]) && bm.textContent.includes(c.moc["5"])), "bảng mốc có đủ chữ từ rating_guide.json");

// --- trang chấm một bài ---
let goi = [], traLoi = {}, thoiGian = { now: 0 };
const apiGoc = SM.rateDoGio;
SM.rateDoGio = () => apiGoc({ now: () => thoiGian.now, an: () => false });
SM.api = (pt, url, body) => { goi.push({ pt, url, body }); const r = traLoi[pt + " " + url]; return Promise.resolve(typeof r === "function" ? r(body) : r); };
const baiMau = (kt) => Object.assign({ bai_ma: "B-0002", vi_tri: 2, tong_bai: 5, locked: false, trang_thai: "chua", truoc_ma: "B-0001", sau_ma: "B-0003", muc: [
  { item_code: "G1-0001", game: 1, noi_dung: { do_vat: "Viên gạch", cong_dung: "xếp bồn hoa" }, rating: null },
  { item_code: "G1-0002", game: 1, noi_dung: { do_vat: "Viên gạch", cong_dung: "kê chân bàn" }, rating: { diem: { nhom: "C" }, ghi_chu: "ok", hoan_tat: true } },
  { item_code: "G3-0001", game: 3, noi_dung: { tinh_huong: "Rác nhựa", ai_goc: "Đặt thùng rác", y_tuong: "Giảm giá cốc riêng" }, rating: null },
  { item_code: "G3-0002", game: 3, noi_dung: { tinh_huong: "Học nhóm", ai_goc: "Lập nhóm chat", y_tuong: "Bảng phân công" }, rating: null }] }, kt);
const moTrang = async (d) => {
  goi = []; traLoi = { "GET /api/rate/guide": { ok: true, data: BANG }, "GET /api/rate/bai/B-0002": { ok: true, data: d || baiMau() } };
  location.hash = "#/rate/B-0002";
  const goc = new (global.document.createElement("div").constructor)("div", mt);
  SM.trang.chamBai(goc);
  await cho(); await cho(); await cho();
  return goc;
};
const o = (goc, id) => tim(goc, (n) => n.attrs.id === id)[0];
const chonO = (goc, id, v) => { const s = o(goc, id); s.value = v; s.dispatch("change"); };
const dien = (goc) => { chonO(goc, "o-G1-0001", "B"); ["them_y_moi", "khac_goc", "kha_thi"].forEach((k) => ["G3-0001", "G3-0002"].forEach((m) => chonO(goc, `o-${m}-${k}`, "4"))); };

(async () => {
  let goc = await moTrang();
  kiem(goc.textContent.includes("Bài 2 / 5") && goc.textContent.includes(UI.cham_bai.phan1) && goc.textContent.includes(UI.cham_bai.phan2), "tiêu đề Bài 2 / 5 và hai khối Phần 1, Phần 2");
  kiem(goc.textContent.includes("Giảm giá cốc riêng") && goc.textContent.includes("Đặt thùng rác") && goc.textContent.includes("Viên gạch"), "hiện ý người chơi, bản gốc AI, đồ vật");
  kiem(["participant", "data_label", "seed", "kappa"].every((c) => !goc.textContent.toLowerCase().includes(c)), "trang không có dữ liệu cấm");
  kiem(o(goc, "o-G1-0002").value === "C", "điểm đã lưu được nạp lại vào ô");
  kiem(tim(goc, (n) => n.tag === "progress")[0].value === 1 && goc.textContent.includes("Đã chấm 1/4 mục"), "tiến độ bài: 1/4 mục");
  kiem(["Bài trước", "Lưu", "Lưu và bài tiếp theo"].every((c) => nut(goc, c)), "thanh dưới có ba nút");
  kiem(nut(goc, "Bảng mốc") !== undefined, "có nút Bảng mốc");
  kiem(tim(goc, (n) => n.tag === "select" && n.attrs.id === "o-G1-0001")[0].kids.length === 1 + 9, "ô nhóm có A–H, X và dòng Chọn…");

  // chấm đủ rồi Lưu và bài tiếp theo: gửi đúng các mục đã đổi, sang bài chưa chấm kế tiếp
  thoiGian.now = 0; dien(goc);
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: true, data: { ok: true, trang_thai: "xong", so_cham: 4, tong_muc: 4, tiep_ma: "B-0004" } };
  kiem(goc.textContent.includes("Đã chấm 4/4 mục"), "tiến độ cập nhật ngay khi chọn đủ");
  nut(goc, "Lưu và bài tiếp theo").click(); await cho();
  const put = goi.find((g) => g.pt === "PUT");
  kiem(put && put.body.muc.length === 3 && put.body.muc.every((m) => m.item_code !== "G1-0002"), "chỉ gửi các mục đã đổi (3 mục), không gửi mục đã có sẵn");
  kiem(put.body.muc.find((m) => m.item_code === "G1-0001").diem.nhom === "B" && put.body.muc.find((m) => m.item_code === "G3-0001").diem.kha_thi === 4, "điểm gửi đúng giá trị (số nguyên cho 1–5)");
  kiem(location.hash === "#/rate/B-0004", "Lưu và bài tiếp theo: sang bài chưa chấm kế tiếp do server trả: " + location.hash);

  // mục chưa chấm đủ: lưu nháp, đánh dấu rõ, cảnh báo một lần rồi mới sang bài sau
  goc = await moTrang(); location.hash = "#/rate/B-0002";
  chonO(goc, "o-G1-0001", "A"); chonO(goc, "o-G3-0001-them_y_moi", "2");
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: true, data: { ok: true, trang_thai: "dang_do", so_cham: 2, tong_muc: 4, tiep_ma: "B-0003" } };
  nut(goc, "Lưu và bài tiếp theo").click(); await cho();
  kiem(goi.filter((g) => g.pt === "PUT").length === 1 && location.hash === "#/rate/B-0002", "bài chưa đủ: đã lưu nháp nhưng ở lại bài");
  kiem(goc.textContent.includes("Còn 2 mục chưa chấm đủ"), "hiện cảnh báo số mục chưa đủ");
  const dau = tim(goc, (n) => (n.attrs.class || "").includes("chua-du"));
  kiem(dau.length === 2 && dau.every((n) => n.attrs["data-ma"] === "G3-0001" || n.attrs["data-ma"] === "G3-0002"), "mục chưa đủ được đánh dấu rõ");
  nut(goc, "Lưu và bài tiếp theo").click(); await cho();
  kiem(location.hash === "#/rate/B-0003", "bấm lần nữa mới sang bài sau");

  // hết bài chưa chấm: về danh sách và báo đã xong
  goc = await moTrang(); location.hash = "#/rate/B-0002"; dien(goc);
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: true, data: { ok: true, trang_thai: "xong", so_cham: 4, tong_muc: 4, tiep_ma: null } };
  nut(goc, "Lưu và bài tiếp theo").click(); await cho();
  kiem(location.hash === "#/rate" && sessionStorage.getItem("sm_rate_xong_het") === "1", "không còn bài chưa chấm: về danh sách và báo đã xong");

  // lưu thất bại: báo lỗi, ở lại bài, không mất điểm đã chọn
  goc = await moTrang(); location.hash = "#/rate/B-0002"; dien(goc);
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: false, ma: "mang" };
  nut(goc, "Lưu và bài tiếp theo").click(); await cho();
  kiem(location.hash === "#/rate/B-0002" && goc.textContent.includes(UI.cham_bai.loi_luu) && goc.textContent.includes("LOI:mang"), "lưu hỏng: ở lại và báo lỗi");
  kiem(o(goc, "o-G1-0001").value === "B", "điểm đã chọn vẫn còn khi lưu hỏng");

  // chặn rời trang khi chưa lưu
  const roi = mt.ham.beforeunload; let chan = 0;
  kiem(typeof roi === "function", "có cảnh báo rời trang khi mở bài");
  roi({ preventDefault() { chan++; } });
  kiem(chan === 1, "còn điểm chưa lưu: cảnh báo rời trang");
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: true, data: { ok: true, trang_thai: "xong", so_cham: 4, tong_muc: 4, tiep_ma: null } };
  nut(goc, "Lưu").click(); await cho();
  roi({ preventDefault() { chan++; } });
  kiem(chan === 1 && goc.textContent.includes(UI.cham_bai.da_luu), "đã lưu: hết cảnh báo, hiện Đã lưu");

  // Bài trước: lưu nháp thay đổi rồi sang bài trước; bài đầu thì khóa nút
  goc = await moTrang(); location.hash = "#/rate/B-0002";
  chonO(goc, "o-G1-0001", "D");
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: true, data: { ok: true, trang_thai: "dang_do", so_cham: 2, tong_muc: 4, tiep_ma: "B-0001" } };
  nut(goc, "Bài trước").click(); await cho();
  kiem(goi.some((g) => g.pt === "PUT") && location.hash === "#/rate/B-0001", "Bài trước: tự lưu nháp rồi sang bài trước");
  goc = await moTrang(baiMau({ truoc_ma: null }));
  kiem(nut(goc, "Bài trước").disabled, "bài đầu: nút Bài trước bị khóa");

  // thời gian ghi cho từng mục (gửi giây của chính mục đó)
  goc = await moTrang(); location.hash = "#/rate/B-0002";
  thoiGian.now = 0; chonO(goc, "o-G1-0001", "B");
  thoiGian.now = 8000; o(goc, "o-G3-0001-them_y_moi").dispatch("focusin");
  tim(goc, (n) => n.attrs["data-ma"] === "G3-0001")[0].dispatch("focusin");
  chonO(goc, "o-G3-0001-them_y_moi", "3"); thoiGian.now = 20000;
  traLoi["PUT /api/rate/bai/B-0002"] = { ok: true, data: { ok: true, trang_thai: "dang_do", so_cham: 2, tong_muc: 4, tiep_ma: null } };
  nut(goc, "Lưu").click(); await cho();
  const gs = goi.find((g) => g.pt === "PUT").body.muc;
  const giay = (m) => gs.find((x) => x.item_code === m).thoi_gian_cham_giay;
  kiem(giay("G1-0001") === 8 && giay("G3-0001") === 12, "giây ghi riêng từng mục: " + gs.map((x) => x.item_code + "=" + x.thoi_gian_cham_giay));

  // đợt đã khóa: không sửa được
  goc = await moTrang(baiMau({ locked: true }));
  kiem(o(goc, "o-G1-0001").disabled && nut(goc, "Lưu").disabled && goc.textContent.includes(UI.cham_bai.da_khoa), "đợt khóa: ô và nút Lưu bị khóa, có thông báo");

  // bài không tồn tại: báo lỗi và có đường về danh sách
  goi = []; traLoi = { "GET /api/rate/guide": { ok: true, data: BANG }, "GET /api/rate/bai/B-0002": { ok: false, ma: "bai_khong_co" } };
  const goc2 = new (global.document.createElement("div").constructor)("div", mt);
  SM.trang.chamBai(goc2); await cho(); await cho(); await cho();
  kiem(goc2.textContent.includes(UI.cham_bai.khong_bai) && goc2.textContent.includes(UI.cham_bai.ve_danh_sach), "bài không có: thông báo và nút về danh sách");

  // --- danh sách bài ---
  const dsBai = ["chua", "dang_do", "xong", "chua"].map((tt, i) => ({ bai_ma: "B-000" + (i + 1), dot: "d", vi_tri: i + 1, so_y1: 5, so_bai2: 2, tong_muc: 7, so_cham: tt === "xong" ? 7 : (tt === "dang_do" ? 3 : 0), trang_thai: tt }));
  traLoi = { "GET /api/rate/bai": { ok: true, data: { bai: dsBai, tong: 4, xong: 1, dang_do: 1, chua: 2, tiep_ma: "B-0001" } } };
  sessionStorage.removeItem("sm_rate_loc");
  const gl = new (global.document.createElement("div").constructor)("div", mt);
  SM.trang.danhSachBai(gl); await cho(); await cho();
  const hang = tim(gl, (n) => (n.attrs.class || "").includes("hang-bai"));
  kiem(hang.length === 4 && hang.map((n) => n.find((x) => x.tag === "strong")[0].textContent).join() === "B-0001,B-0002,B-0003,B-0004", "danh sách đủ 4 bài theo thứ tự");
  kiem(["Mã bài", "Số ý Phần 1", "Số bài Phần 2", "Trạng thái", "Tiến độ"].every((c) => gl.textContent.includes(c)), "đủ các cột");
  kiem(hang[1].textContent.includes("Đang dở") && hang[1].textContent.includes("3/7 mục") && hang[2].textContent.includes("Xong") && hang[0].textContent.includes("Chưa chấm"), "trạng thái và tiến độ từng bài");
  hang[1].click(); kiem(location.hash === "#/rate/B-0002", "bấm cả hàng mở bài");
  kiem(["Tất cả (4)", "Chưa chấm (2)", "Đang dở (1)", "Xong (1)"].every((c) => nut(gl, c)), "bộ lọc nhanh có số bài");
  nut(gl, "Chưa chấm (2)").click();
  kiem(tim(gl, (n) => (n.attrs.class || "").includes("hang-bai")).length === 2 && sessionStorage.getItem("sm_rate_loc") === "chua", "lọc Chưa chấm còn 2 bài và được nhớ");
  traLoi = { "GET /api/rate/bai": { ok: true, data: { bai: [], tong: 0, xong: 0, dang_do: 0, chua: 0, tiep_ma: null } } };
  const gt = new (global.document.createElement("div").constructor)("div", mt);
  SM.trang.danhSachBai(gt); await cho(); await cho();
  kiem(gt.textContent.includes("Chưa có bài nào được giao cho bạn"), "chưa được giao bài: có thông báo");

  await slideTest();
  ketThuc();
})();

// --- slide ---
async function slideTest() {
  const tt = UI.rate_guide;
  const slides = HD.slides.map((s) => ({ id: s.id, tieu_de: s.tieu_de, noi_dung: SM.noiDungHuongDan.cuaSlide(s, BANG, tt) }));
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
  const toanBo = slides.map((x) => x.tieu_de).join("|");
  for (const t of ["Chào bạn, cảm ơn bạn đã giúp SparkMind", "Bạn chấm theo từng bài", "Quy tắc chung", "Phần 1: xếp công dụng vào nhóm", "Phần 1: chọn nhóm thế nào",
    "Phần 2: chấm điểm ý tưởng", "Bảng mốc điểm", "Ví dụ minh họa (không phải bài thật)", "Cách dùng trang chấm", "Bảo mật và đạo đức"]) kiem(toanBo.includes(t), "có tiêu đề slide: " + t);
  s.den(7);
  kiem(el.textContent.includes("Giảm rác thải nhựa trong căng tin trường.") && el.textContent.includes("Gợi ý: Thêm ý mới 1, Khác bản gốc 1, Khả thi 5") && el.textContent.includes("Gợi ý: Thêm ý mới 3, Khác bản gốc 4, Khả thi 1"), "slide ví dụ có tình huống và gợi ý điểm");
  s.den(3); kiem(el.textContent.includes(BANG.game1.nhom[7].ten) && el.textContent.includes("Không chấm được"), "slide Phần 1 hiện bảng nhóm A–H và X từ rating_guide.json");
  // --- giao diện slide mới: thẻ lớn, hình minh họa, màu theo chủ đề, thanh tiến độ, quy tắc có biểu tượng, bảng màu, ví dụ ba thẻ ---
  const lop = (n, c) => (n.attrs.class || "").split(" ").includes(c);
  const the = (goc, c) => tim(goc, (n) => lop(n, c));
  s.den(0); const mauDau = el.attrs.class;
  kiem(/mau-xanh/.test(mauDau) && the(el, "hinh-mh").length === 1, "slide chào: màu xanh và có hình minh họa SVG");
  const tt0 = the(el, "slide-thanh")[0];
  kiem(tt0.attrs.value === "1" && tt0.attrs.max === "10", "thanh tiến độ slide 1/10");
  s.den(2); kiem(/mau-do/.test(el.attrs.class) && el.attrs.class !== mauDau, "slide quy tắc đổi màu nhấn khác slide chào");
  kiem(the(el, "hd-ds-dau").length === 8 && the(el, "hd-cam").length === 3 && the(el, "hd-nen").length === 5, "quy tắc: 8 dòng có biểu tượng, 3 dấu cấm (Không...) và 5 dấu tích: " + [the(el, "hd-ds-dau").length, the(el, "hd-cam").length, the(el, "hd-nen").length, dang(el)]);
  kiem(the(el, "hd-ds-dau").every((n) => tim(n, (x) => x.tag === "svg").length === 1), "mỗi quy tắc có một biểu tượng SVG");
  kiem(tim(el, (n) => n.tag === "progress")[0].attrs.value === "3", "thanh tiến độ cập nhật 3/10");
  s.den(3); kiem(the(el, "huy-hieu-nhom").length === 9 && the(el, "bang-nhom").length === 1, "bảng nhóm: 9 huy hiệu nhóm (A–H, X)");
  s.den(6); kiem(tim(el, (n) => n.tag === "th" && n.attrs["data-diem"]).length === 5 && tim(el, (n) => n.tag === "td" && n.attrs["data-diem"] === "3").length === 3, "bảng mốc có cột 1–5 để tô nổi 1/3/5");
  s.den(7); kiem(the(el, "hd-y-tuong").length === 3 && the(el, "huy-hieu").length === 9 && the(el, "hd-luoi-y").length === 1, "ví dụ: ba thẻ A, B, C, mỗi thẻ ba huy hiệu điểm");
  kiem(the(the(el, "huy-hieu")[0], "huy-hieu").length === 1 && el.textContent.includes(tt.diem_them_y) && el.textContent.includes(tt.diem_khac) && el.textContent.includes(tt.diem_kha_thi), "huy hiệu có tên ba tiêu chí");

  // --- đọc toàn bộ: mục lục bên trái, khối có tiêu đề và biểu tượng ---
  traLoi = { "GET /api/rate/rater-guide": { ok: true, data: { huong_dan: HD, bang: BANG } }, "GET /api/rate/home": { ok: true, data: { tb_giay: 100, con_lai_giay: 200 } },
    "POST /api/rate/guide-seen": { ok: true, data: {} } };
  const gd = new (global.document.createElement("div").constructor)("div", mt);
  SM.trang.huongDan(gd, "doc"); await cho(); await cho(); await cho();
  const mucLuc = the(gd, "hd-muc-luc")[0];
  kiem(mucLuc && tim(mucLuc, (n) => n.tag === "button").length === 11, "mục lục có 11 mục (10 slide + thời gian)");
  kiem(the(gd, "hd-muc").length === 11 && the(gd, "hd-muc-icon").length === 11, "11 khối, mỗi khối có biểu tượng và tiêu đề");
  kiem(the(gd, "hd-doc-het").length === 1 && the(gd, "hd-doc-het")[0].kids[0] === mucLuc, "mục lục là cột đầu của bố cục (dính bên trái trên màn rộng)");

}
