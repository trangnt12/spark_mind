// Trang kết quả dùng chung cho demo và nghiên cứu. Dùng lại h(), hienThi(), tieuDe()... của app.js.
// Mọi chữ lấy từ /api/content/results-ui (tt.kq) và /api/content/form-b (tt.fb); file này không viết cứng chữ.
// Không khen/chê, không gắn nhãn "yếu/giỏi". Gợi ý thói quen chỉ để tham khảo (kq.goi_y từ máy chủ), không khẳng định nhân quả.
"use strict";

// ---------- Tính số hiển thị ----------

/** Điểm dự đoán -> khoảng "điểm ± sai số", cắt trong 0–100, làm tròn số nguyên. */
function khoangDiem(diem, saiSo) {
  return { tu: Math.round(Math.max(0, diem - saiSo)), den: Math.round(Math.min(100, diem + saiSo)) };
}

/** Xác suất (0–1) làm tròn tới 5%. */
function lam5(xacSuat) {
  return Math.round(xacSuat * 20) * 5;
}

/** Thay {dung} và {sai_so_noi} trong chữ bằng số ở results_ui.json (so_mo_hinh): NƠI DUY NHẤT ghi số của mô hình. */
function thaySo(chu) {
  const s = tt.kq.so_mo_hinh;
  return chu.replace("{dung}", s.dung_tren_10).replace("{sai_so_noi}", s.sai_so_noi);
}

// ---------- a. Mức tự đánh giá dự đoán: thanh 3 đoạn ----------

function theMuc(kq) {
  const u = tt.kq;
  const doan = Object.keys(u.ten_muc).map((m) => h("div", { class: "doan" + (m === kq.muc ? " chon" : "") },
    h("span", { class: "do tuong-chay" }), h("small", {}, u.ten_ngan[m])));   // nhãn ngắn để nằm trên 1 dòng trong cột hẹp
  // Thứ bậc chữ: nhãn nhỏ -> kết quả to -> thanh -> một câu mô tả -> ghi chú nhỏ mờ ở cuối
  return h("div", { class: "the the-kq" }, h("h2", { class:   "nhan-the" }, u.nhan_muc),
    h("p", { class: "so-lon" }, u.ten_muc[kq.muc]),
    h("div", { class: "thanh-muc", role: "img", "aria-label": u.ten_muc[kq.muc] }, doan),
    // h("p", { class: "mo-ta muc-tu-danh-gia-mo-ta" }, u.mo_ta_muc[kq.muc]),
    h("p", { class: "ghi-nho" }, u.ghi_chu_muc));   // dòng nhỏ nhắc đây chỉ là ước lượng
}

// ---------- b. Điểm ước lượng dưới dạng khoảng ----------

function theDiem(kq) {
  const u = tt.kq, k = khoangDiem(kq.diem_du_doan, u.so_mo_hinh.sai_so_diem);
  const dai = h("span", { class: "khoang tuong-chay", style: `--tu:${k.tu}%;--den:${k.den}%` });
  const chu = u.diem.khoang.replace("{tu}", k.tu).replace("{den}", k.den);   // câu đầy đủ cho trình đọc màn hình
  return h("div", { class: "the the-kq" }, h("h2", { class: "nhan-the" }, u.nhan_diem),
    h("p", { class: "so-lon", "aria-label": chu }, h("span", { "aria-hidden": "true" }, u.diem.so_lon.replace("{tu}", k.tu).replace("{den}", k.den)),
      h("small", { "aria-hidden": "true" }, " " + u.diem.don_vi)),
    h("div", { class: "duong-diem", "aria-hidden": "true" }, dai),
    h("div", { class: "moc-diem", "aria-hidden": "true" }, h("span", {}, "0"), h("span", {}, "100")),
    h("p", { class: "ghi-nho" }, u.diem.giai_thich, " ", thaySo(u.diem.ghi_chu)));
}

// ---------- c. Xác suất 3 mức (làm tròn 5%) ----------

function dongXacSuat(m, xacSuat) {
  const u = tt.kq, p = lam5(xacSuat);
  const chu = p === 0 ? u.xac_suat.duoi_5 : u.xac_suat.khoang.replace("{p}", p);
  return h("li", { class: "dong-xs" }, h("span", { class: "ten-xs" }, u.ten_muc[m]),
    h("span", { class: "thanh-xs", "aria-hidden": "true" },
      h("span", { class: "tuong-chay", style: `--p:${Math.max(p, 2)}%` })),
    h("span", { class: "chu-xs" }, chu));
}

function theXacSuat(kq) {
  const u = tt.kq;
  return h("div", { class: "the the-kq" }, h("h2", { class: "nhan-the" }, u.nhan_xac_suat),
    h("ul", { class: "ds-xs" }, Object.keys(u.ten_muc).map((m) => dongXacSuat(m, kq.xac_suat[m]))),
    h("p", { class: "ghi-nho" }, u.xac_suat.ghi_chu));
}

// ---------- d. Cần lưu ý (mở sẵn) ----------

function theLuuY() {
  const u = tt.kq.gioi_han;
  return h("details", { class: "the dong-gop luu-y", open: true },
    h("summary", {}, h("span", { class: "tieu-de-dg" }, u.tieu_de)),
    h("ul", { class: "ds-luu-y" }, u.doan.map((d) => h("li", {}, thaySo(d)))));   // mỗi ý trong gioi_han.doan là một đầu dòng
}

// ---------- e. Mô hình đã dựa vào đâu? (mở sẵn) ----------

/** Khối mở sẵn (bấm vào tiêu đề để thu lại): 4 gạch đầu dòng ngắn từ results_ui.json (dong_gop.gach). */
function mucDongGop() {
  const u = tt.kq;
  return h("details", { class: "the dong-gop", open: true },
    h("summary", {}, h("span", { class: "tieu-de-dg" }, u.nhan_dong_gop), h("small", {}, u.dong_gop.mo_ta)),
    h("ul", { class: "ds-luu-y ds-mo-hinh" }, u.dong_gop.gach.map((g) => h("li", {}, thaySo(g)))));
}

// ---------- f. Gợi ý thói quen dùng AI (máy chủ đã chọn sẵn, chữ từ suggestions_v1.json) ----------

/** Thẻ gợi ý, mở sẵn (bấm vào tiêu đề để thu lại). Không có goi_y (không có câu trả lời B4) thì không hiện gì. */
function theGoiY(goiY) {
  if (!goiY) return [];
  const dong = (m) => h("li", {}, h("span", { class: "bt-goi-y", "aria-hidden": "true" }, m.bieu_tuong),
    h("div", {}, h("p", {}, m.noi_dung), h("small", {}, m.nguon)));
  return h("details", { class: "the dong-gop the-goi-y", open: true },
    h("summary", {}, h("span", { class: "tieu-de-dg" }, goiY.bieu_tuong + " " + goiY.tieu_de)),
    h("p", { class: "ghi-chu dong-gop-ghi-chu" }, goiY.ghi_chu), h("ul", { class: "ds-goi-y" }, goiY.muc.map(dong)));
}

/** Hàng nút cuối trang: "Xem lại kết quả" (chỉ luồng nghiên cứu) đặt cạnh nút góp ý (lienKet, chỉ hiện khi phiếu đang mở). */
function hangNutCuoi(coXemLai, lienKet) {
  const xemLai = coXemLai
    ? h("button", { type: "button", class: "nut-xem-lai", onclick: () => manXemLai() }, tt.ui.xem_lai.nut_xem_lai) : [];
  return h("div", { class: "hang-nut-cuoi" }, xemLai, lienKet);
}

// ---------- Liên kết tới phiếu SUS (chỉ hiện khi quản trị đang mở phiếu) ----------

/** Trả một dòng rỗng (ẩn); máy chủ báo phiếu đang mở thì điền liên kết vào. Đường thử (?thu=1) được giữ sang /sus. */
function lienKetSus() {
  const dong = h("p", { class: "lien-ket-sus an" });
  goiApi("/api/sus/status").then((r) => {
    if (r.status !== 200 || !r.du_lieu.mo) return;
    const thu = new URLSearchParams(location.search).get("thu") === "1";
    dong.append(h("a", { href: "/sus?src=ket_qua" + (thu ? "&thu=1" : "") }, r.du_lieu.lien_ket));
    dong.classList.remove("an");
  });
  return dong;
}

// ---------- Ghép trang ----------

/** Cho các thanh chạy mượt: đặt trạng thái cuối sau 2 khung hình (CSS lo thời gian; giảm chuyển động thì hiện ngay). */
function chayThanh() {
  const cac = goc.querySelectorAll(".tuong-chay");
  requestAnimationFrame(() => requestAnimationFrame(() => cac.forEach((e) => e.classList.add("chay"))));
}

/** Hiện trang kết quả. tuyChon: { buoc, xemLai: có nút xem lại bài, cuoiTrang: khối thêm ở cuối trang,
 *  nutChinh + khiBam: nút ở chân trang (demo có, trang tổng kết không có) }. */
function manKetQua(kq, tuyChon) {
  const nut = tuyChon.nutChinh ? [khungNut(h("button", { type: "button", onclick: tuyChon.khiBam }, tuyChon.nutChinh))] : [];
  hienThi(tuyChon.buoc, tieuDe("ket_qua", tt.kq.tieu_de), theMuc(kq), theDiem(kq), theXacSuat(kq), theGoiY(kq.goi_y),
    theLuuY(), mucDongGop(), hangNutCuoi(tuyChon.xemLai, lienKetSus()), tuyChon.cuoiTrang || [], nut);
  danhDauGioiThieu();
  document.body.classList.add("man-ket-qua");   // CSS: tiêu đề tối đa 18px trên điện thoại
  chayThanh();
}

// ---------- Luồng nghiên cứu: trang tổng kết cuối gọi /api/research/result ----------

/** Thẻ cảm ơn ở CUỐI trang tổng kết (không có ở trang xem lại). Chữ từ research_ui.json (mục "hoan_thanh"). */
function theCamOn() {
  const u = tt.ui.hoan_thanh;
  return h("section", { class: "the cam-on" }, h("span", { class: "cam-on-bt", "aria-hidden": "true" }, u.bieu_tuong),
    h("h2", {}, u.tieu_de), h("p", { class: "mo-ta" }, u.mo_ta), h("p", { class: "cam-on-chuc" }, u.chuc));
}

/** Chưa có kết quả: 409 (chưa xong các phần) là chuyện bình thường nên hiện thông báo, không phải lỗi đỏ. */
function manChuaCoKetQua(r) {
  const chu = r.status === 409 ? tt.kq.chua_xong_giao_dien
    : (r.status === 422 && typeof r.du_lieu.detail === "string") ? r.du_lieu.detail : chuLoi(r.status);
  const cacNut = r.status === 409 ? [] : [khungNut(h("button", { type: "button", onclick: manHoanThanh }, tt.ui.chung.nut_thu_lai))];
  hienThi(TONG_BUOC, h("div", { class: "the" }, h("p", { class: "mo-ta", role: "status" }, chu)), ...cacNut);
  danhDauGioiThieu();
  if (r.status === 401) loiPhien(null, 401);       // phiên hỏng: xóa token và về màn nhập mã
}

/** Trang tổng kết của người KHÔNG đang dùng AI (A4 = 3, 4): chỉ thẻ cảm ơn và nút xem lại, không dự đoán, không báo lỗi. */
function manChiCamOn() {
  hienThi(TONG_BUOC, hangNutCuoi(true, lienKetSus()), theCamOn());
  danhDauGioiThieu();
  document.body.classList.add("man-ket-qua");
}

/** TRANG TỔNG KẾT cuối của người tham gia. Máy chủ chỉ trả kết quả khi participants đã có completed_at (nếu chưa thì 409).
 *  F5 hoặc nhập lại mã sau khi hoàn thành đều về đây. Cuối trang là hàng nút xem lại và góp ý, rồi thẻ cảm ơn. */
async function manHoanThanh() {
  datMan("tong_ket");
  hienThi(TONG_BUOC, h("div", { class: "the" }, h("p", { class: "mo-ta", role: "status" }, tt.kq.dang_tinh)));
  const r = await goiApi("/api/research/result", undefined, { "X-Session-Token": tt.token });
  if (r.status !== 200) manChuaCoKetQua(r);
  else if (r.du_lieu.co_du_doan === false) manChiCamOn();
  else manKetQua(r.du_lieu, { buoc: TONG_BUOC, xemLai: true, cuoiTrang: [theCamOn()] });
}
