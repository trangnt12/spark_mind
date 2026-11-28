/* Bộ slide (carousel): mỗi slide một ý, nút Trước/Sau, chấm tròn chỉ vị trí, phím mũi tên, vuốt trên điện thoại, nút Bỏ qua và Xem lại từ đầu.
   SM.slide({t, nhan, slides: [{tieu_de, noi_dung: Node}], khiBoQua, khiXong, khiDoi(i)}) -> {el, den(i), vi()}. t = chữ giao diện (SM.ui.rate_guide). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var NGUONG_VUOT = 50;   // vuốt ngang quá số điểm ảnh này mới tính

  function datTat(el, tat) { if (tat) el.setAttribute("disabled", ""); else el.removeAttribute("disabled"); }

  function dungChamTron(t, ds, den) {
    return ds.map(function (_, k) {
      return h("button", {type: "button", class: "slide-cham-nut", "aria-label": SM.thayThe(t.toi_slide, {i: k + 1}), onclick: function () { den(k); }});
    });
  }

  function ganPhimVaVuot(khung, truoc, sau) {
    var x0 = null;
    khung.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); sau(); } else if (e.key === "ArrowLeft") { e.preventDefault(); truoc(); }
    });
    khung.addEventListener("touchstart", function (e) { x0 = e.touches && e.touches[0] ? e.touches[0].clientX : null; });
    khung.addEventListener("touchend", function (e) {
      var c = e.changedTouches && e.changedTouches[0];
      if (x0 !== null && c && Math.abs(c.clientX - x0) > NGUONG_VUOT) { if (c.clientX < x0) sau(); else truoc(); }
      x0 = null;
    });
  }

  SM.slide = function (opt) {
    var t = opt.t, ds = opt.slides, cuoi = ds.length - 1, i = 0;
    var tieuDe = h("h2", {class: "slide-tieu-de"}), noi = h("div", {class: "slide-noi"}), dem = h("p", {class: "mo-ta slide-dem", "aria-live": "polite"});
    var cham = dungChamTron(t, ds, function (k) { den(k); });
    var nutTruoc = h("button", {type: "button", class: "phu", onclick: function () { truoc(); }}, t.truoc);
    var nutSau = h("button", {type: "button", onclick: function () { sau(); }}, t.sau);
    function ve() {
      tieuDe.textContent = ds[i].tieu_de;
      noi.replaceChildren(ds[i].noi_dung);
      dem.textContent = SM.thayThe(t.slide_so, {i: i + 1, tong: ds.length});
      cham.forEach(function (c, k) { c.classList.toggle("dang", k === i); if (k === i) c.setAttribute("aria-current", "true"); else c.removeAttribute("aria-current"); });
      datTat(nutTruoc, i === 0);
      nutSau.textContent = i === cuoi ? t.xong : t.sau;
      if (opt.khiDoi) opt.khiDoi(i);
    }
    function den(k) { i = Math.max(0, Math.min(cuoi, k)); ve(); }
    function truoc() { den(i - 1); }
    function sau() { if (i >= cuoi) { if (opt.khiXong) opt.khiXong(); } else den(i + 1); }
    var chan = h("div", {class: "slide-chan"}, opt.khiBoQua ? h("button", {type: "button", class: "phu nho", onclick: opt.khiBoQua}, t.bo_qua) : null,
      h("button", {type: "button", class: "phu nho", onclick: function () { den(0); }}, t.xem_lai));
    var khung = h("section", {class: "slide-khung", tabindex: "0", "aria-roledescription": "carousel", "aria-label": opt.nhan || ""},
      dem, tieuDe, noi, h("div", {class: "slide-dieu-khien"}, nutTruoc, h("div", {class: "slide-cham", role: "group", "aria-label": t.cac_slide}, cham), nutSau), chan,
      h("p", {class: "mo-ta slide-phim"}, t.huong_dan_phim));
    ganPhimVaVuot(khung, truoc, sau);
    ve();
    return {el: khung, den: den, vi: function () { return i; }};
  };
})();
