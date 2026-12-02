/* Tiện ích dựng giao diện bằng JS thuần (không framework, không thư viện ngoài).
   Mọi chữ đưa vào trang đều qua textContent / createTextNode nên không thể chèn HTML từ dữ liệu (chống XSS). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var NS_SVG = "http://www.w3.org/2000/svg";

  /* h("div", {class: "the"}, "chữ", phanTu) -> phần tử HTML. Thuộc tính on* là hàm xử lý sự kiện. */
  function dung(tao, ten, thuocTinh, con) {
    var el = tao(ten);
    Object.keys(thuocTinh || {}).forEach(function (k) {
      var v = thuocTinh[k];
      if (v === null || v === undefined || v === false) return;
      if (k.indexOf("on") === 0 && typeof v === "function") el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    });
    con.forEach(function (c) { them(el, c); });
    return el;
  }
  function them(cha, c) {
    if (Array.isArray(c)) c.forEach(function (x) { them(cha, x); });
    else if (c !== null && c !== undefined && c !== false) cha.appendChild(c.nodeType ? c : document.createTextNode(String(c)));
  }
  SM.h = function (ten, thuocTinh) {
    return dung(function (t) { return document.createElement(t); }, ten, thuocTinh, [].slice.call(arguments, 2));
  };
  SM.svg = function (ten, thuocTinh) {
    return dung(function (t) { return document.createElementNS(NS_SVG, t); }, ten, thuocTinh, [].slice.call(arguments, 2));
  };

  /* Biểu tượng SVG (nét 2px, tự vẽ). Mỗi biểu tượng là danh sách đường path. */
  var ICON = {
    home: ["M3 11.5 12 4l9 7.5", "M5 10v10h5v-6h4v6h5V10"],
    users: ["M16 20v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 18.5V20", "M10 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7", "M20 20v-1.5a3.5 3.5 0 0 0-2.5-3.3", "M15.5 4.2a3.5 3.5 0 0 1 0 6.6"],
    rate: ["M9 11l3 3 8-8", "M20 12v6a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h9"],
    key: ["M14.5 9.5a4 4 0 1 1-3 3L4 20v-3h3v-2h2l2.5-2.5", "M16 8h.01"],
    logout: ["M9 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h3", "M16 8l4 4-4 4", "M20 12H9"],
    menu: ["M4 6h16", "M4 12h16", "M4 18h16"],
    close: ["M6 6l12 12", "M18 6 6 18"],
    eye: ["M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z", "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6"],
    chevron: ["M15 6l-6 6 6 6"],
    table: ["M3 5h18v14H3z", "M3 10h18", "M9 5v14"],
    trash: ["M4 7h16", "M10 11v6", "M14 11v6", "M6 7l1 13h10l1-13", "M9 7V4h6v3"],
    shield: ["M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z", "M9 12l2 2 4-4"],
    cog: ["M4 6h10", "M18 6h2", "M4 12h4", "M12 12h8", "M4 18h12", "M20 18h0", "M16 4v4", "M10 10v4", "M18 16v4"],
    book: ["M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z", "M4 21V5", "M9 8h6"],
    leaf: ["M5 19c0-8 5-14 15-14 0 10-6 15-14 15", "M5 19c3-5 6-8 10-10"],
    check: ["M5 12l5 5L20 7"],
    pen: ["M4 20l4-1 11-11-3-3L5 16z", "M14 6l3 3"],
    circle: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18"],
    clock: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18", "M12 7v5l3 2"],
    hourglass: ["M6 3h12", "M6 21h12", "M7 3v4l5 5-5 5v4", "M17 3v4l-5 5 5 5v4"],
    sun: ["M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8", "M12 2v2", "M12 20v2", "M4.9 4.9l1.4 1.4", "M17.7 17.7l1.4 1.4", "M2 12h2", "M20 12h2", "M4.9 19.1l1.4-1.4", "M17.7 6.3l1.4-1.4"],
    star: ["M12 3l2.5 5 5.5.8-4 3.9.9 5.5-4.9-2.6-4.9 2.6.9-5.5-4-3.9 5.5-.8z"],
    ban: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18", "M5.6 5.6l12.8 12.8"],
    tag: ["M20 12l-8 8-9-9V3h8z", "M7.5 7.5h.01"],
    bulb: ["M9 18h6", "M10 21h4", "M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3"],
    chat: ["M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12"],
    lock: ["M5 11h14v10H5z", "M8 11V7a4 4 0 0 1 8 0v4"],
    list: ["M8 6h12", "M8 12h12", "M8 18h12", "M4 6h.01", "M4 12h.01", "M4 18h.01"],
    layers: ["M12 3l9 5-9 5-9-5z", "M3 13l9 5 9-5"],
    hand: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18", "M8.5 14.5a4.5 4 0 0 0 7 0", "M9 9.5h.01", "M15 9.5h.01"]
  };
  SM.icon = function (ten, kichCo) {
    var s = SM.svg("svg", {viewBox: "0 0 24 24", width: kichCo || 22, height: kichCo || 22, "aria-hidden": "true", class: "bieu-tuong",
      fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round"});
    (ICON[ten] || []).forEach(function (d) { s.appendChild(SM.svg("path", {d: d})); });
    return s;
  };

  /* Định dạng số và ngày theo kiểu Việt Nam. */
  SM.so = function (n) { return new Intl.NumberFormat("vi-VN").format(n || 0); };
  SM.gio = function (iso) {
    if (!iso) return "";
    var d = new Date(/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : iso + "Z");   // máy chủ trả giờ UTC không kèm "Z"
    return d.toLocaleString("vi-VN");
  };
  SM.thayThe = function (mau, giaTri) {
    return mau.replace(/\{(\w+)\}/g, function (_, k) { return giaTri[k]; });
  };
})();
