/* Biểu tượng và màu nhấn theo chủ đề của từng mục hướng dẫn (chào, quy tắc, Phần 1, Phần 2, bảng mốc, ví dụ, bảo mật...).
   Chỉ là trang trí (không phải nội dung): chữ vẫn nằm ở content/rater_guide.json. Khóa là id của slide. Màu là lớp CSS mau-<tên> trong admin.css. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var CHU_DE = {
    chao: {icon: "hand", mau: "xanh"},
    theo_bai: {icon: "layers", mau: "duong"},
    quy_tac: {icon: "shield", mau: "do"},
    p1_nhom: {icon: "tag", mau: "tim"},
    p1_chon: {icon: "list", mau: "tim"},
    p2: {icon: "bulb", mau: "cam"},
    bang_moc: {icon: "table", mau: "vang"},
    vi_du: {icon: "chat", mau: "hong"},
    trang_cham: {icon: "rate", mau: "xanh"},
    bao_mat: {icon: "lock", mau: "do"},
    thoi_gian: {icon: "clock", mau: "duong"}
  };
  /* Chủ đề của một slide; id lạ thì dùng biểu tượng sách màu xanh. */
  SM.rateChuDe = function (id) { return CHU_DE[id] || {icon: "book", mau: "xanh"}; };

  /* Hình minh họa đơn giản: biểu tượng lớn trong vòng tròn màu, kèm hai chấm trang trí. */
  SM.rateHinhMinhHoa = function (id) {
    var cd = SM.rateChuDe(id);
    return SM.h("div", {class: "hinh-mh mau-" + cd.mau, "aria-hidden": "true"}, SM.h("span", {class: "hinh-mh-cham hinh-mh-cham-1"}), SM.h("span", {class: "hinh-mh-cham hinh-mh-cham-2"}), SM.icon(cd.icon, 40));
  };
})();
