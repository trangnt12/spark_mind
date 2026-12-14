/* Dựng nội dung các khối của trang Hướng dẫn từ content/rater_guide.json. Bảng nhóm và bảng mốc lấy từ rating_guide.json (tham số bang),
   không chép lại chữ ở đâu cả. tt = chữ giao diện (SM.ui.rate_guide). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  /* Ba huy hiệu điểm màu (ba tiêu chí của Phần 2, chữ lấy từ admin_ui.json). Chữ dài "Gợi ý: ..." chỉ dành cho trình đọc màn hình (huy hiệu ẩn với trình đọc). */
  function huyHieuDiem(g, tt) {
    var ten = [tt.diem_them_y, tt.diem_khac, tt.diem_kha_thi], mau = ["xanh", "duong", "cam"];
    return h("div", {class: "hd-huy-hieu"}, h("span", {class: "chi-doc"}, SM.thayThe(tt.goi_y, {a: g[0], b: g[1], c: g[2]})),
      g.map(function (d, k) { return h("span", {class: "huy-hieu mau-" + mau[k], "aria-hidden": "true"}, h("span", {}, ten[k]), h("strong", {}, d)); }));
  }

  function viDuY(y, tt) {
    return h("div", {class: "hd-y-tuong"}, h("h4", {}, y.ten), h("p", {class: "hd-y"}, "“" + y.noi_dung + "”"), h("p", {class: "hd-nhan-xet"}, y.nhan_xet), huyHieuDiem(y.goi_y, tt));
  }

  function viDu(k, tt) {
    return h("div", {class: "hd-vi-du"},
      h("div", {class: "hd-tinh-huong"}, h("p", {}, h("strong", {}, tt.tinh_huong + ": "), k.tinh_huong),
        h("p", {class: "o-nhan"}, tt.ban_goc), h("blockquote", {class: "khung-ai-goc"}, k.ban_goc)),
      h("div", {class: "hd-luoi-y"}, k.y_tuong.map(function (y) { return viDuY(y, tt); })), h("p", {class: "mo-ta"}, k.ket));
  }

  /* Danh sách quy tắc: mỗi dòng một biểu tượng, dấu cấm nếu câu bắt đầu bằng "Không", còn lại là dấu tích. */
  function danhSachQuyTac(muc) {
    return h("ul", {class: "hd-ds hd-ds-icon"}, muc.map(function (m) {
      var cam = /^Không\b/.test(m);
      return h("li", {class: cam ? "hd-cam" : "hd-nen"}, h("span", {class: "hd-ds-dau", "aria-hidden": "true"}, SM.icon(cam ? "ban" : "check", 20)), h("span", {}, m));
    }));
  }

  function veKhoi(k, bang, tt) {
    if (k.so_do) return SM.rateSoDo.soDo(k);
    if (k.kieu) return SM.rateSoDo.ds(k);
    if (k.loai === "doan") return h("p", {class: "hd-doan"}, k.dam ? h("strong", {}, k.dam + " ") : null, k.chu);
    if (k.loai === "ds") return danhSachQuyTac(k.muc);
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
