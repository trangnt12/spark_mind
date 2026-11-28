/* Ô chọn người chấm (dùng ở form rút mẫu và khung "Sửa người chấm"). Danh sách lấy từ server: chỉ tài khoản rater đang hoạt động, chỉ hiện username.
   Mỗi người là một ô tích (checkbox thật nên bấm phím Tab, Space được). Tên đã lưu trong đợt mà không còn là rater hợp lệ hiện nhãn "không tồn tại"
   và mặc định bỏ chọn, nên khi lưu sẽ bị gỡ ra. Dùng: var o = SM.chonNguoiCham(t, daChon, khiDoi); o.el để gắn vào trang; o.lay() trả danh sách tên đang chọn. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  SM.chonNguoiCham = function (t, daChon, khiDoi) {
    var chon = {}, hop = [], khung = h("div", {class: "chip-khung", role: "group", "aria-label": t.chon_nguoi_nhan});
    (daChon || []).forEach(function (x) { chon[x] = true; });
    var tbLoi = h("p", {class: "loi", role: "alert"});

    function ve() { hop.forEach(function (c) { c.o.checked = !!chon[c.ten]; c.nhan.classList.toggle("chip-chon", !!chon[c.ten]); }); if (khiDoi) khiDoi(lay()); }
    function lay() { return hop.filter(function (c) { return chon[c.ten]; }).map(function (c) { return c.ten; }); }
    function datTatCa(v) { hop.forEach(function (c) { if (!c.khongCo) chon[c.ten] = v; }); ve(); }

    function chip(ten, khongCo) {
      var o = h("input", {type: "checkbox", value: ten, disabled: khongCo ? true : null});
      var nhan = h("label", {class: "chip" + (khongCo ? " chip-sai" : "")}, o, h("span", {}, khongCo ? SM.thayThe(t.chon_khong_ton_tai, {ten: ten}) : ten));
      o.addEventListener("change", function () { chon[ten] = o.checked; ve(); });
      hop.push({ten: ten, o: o, nhan: nhan, khongCo: khongCo});
      return nhan;
    }

    SM.api("GET", "/api/admin/rating/raters").then(function (kq) {
      if (!kq.ok) { tbLoi.textContent = SM.chuLoi(kq.ma); return; }
      var co = {}; kq.data.raters.forEach(function (x) { co[x] = true; });
      var la = (daChon || []).filter(function (x) { return !co[x]; });   // tên đã lưu nhưng không còn hợp lệ
      la.forEach(function (x) { delete chon[x]; });
      khung.replaceChildren(kq.data.raters.length || la.length ? [kq.data.raters.map(function (x) { return chip(x, false); }), la.map(function (x) { return chip(x, true); })] : h("p", {class: "mo-ta"}, t.chon_chua_co));
      ve();
    });

    var nut = h("div", {class: "thao-tac"}, h("button", {type: "button", class: "nho phu", onclick: function () { datTatCa(true); }}, t.chon_tat_ca),
      h("button", {type: "button", class: "nho phu", onclick: function () { datTatCa(false); }}, t.bo_chon));
    var el = h("div", {class: "chon-nguoi-cham"}, h("span", {class: "nhan-truong"}, t.chon_nguoi_nhan), nut, khung,
      h("p", {class: "mo-ta"}, t.chon_de_trong), tbLoi);
    return {el: el, lay: lay};
  };
})();
