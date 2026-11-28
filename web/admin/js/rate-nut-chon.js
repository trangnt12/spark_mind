/* Hàng nút chọn MỘT giá trị (thay cho ô <select>): dùng cho nhóm A–H, X (Phần 1) và điểm 1–5, X (Phần 2).
   Kiểu "radio": role="radiogroup", mỗi nút role="radio" + aria-checked; chỉ nút đang chọn (hoặc nút đầu) nằm trong thứ tự Tab, các nút còn lại dùng Mũi tên.
   Phím tắt chỉ chạy khi tiêu điểm đang ở trong hàng nút (không bao giờ khi gõ ở ô ghi chú).
   o = {id, nhan, lua: [{v, noi}], giaTri, khoa, lop, phim: {phím thường: giá trị}, khiDoi(g)}. Trả g = {el, lay(), dat(v), focus(), ke}. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var HUONG = {ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1};

  function dangGo(e) {
    var t = String((e.target && (e.target.tagName || e.target.tag)) || "").toLowerCase();
    return t === "input" || t === "textarea" || t === "select";
  }

  function taoNut(o, l) {
    return h("button", {type: "button", role: "radio", class: "nut-chon " + (l.lop || ""), "data-v": String(l.v), "aria-checked": "false", tabindex: "-1", disabled: o.khoa}, l.noi);
  }

  SM.rateNutChon = {
    dung: function (o) {
      var nut = o.lua.map(function (l) { return taoNut(o, l); }), g = {ke: null}, gt = "";
      g.lay = function () { return gt; };
      g.dat = function (v) {
        gt = v === undefined || v === null ? "" : String(v);
        var chon = nut.filter(function (n) { return n.getAttribute("data-v") === gt; })[0] || null;
        nut.forEach(function (n) {
          var dung = n === chon;
          n.setAttribute("aria-checked", dung ? "true" : "false");
          n.setAttribute("tabindex", dung || (!chon && n === nut[0]) ? "0" : "-1");
          n.classList.toggle("chon", dung);
        });
      };
      /* Chọn một giá trị; nếu bấm bằng phím thì nhảy sang hàng kế (ke). */
      g.chon = function (v, tuPhim) {
        if (o.khoa) return;
        if (gt !== String(v)) { g.dat(v); o.khiDoi(g); }
        if (tuPhim && g.ke) g.ke.focus();
      };
      g.focus = function () { (nut.filter(function (n) { return n.getAttribute("tabindex") === "0"; })[0] || nut[0]).focus(); };
      nut.forEach(function (n) { n.addEventListener("click", function () { g.chon(n.getAttribute("data-v"), false); }); });
      g.el = h("div", {class: "nhom-nut " + (o.lop || ""), id: o.id, role: "radiogroup", "aria-label": o.nhan}, nut);
      g.el.addEventListener("keydown", function (e) { phim(e, o, g, nut); });
      g.dat(o.giaTri);
      return g;
    }
  };

  /* Phím tắt (chọn nhanh rồi sang hàng kế) và phím mũi tên (đi lại giữa các nút trong hàng). */
  function phim(e, o, g, nut) {
    if (o.khoa || e.ctrlKey || e.metaKey || e.altKey || dangGo(e)) return;
    var k = String(e.key || ""), v = o.phim[k.toLowerCase()];
    if (v !== undefined) { e.preventDefault(); g.chon(v, true); return; }
    if (!HUONG[k]) return;
    e.preventDefault();
    var i = nut.indexOf(e.target);
    if (i < 0) i = Math.max(0, nut.findIndex(function (n) { return n.getAttribute("data-v") === g.lay(); }));
    var j = Math.min(nut.length - 1, Math.max(0, i + HUONG[k]));
    nut[j].focus();
    g.chon(nut[j].getAttribute("data-v"), false);
  }
})();
