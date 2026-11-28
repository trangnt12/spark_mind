// Chạy ô chọn nhiều người chấm (web/admin/js/dom.js + rating-nguoi-cham.js) trên DOM giả.
// Dùng: node nguoi_cham_dom_test.js <thư mục web/admin> <mau_cham dạng JSON>
const fs = require("fs");
const path = require("path");
const { taoMoiTruong, boKiem } = require("./fake_dom");
const [, , thuMuc, uiJson] = process.argv;
const T = JSON.parse(uiJson);
const { kiem, ketThuc } = boKiem();
const ma = (f) => fs.readFileSync(path.join(thuMuc, "js", f), "utf-8");

const RATERS = ["cham1", "cham2", "Đạt", "lan"];
const mt = taoMoiTruong({ ids: [], api: {} });
(0, eval)(ma("dom.js") + "\n" + ma("rating-nguoi-cham.js"));
const SM = global.window.SM;

const tim = (goc, f) => goc.find(f);
const dong = (goc) => tim(goc, (n) => n.attrs.role === "option");
const nut = (goc, chu) => tim(goc, (n) => n.tag === "button" && n.textContent === chu)[0];
const chips = (goc) => tim(goc, (n) => (n.attrs.class || "").split(" ").includes("cnc-chip"));
const o = (goc) => tim(goc, (n) => n.attrs.role === "combobox")[0];
const ds = (goc) => tim(goc, (n) => n.attrs.role === "listbox")[0];
const go = (goc, chu) => { o(goc).value = chu; o(goc).dispatch("input"); };
const phim = (goc, key) => o(goc).dispatch("keydown", { key });
const moi = (daChon, la = []) => { const lan = []; const r = SM.chonNguoiCham.dung(T, RATERS, daChon, la, (d) => lan.push(d)); return { r, goc: r.el, lan }; };
const nho = () => new Promise((x) => setTimeout(x, 20));

(async () => {
  // --- dựng ban đầu: không bao giờ hiện "[object", đủ vai trò và thuộc tính trợ năng ---
  let { r, goc, lan } = moi([]);
  kiem(!goc.textContent.includes("[object"), "không có chuỗi [object");
  kiem(o(goc).attrs["aria-expanded"] === "false" && o(goc).attrs["aria-controls"] === ds(goc).attrs.id, "combobox đóng, trỏ tới listbox");
  kiem(ds(goc).attrs["aria-multiselectable"] === "true", "listbox cho chọn nhiều");
  kiem(dong(goc).length === 4 && dong(goc).every((d) => d.attrs["aria-selected"] === "false"), "4 dòng, chưa chọn dòng nào");
  kiem(goc.textContent.includes(T.chon_de_trong), "còn dòng 'Không chọn ai = mọi người chấm'");
  kiem(JSON.stringify(r.lay()) === "[]", "chưa chọn thì gửi danh sách rỗng");

  // --- mở bằng bấm vào ô, lọc không phân biệt hoa thường và dấu ---
  tim(goc, (n) => (n.attrs.class || "").includes("cnc-khung"))[0].dispatch("mousedown");
  kiem(o(goc).attrs["aria-expanded"] === "true", "bấm vào ô thì mở danh sách");
  go(goc, "CHAM"); kiem(dong(goc).length === 2, "lọc CHAM (hoa) ra 2 dòng");
  go(goc, "dat"); kiem(dong(goc).length === 1 && dong(goc)[0].textContent.includes("Đạt"), "gõ 'dat' không dấu ra Đạt");
  go(goc, "zzz"); kiem(dong(goc).length === 0 && goc.textContent.includes(T.chon_khong_khop), "không khớp thì báo không có ai");
  go(goc, ""); kiem(dong(goc).length === 4, "xóa chữ thì hiện lại đủ");

  // --- chọn và bỏ chọn bằng bấm: danh sách vẫn mở, chip xuất hiện ---
  dong(goc)[1].click(); dong(goc)[3].click();
  kiem(r.lay().join() === "cham2,lan", "chọn 2 người, thứ tự theo danh sách: " + r.lay());
  kiem(chips(goc).length === 2 && chips(goc)[0].textContent.includes("cham2"), "hiện 2 chip");
  kiem(dong(goc)[1].attrs["aria-selected"] === "true" && dong(goc)[1].textContent.includes("✓"), "dòng đã chọn có dấu tick");
  kiem(o(goc).attrs["aria-expanded"] === "true", "chọn xong danh sách không tự đóng");
  kiem(lan[lan.length - 1].join() === "cham2,lan", "khiDoi nhận đúng danh sách");
  dong(goc)[1].click(); kiem(r.lay().join() === "lan" && chips(goc).length === 1, "bấm lần nữa thì bỏ chọn");

  // --- nút × trên chip ---
  const x = tim(chips(goc)[0], (n) => n.tag === "button")[0];
  kiem(x.attrs["aria-label"] === T.chon_bo_ten.replace("{ten}", "lan"), "nút × có nhãn đọc được");
  x.click(); kiem(r.lay().length === 0 && chips(goc).length === 0, "bấm × bỏ được chip");

  // --- chọn tất cả / bỏ chọn tất cả ---
  nut(goc, T.chon_tat_ca).click(); kiem(r.lay().length === 4 && chips(goc).length === 4, "Chọn tất cả");
  kiem(JSON.stringify(r.lay()) === JSON.stringify(RATERS), "giá trị gửi lên là đúng danh sách username");
  nut(goc, T.bo_chon).click(); kiem(r.lay().length === 0 && chips(goc).length === 0, "Bỏ chọn tất cả");

  // --- bàn phím ---
  ({ r, goc } = moi([]));
  phim(goc, "ArrowDown"); kiem(o(goc).attrs["aria-expanded"] === "true", "mũi tên xuống mở danh sách");
  kiem(o(goc).attrs["aria-activedescendant"] === dong(goc)[0].attrs.id, "mở bằng mũi tên thì tô dòng đầu");
  phim(goc, "ArrowDown"); kiem(o(goc).attrs["aria-activedescendant"] === dong(goc)[1].attrs.id, "mũi tên xuống đi tới dòng kế");
  phim(goc, "Enter"); kiem(r.lay().join() === "cham2", "Enter chọn dòng đang tô");
  phim(goc, "ArrowUp"); phim(goc, " "); kiem(r.lay().join() === "cham1,cham2", "Space chọn dòng đang tô khi ô chưa có chữ");
  phim(goc, "ArrowUp"); kiem(o(goc).attrs["aria-activedescendant"] === dong(goc)[3].attrs.id, "mũi tên lên từ dòng đầu quay vòng xuống cuối");
  phim(goc, "Backspace"); kiem(r.lay().join() === "cham1", "Backspace khi ô trống bỏ chip cuối");
  go(goc, "la"); phim(goc, "Enter"); kiem(r.lay().join() === "cham1,lan", "gõ lọc rồi Enter chọn dòng đầu của kết quả lọc");
  o(goc).value = "x"; phim(goc, "Backspace"); kiem(r.lay().length === 2, "Backspace khi ô có chữ không bỏ chip");
  phim(goc, "Escape"); kiem(o(goc).attrs["aria-expanded"] === "false", "Esc đóng danh sách");
  kiem(!("aria-activedescendant" in o(goc).attrs), "đóng thì không còn dòng đang tô");

  // --- bấm ra ngoài đóng, bấm trong ô thì không đóng ---
  phim(goc, "ArrowDown");
  mt.phat("mousedown", { target: dong(goc)[0] }); kiem(o(goc).attrs["aria-expanded"] === "true", "bấm trong danh sách không đóng");
  mt.phat("mousedown", { target: mt.document.body }); kiem(o(goc).attrs["aria-expanded"] === "false", "bấm ra ngoài thì đóng");

  // --- tên đã lưu không còn hợp lệ: có nhãn, không nằm trong giá trị gửi ---
  ({ r, goc } = moi(["cham1", "da_xoa"], ["da_xoa"]));
  kiem(r.lay().join() === "cham1", "tên không tồn tại bị loại khỏi giá trị gửi");
  kiem(goc.textContent.includes(T.chon_khong_ton_tai.replace("{ten}", "da_xoa")) && !goc.textContent.includes("[object"), "hiện nhãn không tồn tại");
  kiem(chips(goc).filter((c) => c.textContent.includes("cham1")).length === 1, "tên hợp lệ đã lưu hiện thành chip");

  // --- chưa có người chấm nào ---
  const trong = SM.chonNguoiCham.dung(T, [], [], [], null);
  kiem(trong.el.textContent.includes(T.chon_chua_co) && trong.lay().length === 0, "chưa có rater thì báo, không có ô chọn");

  // --- hàm công khai: tải danh sách từ API ---
  SM.api = () => Promise.resolve({ ok: true, data: { raters: RATERS } });
  const w = SM.chonNguoiCham(T, ["lan", "da_xoa"], null);
  kiem(w.lay().join() === "lan,da_xoa", "trước khi tải xong, giữ nguyên danh sách đã lưu");
  await nho();
  kiem(dong(w.el).length === 4 && !w.el.textContent.includes("[object"), "tải xong hiện 4 dòng, không có [object");
  kiem(w.lay().join() === "lan" && chips(w.el).filter((c) => !c.attrs.class.includes("cnc-sai")).length === 1, "tải xong: chip 'lan', tên sai bị loại");
  kiem(JSON.stringify({ raters: w.lay() }) === '{"raters":["lan"]}', "thân gửi lên server đúng");

  SM.api = () => Promise.resolve({ ok: false, ma: "x" }); SM.chuLoi = () => "Lỗi tải";
  const hong = SM.chonNguoiCham(T, [], null); await nho();
  kiem(hong.el.textContent.includes("Lỗi tải") && hong.lay().length === 0, "lỗi tải thì báo lỗi");
  ketThuc();
})();
