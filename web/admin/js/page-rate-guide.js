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
    var slides = hd.slides.map(function (s) { return {id: s.id, tieu_de: s.tieu_de, noi_dung: SM.noiDungHuongDan.cuaSlide(s, du.bang, tt)}; });
    return SM.slide({t: tt, nhan: hd.tieu_de, slides: slides, khiBoQua: opt.khiBoQua, khiXong: opt.khiXong,
      khiDoi: function (i) { if (i === slides.length - 1) SM.rateGuide.danhDauDaXem(); }});
  };

  /* Đầu mỗi khối ở chế độ đọc toàn bộ: biểu tượng nhỏ màu theo chủ đề + tiêu đề. */
  function dauKhoi(id, tieuDe) {
    return h("div", {class: "hd-muc-dau"}, h("span", {class: "hd-muc-icon", "aria-hidden": "true"}, SM.icon(SM.rateChuDe(id).icon, 24)), h("h2", {}, tieuDe));
  }

  /* Mục "Thời gian ước tính": số liệu của CHÍNH người chấm lấy từ trang chủ (không viết cứng số giờ). */
  function mucThoiGian(hd, ca) {
    var tg = SM.ui.rate_home.thoi_gian, co = ca && ca.tb_giay !== null && ca.tb_giay !== undefined;
    var noi = co ? h("ul", {}, h("li", {}, SM.thayThe(hd.thoi_gian.dong, {tb: SM.thoiLuong(ca.tb_giay, tg), con: SM.thoiLuong(ca.con_lai_giay, tg)})), h("li", {class: "mo-ta"}, hd.thoi_gian.chi_ban))
      : h("p", {}, hd.thoi_gian.chua_co);
    return h("section", {class: "the hd-muc mau-" + SM.rateChuDe("thoi_gian").mau, id: "hd-thoi-gian", tabindex: "-1"}, dauKhoi("thoi_gian", hd.thoi_gian.tieu_de), noi);
  }

  function nutMucLuc(m, tt) {
    return h("li", {}, h("button", {type: "button", class: "phu nho hd-nut-muc mau-" + SM.rateChuDe(m.chuDe).mau, "aria-label": SM.thayThe(tt.toi_muc, {ten: m.ten}), onclick: function () {
      var el = document.getElementById(m.id); if (el && el.scrollIntoView) el.scrollIntoView({behavior: "smooth", block: "start"}); if (el) el.focus();
    }}, SM.icon(SM.rateChuDe(m.chuDe).icon, 18), h("span", {}, m.ten)));
  }

  /* Đọc toàn bộ: mục lục dính bên trái (màn rộng), các khối có tiêu đề và biểu tượng. */
  function veDocHet(du, ca, tt) {
    var hd = du.huong_dan, ds = hd.slides;
    var muc = ds.map(function (s) { return {id: "hd-" + s.id, ten: s.muc_luc, chuDe: s.id}; }).concat([{id: "hd-thoi-gian", ten: hd.thoi_gian.muc_luc, chuDe: "thoi_gian"}]);
    var mucLuc = h("nav", {class: "the hd-muc-luc", "aria-label": tt.muc_luc}, h("h2", {}, tt.muc_luc), h("ul", {}, muc.map(function (m) { return nutMucLuc(m, tt); })));
    var phan = ds.map(function (s) {
      return h("section", {class: "the hd-muc mau-" + SM.rateChuDe(s.id).mau, id: "hd-" + s.id, tabindex: "-1"}, dauKhoi(s.id, s.tieu_de), SM.noiDungHuongDan.cuaSlide(s, du.bang, tt)); });
    return h("div", {class: "hd-doc-het"}, mucLuc, h("div", {class: "hd-cac-muc"}, phan, mucThoiGian(hd, ca)));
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
      veTrang(goc, kq[0].data, kq[1].ok ? kq[1].data : null, che);
    });
  };
})();
