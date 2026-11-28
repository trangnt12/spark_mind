/* Trang "Mẫu chấm" (chỉ admin): hai nút ở mỗi đợt, "Sửa người chấm" và "Xóa đợt". Mỗi nút mở một khung riêng phía trên bảng. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  function duongDot(d) { return "/api/admin/rating/batches/" + encodeURIComponent(d.name) + "/raters"; }

  /* Chữ lỗi; lỗi tên sai kèm danh sách tên (server trả trong detail.ten). */
  function chuLoiSua(kq, t) {
    var ten = kq.data && kq.data.detail && kq.data.detail.ten;
    if (kq.ma === "nguoi_cham_khong_hop_le" && ten) return SM.chuLoi(kq.ma) + " " + SM.thayThe(t.sua_ten_sai, {ten: ten.join(", ")});
    return SM.chuLoi(kq.ma);
  }

  function canhBaoBo(ten, t) {
    var ds = Object.keys(ten).map(function (k) { return SM.thayThe(t.sua_nguoi_cham_diem, {ten: k, n: ten[k]}); });
    return h("div", {class: "the the-do", role: "alert"}, h("p", {}, h("strong", {}, SM.chuLoi("bo_nguoi_da_cham"))), h("p", {}, t.sua_canh_bao), h("p", {}, ds.join("; ")));
  }

  /* Khung sửa danh sách người chấm. */
  function khungSua(d, t, dong, taiLai) {
    var o = h("input", {type: "text", id: "sua-raters", autocomplete: "off", spellcheck: "false"});
    o.value = (d.raters_goc || []).join(", ");   // danh sách đã lưu (rỗng = mọi người chấm)
    var tb = h("div", {}), nut = h("button", {type: "button", class: "nho"}, t.sua_luu);
    function gui(chacChan) {
      var ds = o.value.split(",").map(function (x) { return x.trim(); }).filter(Boolean);
      SM.api("PUT", duongDot(d), {raters: ds, xac_nhan_bo: chacChan}).then(function (kq) {
        if (kq.ok) { dong(); taiLai(); return; }
        if (kq.ma === "bo_nguoi_da_cham") {
          var van = h("button", {type: "button", class: "nho nguy-hiem", onclick: function () { gui(true); }}, t.sua_van_luu);
          tb.replaceChildren(canhBaoBo(kq.data.detail.ten, t), van);
        } else tb.replaceChildren(h("p", {class: "loi", role: "alert"}, chuLoiSua(kq, t)));
      });
    }
    nut.addEventListener("click", function () { gui(false); });
    return h("section", {class: "the"}, h("h2", {}, SM.thayThe(t.sua_tieu_de, {dot: d.name})), h("p", {class: "mo-ta"}, t.sua_mo_ta),
      h("label", {class: "truong-nhap", for: "sua-raters"}, h("span", {}, t.sua_nhan), o),
      h("div", {class: "thao-tac"}, nut, h("button", {type: "button", class: "nho phu", onclick: dong}, t.dong)), tb);
  }

  /* Khung xóa đợt: nêu rõ số mục và số điểm sẽ mất, bắt gõ lại tên đợt. */
  function khungXoa(d, t, dong, taiLai) {
    var tt = {dot: d.name, muc: d.tong, diem: d.so_diem, nhan: d.data_label};
    var dongBtn = h("button", {type: "button", class: "nho phu", onclick: dong}, t.dong);
    var chan = d.locked ? t.xoa_khoa : (d.so_diem && ["thu", "pilot"].indexOf(d.data_label) < 0 ? SM.thayThe(t.xoa_cam_that, tt) : "");
    var tieuDe = h("h2", {}, SM.thayThe(t.xoa_tieu_de, tt));
    if (chan) return h("section", {class: "the the-do"}, tieuDe, h("p", {role: "alert"}, chan), dongBtn);
    var o = h("input", {type: "text", id: "xoa-ten", autocomplete: "off", spellcheck: "false"});
    var loi = h("p", {class: "loi", role: "alert"}), nut = h("button", {type: "button", class: "nho nguy-hiem", disabled: true}, t.xoa_nut);
    o.addEventListener("input", function () { nut.disabled = o.value !== d.name; });
    nut.addEventListener("click", function () {
      nut.disabled = true;
      SM.api("POST", "/api/admin/rating/delete-batch", {name: d.name, confirm: o.value}).then(function (kq) {
        if (kq.ok) { dong(); taiLai(SM.thayThe(t.xoa_xong, {dot: d.name, muc: kq.data.so_muc, diem: kq.data.so_diem})); }
        else { loi.textContent = SM.chuLoi(kq.ma); nut.disabled = false; }
      });
    });
    return h("section", {class: "the the-do"}, tieuDe, h("p", {}, SM.thayThe(d.so_diem ? t.xoa_mo_ta_co_diem : t.xoa_mo_ta, tt)),
      h("label", {class: "truong-nhap", for: "xoa-ten"}, h("span", {}, SM.thayThe(t.xoa_go, tt)), o), h("div", {class: "thao-tac"}, nut, dongBtn), loi);
  }

  /* Hai nút cho một dòng đợt. khu = nơi hiện khung; taiLai(thongBao) tải lại danh sách. */
  SM.nutQuanLyDot = function (d, t, khu, taiLai) {
    function mo(dung) { return function () { khu.replaceChildren(dung(d, t, function () { khu.replaceChildren(); }, taiLai)); khu.scrollIntoView({block: "nearest"}); }; }
    function khoaSua() { khu.replaceChildren(h("p", {class: "the the-vang", role: "alert"}, t.sua_khoa)); }
    return [h("button", {class: "nho phu", type: "button", onclick: d.locked ? khoaSua : mo(khungSua)}, t.sua_nguoi),
      h("button", {class: "nho nguy-hiem", type: "button", onclick: mo(khungXoa)}, t.xoa_dot)];
  };
})();
