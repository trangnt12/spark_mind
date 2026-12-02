// Chạy khung "Xem câu trả lời của mã" (web/admin/js/modal-tra-loi-ma.js) trên DOM giả, với JSON THẬT do server trả (test_admin_codes_view.py chuẩn bị).
// Dùng: node modal_tra_loi_ma_dom_test.js <thư mục web/admin> <admin_ui.json> <file JSON câu trả lời> <chuỗi cần KHÔNG xuất hiện, cách nhau bằng |>
const fs = require("fs");
const path = require("path");
const { taoMoiTruong, boKiem } = require("./fake_dom");
const [, , thuMuc, uiFile, duLieuFile, camChuoi] = process.argv;
const UI = JSON.parse(fs.readFileSync(uiFile, "utf-8")), D = JSON.parse(fs.readFileSync(duLieuFile, "utf-8"));
const CAM = camChuoi.split("|").filter(Boolean);
const { kiem, ketThuc } = boKiem();
const ma = (f) => fs.readFileSync(path.join(thuMuc, "js", f), "utf-8");
const cho = () => new Promise((r) => setTimeout(r, 10));

const mt = taoMoiTruong({ ids: [], api: {} });
(0, eval)(ma("dom.js") + "\n" + ma("modal-tra-loi-ma.js"));
const SM = global.window.SM;
SM.ui = UI;
SM.chuLoi = (m) => "LOI:" + m;
let goi = [], tra = { ok: true, data: D };
SM.api = (pt, url) => { goi.push({ pt, url }); return Promise.resolve(tra); };

(async () => {
  const nutMo = global.document.createElement("button");
  const m = SM.trang.moXemTraLoiMa("64b7f0f0f0f0f0f0f0f0f0f0", nutMo);
  const hop = m.el.find((n) => n.attrs.role === "dialog")[0];
  kiem(hop && hop.attrs["aria-modal"] === "true" && global.document.activeElement.textContent === UI.xem_ma.dong, "khung là dialog, tiêu điểm vào nút Đóng");
  kiem(goi.length === 1 && goi[0].pt === "GET" && goi[0].url === "/api/admin/codes/64b7f0f0f0f0f0f0f0f0f0f0/answers", "gọi đúng endpoint chỉ-admin");
  await cho();
  const chu = m.el.textContent;
  kiem([D.ma, UI.xem_ma.form_b, UI.xem_ma.tu_danh_gia, UI.xem_ma.game1, UI.xem_ma.game2, UI.xem_ma.game3, "g3_t1", "g3_t2"].every((c) => chu.includes(c)), "hiện mã, form B, C1–C5, game 1, 2, 3 (g3_t1, g3_t2)");
  kiem(chu.includes(UI.xem_ma.rieng_tu) && D.co.every((c) => chu.includes(c)) && chu.includes(UI.du_lieu.nhan[D.nhan]), "có ghi chú riêng tư, các cờ và nhãn dữ liệu");
  kiem(["B4.1", "C1", "Điểm", "làm bàn"].every((c) => chu.includes(c)), "có nhãn tiếng Việt của câu hỏi và nội dung ý của game 1");
  kiem(CAM.every((c) => !chu.includes(c)), "khung không hiện các chuỗi bị cấm (participant_id, email, số điện thoại, IP...): " + CAM.filter((c) => chu.includes(c)));
  kiem(!chu.includes("[object") && !chu.includes("undefined"), "không có [object hay undefined");
  // đóng bằng Esc: khung biến mất, tiêu điểm về nút mắt
  hop.dispatch("keydown", { key: "Escape" });
  kiem(global.document.body.kids.indexOf(m.el) < 0 && global.document.activeElement === nutMo, "Esc đóng khung và trả tiêu điểm về nút mắt");
  // lỗi tải: báo lỗi, không vỡ
  tra = { ok: false, ma: "forbidden" };
  const m2 = SM.trang.moXemTraLoiMa("x", nutMo); await cho();
  kiem(m2.el.textContent.includes("LOI:forbidden"), "lỗi quyền thì hiện thông báo lỗi");
  m2.el.find((n) => n.tag === "button" && n.textContent === UI.xem_ma.dong)[0].click();
  kiem(global.document.body.kids.indexOf(m2.el) < 0, "nút Đóng đóng khung");
  ketThuc();
})();
