/* Trang chủ của người chấm (#/rate-home): vài số lớn về tiến độ theo BÀI, một nút lớn "Tiếp tục chấm", liên kết hướng dẫn.
   Dữ liệu từ GET /api/rate/home: chỉ số liệu của CHÍNH người đăng nhập (không có điểm đã cho, không có số liệu người khác). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  SM.trang = SM.trang || {};
  var DA_HIEN_SLIDE = "sm_rate_slide_da_hien";   // sessionStorage: chỉ tự bật slide một lần mỗi lần mở trình duyệt

  function oSo(nhan, giaTri, phu) {
    return h("div", {class: "o-so o-so-lon"}, h("span", {class: "o-nhan"}, nhan), h("span", {class: "o-gia-tri"}, giaTri), phu ? h("span", {class: "mo-ta"}, phu) : null);
  }

  /* Hàng số lớn: đã xong, đang dở, chưa chấm (kèm thanh tiến độ tổng). */
  function hangTienDo(d, t) {
    var chu = SM.thayThe(t.xong_gia_tri, {n: SM.so(d.xong), tong: SM.so(d.tong)});
    return h("section", {class: "the"}, h("div", {class: "luoi-o"}, oSo(t.xong, chu), oSo(t.dang_do, SM.so(d.dang_do)), oSo(t.chua, SM.so(d.chua))),
      h("progress", {class: "tien-do-tong", max: d.tong || 1, value: d.xong, "aria-label": t.tien_do_tong + ": " + chu}));
  }

  /* Hai số về thời gian: trung bình mỗi bài và ước tính còn lại (chỉ dựa vào thời gian chấm của chính người này). */
  function hangThoiGian(d, t) {
    var tg = t.thoi_gian;
    return h("div", {class: "luoi-o"}, oSo(t.tb_bai, SM.thoiLuong(d.tb_giay, tg)), oSo(t.con_lai, SM.thoiLuong(d.con_lai_giay, tg), t.uoc_tinh));
  }

  /* Bộ slide lần đầu: lớp phủ có nút Bỏ qua. Không bao giờ bị kẹt: Esc hoặc Bỏ qua đều đóng. */
  function moSlideLanDau(goc, the) {
    SM.rateGuide.tai().then(function (kq) {
      if (!kq.ok) return;
      var dong = function () { lop.remove(); };
      var s = SM.rateGuide.dungSlide(kq.data, {khiBoQua: dong, khiXong: function () { dong(); if (the) the.classList.add("an"); }});
      var lop = h("div", {class: "lop-slide", role: "dialog", "aria-modal": "true", "aria-label": kq.data.huong_dan.tieu_de}, h("div", {class: "lop-slide-hop"}, s.el));
      lop.addEventListener("keydown", function (e) { if (e.key === "Escape") dong(); });
      goc.appendChild(lop);
      s.el.focus();
    });
  }

  function theNhac(goc) {
    var t = SM.ui.rate_home;
    var the = h("section", {class: "the the-vang the-nhac", role: "region", "aria-label": t.nhac_tieu_de}, h("h2", {}, t.nhac_tieu_de), h("p", {}, t.nhac_mo_ta),
      h("div", {class: "thao-tac"}, h("button", {type: "button", onclick: function () { moSlideLanDau(goc, the); }}, t.xem_slide)));
    return the;
  }

  /* Nút lớn: bài chưa xong đầu tiên; xong hết thì lời cảm ơn và nút xem danh sách. */
  function hangNut(d, t) {
    var xemHd = h("a", {class: "nut-lien", href: "#/rate-guide"}, t.xem_huong_dan);
    if (d.tiep_ma) return h("div", {class: "thao-tac hang-nut-lon"}, h("a", {class: "nut-chinh nut-lon", href: "#/rate/" + d.tiep_ma}, t.tiep_tuc), xemHd);
    return h("div", {}, h("p", {class: "the the-vang", role: "status"}, t.xong_het), h("div", {class: "thao-tac"}, h("a", {class: "nut-chinh", href: "#/rate"}, t.xem_ds), xemHd));
  }

  function veTrangChu(goc, d) {
    var t = SM.ui.rate_home, the = d.da_xem_huong_dan ? null : theNhac(goc);
    var noi = d.co_dot ? [hangTienDo(d, t), hangThoiGian(d, t), hangNut(d, t)]
      : [h("div", {class: "the the-vang"}, h("p", {class: "gt-muc"}, t.khong_co_bai), h("p", {class: "mo-ta"}, t.khong_co_bai_phu))];
    goc.replaceChildren(h("section", {class: "trang trang-chu-cham"}, h("h1", {}, SM.thayThe(t.chao, {ten: d.ten})), the, noi));
    if (the && !sessionStorage.getItem(DA_HIEN_SLIDE)) { sessionStorage.setItem(DA_HIEN_SLIDE, "1"); moSlideLanDau(goc, the); }
  }

  SM.trang.rateHome = function (goc) {
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    SM.api("GET", "/api/rate/home").then(function (kq) {
      if (kq.ok) veTrangChu(goc, kq.data);
      else goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, SM.chuLoi(kq.ma))));
    });
  };
})();
