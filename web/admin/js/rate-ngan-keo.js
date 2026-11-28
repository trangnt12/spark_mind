/* Ngăn kéo "Xem bảng mốc": mở cạnh trang chấm (không rời trang). Máy rộng: ngăn bên phải; điện thoại: tấm trượt từ dưới lên.
   Bàn phím: Esc đóng, Tab quay vòng trong ngăn, đóng xong trả tiêu điểm về nút đã mở. Ngăn nằm trong trang nên đổi trang là mất theo. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  function quayVong(e, ngan) {
    var ds = ngan.querySelectorAll("button, a[href]");
    if (e.key !== "Tab" || !ds.length) return;
    var dau = ds[0], cuoi = ds[ds.length - 1];
    if (e.shiftKey && document.activeElement === dau) { e.preventDefault(); cuoi.focus(); }
    else if (!e.shiftKey && document.activeElement === cuoi) { e.preventDefault(); dau.focus(); }
  }

  /* cha: phần tử chứa ngăn; tieuDe, noiDung: chữ và bảng; nutMo: nút đã bấm (nhận lại tiêu điểm khi đóng). */
  SM.rateNganKeo = {
    mo: function (cha, tieuDe, noiDung, nutMo) {
      var tt = SM.ui.cham_bai;
      var dong = function () { lop.remove(); if (nutMo && nutMo.focus) nutMo.focus(); };
      var nutDong = h("button", {type: "button", class: "phu nho", onclick: dong}, tt.dong);
      var ngan = h("aside", {class: "ngan-keo", role: "dialog", "aria-modal": "true", "aria-label": tieuDe},
        h("div", {class: "ngan-keo-dau"}, h("h2", {}, tieuDe), nutDong), h("div", {class: "ngan-keo-noi"}, noiDung));
      var lop = h("div", {class: "ngan-keo-lop"}, h("div", {class: "ngan-keo-man", onclick: dong}), ngan);
      ngan.addEventListener("keydown", function (e) { if (e.key === "Escape") dong(); else quayVong(e, ngan); });
      cha.appendChild(lop);
      nutDong.focus();
      return {dong: dong, el: lop};
    }
  };
})();
