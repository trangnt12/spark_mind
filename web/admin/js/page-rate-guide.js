/* Trang Hướng dẫn chấm (#/rate-guide và #/rate-guide/all) và bộ slide hiện lần đầu trên trang chủ.
   Chữ lấy từ content/rater_guide.json; bảng nhóm và bảng mốc lấy từ content/rating_guide.json (cùng một lần gọi /api/rate/rater-guide). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var daTai = null;      // lời hứa dữ liệu hướng dẫn, tải một lần
  var daGhiXem = false;  // đã báo server "đã xem hướng dẫn" trong lần mở trang này chưa
  SM.trang = SM.trang || {};
  SM.rateGuide = {};

  SM.rateGuide.tai = function () {
    if (!daTai) daTai = SM.api("GET", "/api/rate/rater-guide").then(function (kq) { if (!kq.ok) daTai = null; return kq; });
    return daTai;
  };

  /* Ghi nhớ theo tài khoản: đã xem hướng dẫn (chỉ gọi server một lần). khiXong(): chạy sau khi ghi (nếu cần). */
  SM.rateGuide.danhDauDaXem = function () {
    if (daGhiXem) return Promise.resolve();
    daGhiXem = true;
    return SM.api("POST", "/api/rate/guide-seen", {});
  };

  SM.rateGuide.dungSlide = function (du, opt) {
    var tt = SM.ui.rate_guide, hd = du.huong_dan;
    var slides = hd.slides.map(function (s) { return {tieu_de: s.tieu_de, noi_dung: SM.noiDungHuongDan.cuaSlide(s, du.bang, tt)}; });
    return SM.slide({t: tt, nhan: hd.tieu_de, slides: slides, khiBoQua: opt.khiBoQua, khiXong: opt.khiXong,
      khiDoi: function (i) { if (i === slides.length - 1) SM.rateGuide.danhDauDaXem(); }});
  };

  function dongThoiGian(hd, ca, tt, ten, khoa) {
    var p = ca[khoa];
    return h("li", {}, SM.thayThe(hd.thoi_gian.dong, {phan: ten, tb: SM.thoiLuong(p.tb_giay, SM.ui.rate_home.thoi_gian), con: SM.thoiLuong(p.con_lai_giay, SM.ui.rate_home.thoi_gian)}));
  }

  /* Mục "Thời gian ước tính": số liệu của CHÍNH người chấm lấy từ trang chủ (không viết cứng số giờ). */
  function mucThoiGian(hd, ca, tt) {
    var co = ca && (ca.phan1.tb_giay !== null || ca.phan2.tb_giay !== null), cb = SM.ui.cham_bai;
    var noi = co ? h("ul", {}, dongThoiGian(hd, ca, tt, cb.ten_phan1, "phan1"), dongThoiGian(hd, ca, tt, cb.ten_phan2, "phan2"), h("li", {class: "mo-ta"}, hd.thoi_gian.chi_ban))
      : h("p", {}, hd.thoi_gian.chua_co);
    return h("section", {class: "the", id: "hd-thoi-gian"}, h("h2", {}, hd.thoi_gian.tieu_de), noi);
  }

  function veDocHet(du, ca, tt) {
    var hd = du.huong_dan, ds = hd.slides, muc = ds.map(function (s) { return {id: "hd-" + s.id, ten: s.muc_luc}; }).concat([{id: "hd-thoi-gian", ten: hd.thoi_gian.muc_luc}]);
    var mucLuc = h("nav", {class: "the hd-muc-luc", "aria-label": tt.muc_luc}, h("h2", {}, tt.muc_luc), h("ul", {}, muc.map(function (m) {
      return h("li", {}, h("button", {type: "button", class: "phu nho", "aria-label": SM.thayThe(tt.toi_muc, {ten: m.ten}), onclick: function () {
        var el = document.getElementById(m.id); if (el && el.scrollIntoView) el.scrollIntoView({behavior: "smooth", block: "start"}); if (el) el.focus();
      }}, m.ten)); })));
    var phan = ds.map(function (s) {
      return h("section", {class: "the hd-muc", id: "hd-" + s.id, tabindex: "-1"}, h("h2", {}, s.tieu_de), SM.noiDungHuongDan.cuaSlide(s, du.bang, tt)); });
    return h("div", {class: "hd-doc-het"}, mucLuc, phan, mucThoiGian(hd, ca, tt));
  }

  function veNutChuyen(che, tt) {
    function nut(khoa, duong, ten) { return h("a", {class: "nut-lien" + (che === khoa ? " dang-chon" : ""), href: "#" + duong, "aria-current": che === khoa ? "page" : null}, ten); }
    return h("div", {class: "hd-che-do", role: "group", "aria-label": tt.che_do}, nut("slide", "/rate-guide", tt.tung_buoc), nut("doc", "/rate-guide/all", tt.doc_het));
  }

  function veTrang(goc, du, ca, che) {
    var tt = SM.ui.rate_guide, hd = du.huong_dan, noi;
    if (che === "doc") { noi = veDocHet(du, ca, tt); SM.rateGuide.danhDauDaXem(); }
    else noi = SM.rateGuide.dungSlide(du, {khiBoQua: function () { location.hash = "#/rate-home"; }, khiXong: function () { location.hash = "#/rate-home"; }}).el;
    goc.replaceChildren(h("section", {class: "trang trang-huong-dan"}, h("div", {class: "dong-tieu-de"}, h("h1", {}, hd.tieu_de), veNutChuyen(che, tt)), noi));
  }

  /* che: "slide" (xem từng bước) hoặc "doc" (đọc toàn bộ, có thời gian ước tính). */
  SM.trang.huongDan = function (goc, che) {
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    var ca = che === "doc" ? SM.api("GET", "/api/rate/home") : Promise.resolve({ok: false});
    Promise.all([SM.rateGuide.tai(), ca]).then(function (kq) {
      if (!kq[0].ok) { goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, SM.chuLoi(kq[0].ma)))); return; }
      veTrang(goc, kq[0].data, kq[1].ok ? kq[1].data.ca_nhan : null, che);
    });
  };
})();
