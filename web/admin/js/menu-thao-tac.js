/* Menu "Thao tác" thả xuống: gom nhiều nút của một dòng vào một nút. Dùng: SM.menuThaoTac("Thao tác", [{ten, chay}, {ten, href}, {ten, chay, nguy: true}]).
   Mục có href là liên kết tải về; mục nguy: true là việc nguy hiểm (màu đỏ, có vạch ngăn). Đóng khi bấm ra ngoài, nhấn Esc, hoặc cuộn/đổi cỡ cửa sổ.
   Danh sách đặt kiểu fixed theo vị trí nút vì bảng nằm trong vùng cuộn ngang (position absolute sẽ bị cắt). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var dem = 0;

  function nam(n, goc) { while (n) { if (n === goc) return true; n = n.parentNode; } return false; }

  /* Đặt danh sách ngay dưới nút, căn lề phải với nút; lật lên trên nếu hết chỗ phía dưới. */
  function dat(nut, ds) {
    var r = nut.getBoundingClientRect(), cao = ds.offsetHeight, rong = ds.offsetWidth;
    var top = r.bottom + 6 + cao > window.innerHeight && r.top - 6 - cao > 0 ? r.top - 6 - cao : r.bottom + 6;
    ds.style.top = Math.round(top) + "px";
    ds.style.left = Math.round(Math.max(8, Math.min(r.right - rong, window.innerWidth - rong - 8))) + "px";
  }

  function mucMenu(m, dong) {
    var cl = "tt-muc" + (m.nguy ? " tt-nguy" : "");
    if (m.href) return h("a", {class: cl, role: "menuitem", tabindex: "-1", href: m.href, onclick: dong}, m.ten);
    return h("button", {type: "button", class: cl, role: "menuitem", tabindex: "-1", onclick: function () { dong(); m.chay(); }}, m.ten);
  }

  SM.menuThaoTac = function (nhan, muc) {
    var id = "tt" + (++dem), mo = false;
    var nut = h("button", {type: "button", class: "nho phu tt-nut", "aria-haspopup": "menu", "aria-expanded": "false", "aria-controls": id}, nhan, h("span", {class: "tt-mui", "aria-hidden": "true"}, "▾"));
    var ds = h("div", {class: "tt-ds an", id: id, role: "menu", "aria-label": nhan});
    var goc = h("div", {class: "tt-goc"}, nut, ds);
    muc.forEach(function (m, i) { ds.appendChild(mucMenu(m, function () { dongMenu(false); })); });
    function cacMuc() { return [].slice.call(ds.querySelectorAll('[role="menuitem"]')); }
    function dongMenu(trove) {
      if (!mo) return;
      var trong = nam(document.activeElement, ds);   // focus đang ở trong menu: phải trả về nút, kẻo rơi ra body
      mo = false; ds.classList.add("an"); nut.setAttribute("aria-expanded", "false");
      if (trove || trong) nut.focus({preventScroll: !trove});
    }
    function moMenu() {
      mo = true; ds.classList.remove("an"); nut.setAttribute("aria-expanded", "true"); dat(nut, ds);
      var dau = cacMuc()[0]; if (dau) dau.focus({preventScroll: true});
    }
    nut.addEventListener("click", function () { if (mo) dongMenu(true); else moMenu(); });
    ds.addEventListener("keydown", function (e) {
      var ms = cacMuc(), i = ms.indexOf(document.activeElement);
      if (e.key === "Escape") { e.preventDefault(); dongMenu(true); }
      else if (e.key === "ArrowDown") { e.preventDefault(); ms[(i + 1) % ms.length].focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); ms[(i - 1 + ms.length) % ms.length].focus(); }
      else if (e.key === "Home") { e.preventDefault(); ms[0].focus(); }
      else if (e.key === "End") { e.preventDefault(); ms[ms.length - 1].focus(); }
      else if (e.key === "Tab") dongMenu(false);
    });
    nut.addEventListener("keydown", function (e) { if (e.key === "ArrowDown" && !mo) { e.preventDefault(); moMenu(); } });
    function ngoai(e) {
      if (goc.isConnected === false) { document.removeEventListener("mousedown", ngoai); window.removeEventListener("scroll", cuon, true); window.removeEventListener("resize", cuon); return; }
      if (mo && !nam(e.target, goc)) dongMenu(false);
    }
    function cuon(e) { if (e && e.target && e.target !== document && nam(e.target, goc)) return; dongMenu(false); }   // cuộn trong chính menu thì giữ mở
    document.addEventListener("mousedown", ngoai);
    window.addEventListener("scroll", cuon, true);
    window.addEventListener("resize", cuon);
    return goc;
  };
})();
