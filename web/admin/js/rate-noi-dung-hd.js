/* Dựng nội dung các khối của trang Hướng dẫn từ content/rater_guide.json. Bảng nhóm và bảng mốc lấy từ rating_guide.json (tham số bang),
   không chép lại chữ ở đâu cả. tt = chữ giao diện (SM.ui.rate_guide). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  function viDuY(y, tt) {
    var g = y.goi_y;
    return h("div", {class: "hd-y-tuong"}, h("h4", {}, y.ten), h("p", {class: "hd-y"}, "“" + y.noi_dung + "”"), h("p", {}, y.nhan_xet),
      h("p", {class: "hd-goi-y"}, SM.thayThe(tt.goi_y, {a: g[0], b: g[1], c: g[2]})));
  }

  function viDu(k, tt) {
    return h("div", {class: "hd-vi-du"},
      h("p", {}, h("strong", {}, tt.tinh_huong + ": "), k.tinh_huong),
      h("p", {class: "o-nhan"}, tt.ban_goc), h("blockquote", {class: "khung-ai-goc"}, k.ban_goc),
      k.y_tuong.map(function (y) { return viDuY(y, tt); }), h("p", {class: "mo-ta"}, k.ket));
  }

  function veKhoi(k, bang, tt) {
    if (k.loai === "doan") return h("p", {class: "hd-doan"}, k.dam ? h("strong", {}, k.dam + " ") : null, k.chu);
    if (k.loai === "ds") return h("ul", {class: "hd-ds"}, k.muc.map(function (m) { return h("li", {}, m); }));
    if (k.loai === "bang_nhom") return SM.rateBang.nhom(bang.game1, tt);
    if (k.loai === "bang_moc") return SM.rateBang.moc(bang.game3);
    if (k.loai === "ghi_chu") return h("p", {class: "mo-ta"}, k.chu);
    if (k.loai === "vi_du") return viDu(k, tt);
    return null;
  }

  SM.noiDungHuongDan = {
    /* Nội dung (một phần tử) của một slide. */
    cuaSlide: function (slide, bang, tt) {
      return h("div", {class: "hd-noi"}, slide.khoi.map(function (k) { return veKhoi(k, bang, tt); }));
    }
  };
})();
