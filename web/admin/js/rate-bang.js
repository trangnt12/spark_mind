/* Bảng nhóm A–H, X (Phần 1) và bảng mốc 1–5 (Phần 2) dựng từ content/rating_guide.json. Dùng chung cho ngăn kéo khi chấm, slide và trang đọc toàn bộ,
   để chỉ có MỘT nguồn chữ. g = khối game1 hoặc game3 của rating_guide.json; t = chữ giao diện (SM.ui.rate_guide). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  function hangNhom(n) {
    return h("tr", {}, h("th", {scope: "row"}, h("span", {class: "huy-hieu-nhom"}, n.ma)), h("td", {}, n.ten), h("td", {}, n.vi_du || n.mo_ta || ""));
  }

  SM.rateBang = {
    nhom: function (g, t) {
      var hang = g.nhom.concat([g.khong_cham_duoc]).map(hangNhom);
      return h("div", {class: "cuon-ngang"}, h("table", {class: "bang bang-nho bang-nhom"},
        h("thead", {}, h("tr", {}, h("th", {scope: "col"}, t.cot_nhom), h("th", {scope: "col"}, t.cot_ten), h("th", {scope: "col"}, t.cot_vi_du))),
        h("tbody", {}, hang)));
    },
    moc: function (g) {
      var diem = [1, 2, 3, 4, 5];
      return h("div", {class: "cuon-ngang"}, h("table", {class: "bang bang-nho bang-moc"},
        h("thead", {}, h("tr", {}, h("th", {scope: "col"}, ""), diem.map(function (d) { return h("th", {scope: "col", "data-diem": d}, d); }))),
        h("tbody", {}, g.tieu_chi.map(function (c) {
          return h("tr", {}, h("th", {scope: "row"}, c.ten), diem.map(function (d) { return h("td", {"data-diem": d}, c.moc[d]); }));
        }))));
    }
  };
})();
