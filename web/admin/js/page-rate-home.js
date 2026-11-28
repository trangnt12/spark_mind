/* Trang chủ của người chấm (#/rate-home): thẻ số, biểu đồ vòng và cột, tiến độ hai phần, nút lớn "Tiếp tục chấm", liên kết hướng dẫn.
   Dữ liệu từ GET /api/rate/home: chỉ số liệu của CHÍNH người đăng nhập (không có điểm đã cho, không có số liệu người khác). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  SM.trang = SM.trang || {};
  var DA_HIEN_SLIDE = "sm_rate_slide_da_hien";   // sessionStorage: chỉ tự bật slide một lần mỗi lần mở trình duyệt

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

  /* Nút lớn "Tiếp tục chấm": bài chưa xong đầu tiên. Không có bài thì nút bị khóa; xong hết thì thêm lời cảm ơn và nút xem danh sách. */
  function hangNut(d, t) {
    var xemHd = h("a", {class: "nut-lien", href: "#/rate-guide"}, t.xem_huong_dan);
    var tiep = d.tiep_ma ? h("a", {class: "nut-chinh nut-lon", href: "#/rate/" + d.tiep_ma}, t.tiep_tuc) : h("button", {type: "button", class: "nut-lon", disabled: true}, t.tiep_tuc);
    var cam = d.tong && !d.tiep_ma ? [h("p", {class: "the the-vang the-hep giua-chu", role: "status"}, t.xong_het), h("a", {class: "nut-chinh", href: "#/rate"}, t.xem_ds)] : null;
    return h("div", {}, cam && cam[0], h("div", {class: "thao-tac hang-nut-lon"}, tiep, cam && cam[1], xemHd));
  }

  /* Trang chủ luôn đủ thẻ và biểu đồ, kể cả khi chưa được giao bài (số 0, biểu đồ rỗng). */
  function veTrangChu(goc, d) {
    var t = SM.ui.rate_home, the = d.da_xem_huong_dan ? null : theNhac(goc), V = SM.rateHomeVe;
    var chuaGiao = d.co_dot ? null : h("div", {class: "the the-vang giua-chu"}, h("p", {class: "gt-muc"}, t.khong_co_bai), h("p", {class: "mo-ta"}, t.khong_co_bai_phu));
    goc.replaceChildren(h("section", {class: "trang trang-chu-cham"}, h("h1", {}, SM.thayThe(t.chao, {ten: d.ten})), the, chuaGiao,
      V.cacThe(d, t), h("div", {class: "luoi-bd"}, V.vong(d, t), V.cot(d, t)), V.hai_phan(d, t), hangNut(d, t)));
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
