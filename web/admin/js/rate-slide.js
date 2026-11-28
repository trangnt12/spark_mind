/* Bộ slide (carousel): mỗi slide là một thẻ lớn một ý, có hình minh họa theo chủ đề, thanh tiến độ n/tổng, nút Trước/Sau to, chấm tròn, phím mũi tên, vuốt trên điện thoại.
   SM.slide({t, nhan, slides: [{id, tieu_de, noi_dung: Node}], khiBoQua, khiXong, khiDoi(i)}) -> {el, den(i), vi()}. t = chữ giao diện (SM.ui.rate_guide). */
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

  /* Thanh tiến độ n/tổng: một thanh màu (phần tử progress, không dùng style nội tuyến vì CSP) và chữ "Slide n/tổng". */
  function thanhTienDo() {
    var thanh = h("progress", {class: "slide-thanh", max: 1, value: 0, "aria-label": ""}), dem = h("p", {class: "mo-ta slide-dem", "aria-live": "polite"});
    return {el: h("div", {class: "slide-tren"}, thanh, dem), cap: function (i, tong, chu) {
      thanh.setAttribute("max", tong); thanh.setAttribute("value", i + 1); thanh.setAttribute("aria-label", chu);
      dem.textContent = chu;
    }};
  }

  /* Phần thay đổi theo từng slide: hình minh họa + tiêu đề + nội dung. Dựng lại mỗi lần để hiệu ứng chuyển chạy lại. */
  function dungTrang(s) {
    return [h("div", {class: "slide-dau"}, SM.rateHinhMinhHoa(s.id), h("h2", {class: "slide-tieu-de"}, s.tieu_de)), h("div", {class: "slide-than"}, s.noi_dung)];
  }

  /* Mũi tên cho nút: chevron mặc định chỉ sang trái; nút Sau thì lật lại (lớp xoay). */
  function muiTen(ten, xoay) {
    var ic = SM.icon(ten, 22);
    if (xoay) ic.classList.add("xoay");
    return ic;
  }

  function nutDieuHuong(chu, phu, khiBam) {
    var n = h("button", {type: "button", class: "slide-nut" + (phu ? " phu" : ""), onclick: khiBam});
    if (phu) n.replaceChildren(muiTen("chevron"), chu); else n.replaceChildren(chu, muiTen("chevron", true));
    return n;
  }

  SM.slide = function (opt) {
    var t = opt.t, ds = opt.slides, cuoi = ds.length - 1, i = 0;
    var tren = thanhTienDo(), noi = h("div", {class: "slide-noi"});
    var cham = dungChamTron(t, ds, function (k) { den(k); });
    var nutTruoc = nutDieuHuong(t.truoc, true, function () { truoc(); });
    var nutSau = nutDieuHuong(t.sau, false, function () { sau(); });
    var khung = h("section", {class: "slide-khung", tabindex: "0", "aria-roledescription": "carousel", "aria-label": opt.nhan || ""});
    function ve() {
      khung.setAttribute("class", "slide-khung mau-" + SM.rateChuDe(ds[i].id).mau);
      noi.replaceChildren.apply(noi, dungTrang(ds[i]));
      tren.cap(i, ds.length, SM.thayThe(t.slide_so, {i: i + 1, tong: ds.length}));
      cham.forEach(function (c, k) { c.classList.toggle("dang", k === i); if (k === i) c.setAttribute("aria-current", "true"); else c.removeAttribute("aria-current"); });
      datTat(nutTruoc, i === 0);
      nutSau.replaceChildren(i === cuoi ? t.xong : t.sau, i === cuoi ? muiTen("check") : muiTen("chevron", true));
      if (opt.khiDoi) opt.khiDoi(i);
    }
    function den(k) { i = Math.max(0, Math.min(cuoi, k)); ve(); }
    function truoc() { den(i - 1); }
    function sau() { if (i >= cuoi) { if (opt.khiXong) opt.khiXong(); } else den(i + 1); }
    var chan = h("div", {class: "slide-chan"}, opt.khiBoQua ? h("button", {type: "button", class: "phu nho", onclick: opt.khiBoQua}, t.bo_qua) : null,
      h("button", {type: "button", class: "phu nho", onclick: function () { den(0); }}, t.xem_lai));
    khung.append(tren.el, noi, h("div", {class: "slide-dieu-khien"}, nutTruoc, h("div", {class: "slide-cham", role: "group", "aria-label": t.cac_slide}, cham), nutSau), chan,
      h("p", {class: "mo-ta slide-phim"}, t.huong_dan_phim));
    ganPhimVaVuot(khung, truoc, sau);
    ve();
    return {el: khung, den: den, vi: function () { return i; }};
  };
})();
