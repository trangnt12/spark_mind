/* Các khối đồ họa của Trang chủ người chấm: thẻ số, biểu đồ vòng, biểu đồ cột 7 ngày, thanh tiến độ hai phần. Vẽ bằng SVG và CSS thuần.
   Luôn vẽ đủ cả khi chưa có dữ liệu (số 0, vòng xám, cột bằng 0) để người chấm thấy trang có gì. t = SM.ui.rate_home. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h, S = SM.svg;
  var CHU_VI = 2 * Math.PI * 48;   // chu vi vòng bán kính 48

  /* Thẻ số: biểu tượng, số lớn, nhãn ngắn, màu riêng (mau = xanh | vang | xam | tim | cam | duong). */
  function theSo(mau, icon, gia, nhan, phu) {
    return h("div", {class: "the-so mau-" + mau}, h("span", {class: "the-so-icon"}, SM.icon(icon, 24)),
      h("div", {class: "the-so-chu"}, h("span", {class: "the-so-gia-tri"}, gia), h("span", {class: "o-nhan"}, nhan), phu ? h("span", {class: "mo-ta"}, phu) : null));
  }

  SM.rateHomeVe = {};

  SM.rateHomeVe.cacThe = function (d, t) {
    var tg = t.thoi_gian, co = d.tb_giay !== null && d.tb_giay !== undefined;
    return h("div", {class: "luoi-the-so"},
      theSo("xanh", "check", SM.so(d.xong), t.xong),
      theSo("vang", "pen", SM.so(d.dang_do), t.dang_do),
      theSo("xam", "circle", SM.so(d.chua), t.chua),
      theSo("duong", "clock", co ? SM.thoiLuong(d.tb_giay, tg) : "—", t.tb_bai, co ? null : tg.chua_co_so),
      theSo("tim", "hourglass", co ? SM.thoiLuong(d.con_lai_giay, tg) : "—", t.con_lai, co ? t.uoc_tinh : tg.chua_co_so),
      theSo("cam", "sun", SM.so(d.hom_nay), t.hom_nay));
  };

  /* Một cung của vòng: bắt đầu sau `truoc` phần, dài `dai` phần (đơn vị: độ dài chu vi). */
  function cung(mau, truoc, dai) {
    return S("circle", {cx: 60, cy: 60, r: 48, fill: "none", "stroke-width": 16, class: "vong-" + mau, "stroke-dasharray": dai + " " + (CHU_VI - dai),
      "stroke-dashoffset": -truoc, transform: "rotate(-90 60 60)"});
  }

  function chuThich(mau, nhan, n) {
    return h("li", {}, h("span", {class: "cham-mau cham-" + mau}), h("span", {}, nhan), h("strong", {}, SM.so(n)));
  }

  /* Biểu đồ vòng: xong / dở / chưa. Tổng bằng 0 thì chỉ có vòng xám trống. */
  SM.rateHomeVe.vong = function (d, t) {
    var tong = (d.xong || 0) + (d.dang_do || 0) + (d.chua || 0), svg = S("svg", {viewBox: "0 0 120 120", class: "bieu-do-vong", role: "img",
      "aria-label": SM.thayThe(t.vong_nhan, {xong: d.xong, dang_do: d.dang_do, chua: d.chua})});
    svg.appendChild(S("circle", {cx: 60, cy: 60, r: 48, fill: "none", "stroke-width": 16, class: "vong-nen"}));
    var dau = 0;
    [["xong", d.xong], ["dang-do", d.dang_do], ["chua", d.chua]].forEach(function (x) {
      var dai = tong ? CHU_VI * x[1] / tong : 0;
      if (dai > 0) svg.appendChild(cung(x[0], dau, dai));
      dau += dai;
    });
    svg.appendChild(S("text", {x: 60, y: 62, "text-anchor": "middle", class: "vong-so"}, SM.so(tong)));
    svg.appendChild(S("text", {x: 60, y: 78, "text-anchor": "middle", class: "chu-bd"}, t.tong_bai));
    return h("section", {class: "the khoi-bd"}, h("h2", {}, t.vong_tieu_de), h("div", {class: "vong-hop"}, svg,
      h("ul", {class: "chu-thich"}, chuThich("xong", t.xong, d.xong), chuThich("dang-do", t.dang_do, d.dang_do), chuThich("chua", t.chua, d.chua))),
      tong ? null : h("p", {class: "mo-ta chua-co-dl"}, t.chua_co_du_lieu));
  };

  /* Đủ 7 ngày: nếu máy chủ chưa trả (tài khoản xem thử) thì tự lập 7 ngày gần nhất với số 0. */
  function bayNgay(ds) {
    if (ds && ds.length) return ds;
    var kq = [];
    for (var i = 6; i >= 0; i--) kq.push({ngay: new Date(Date.now() - i * 86400000).toISOString().slice(0, 10), n: 0});
    return kq;
  }

  SM.rateHomeVe.cot = function (d, t) {
    var ds = bayNgay(d.theo_ngay), co = ds.some(function (x) { return x.n > 0; });
    return h("section", {class: "the khoi-bd"}, h("h2", {}, t.cot_tieu_de), SM.bieuDoCot(ds, t.cot_nhan, 1), co ? null : h("p", {class: "mo-ta chua-co-dl"}, t.chua_co_du_lieu));
  };

  function thanhPhan(icon, nhan, gia, p) {
    return h("div", {class: "hang-phan"}, h("span", {class: "the-so-icon"}, SM.icon(icon, 22)),
      h("div", {class: "hang-phan-than"}, h("div", {class: "hang-phan-dau"}, h("strong", {}, nhan), h("span", {}, gia)),
        h("progress", {class: "thanh-phan", max: p.tong || 1, value: p.xong, "aria-label": nhan + ": " + gia})));
  }

  SM.rateHomeVe.hai_phan = function (d, t) {
    var p1 = d.phan1 || {xong: 0, tong: 0}, p2 = d.phan2 || {xong: 0, tong: 0};
    return h("section", {class: "the"}, h("h2", {}, t.phan_tieu_de),
      h("div", {class: "mau-tim"}, thanhPhan("tag", t.phan1, SM.thayThe(t.phan1_gt, {n: SM.so(p1.xong), tong: SM.so(p1.tong)}), p1)),
      h("div", {class: "mau-cam"}, thanhPhan("bulb", t.phan2, SM.thayThe(t.phan2_gt, {n: SM.so(p2.xong), tong: SM.so(p2.tong)}), p2)));
  };
})();
