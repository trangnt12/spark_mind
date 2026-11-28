/* Danh sách bài (#/rate): bảng đầy chiều rộng, mỗi hàng một bài (ẩn danh). Bấm cả hàng hoặc nút "Chấm" để mở bài.
   Lọc nhanh theo trạng thái (Tất cả / Chưa chấm / Đang dở / Xong). Thứ tự giữ nguyên thứ tự bài đã trộn. Chỉ có bài và tiến độ của chính người đăng nhập. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var KHOA_LOC = "sm_rate_loc";   // sessionStorage: nhớ bộ lọc khi quay lại từ trang chấm
  SM.trang = SM.trang || {};

  function mo(b) { location.hash = "#/rate/" + b.bai_ma; }

  function oTrangThai(b, t) {
    var mau = {chua: "nhan-xam", dang_do: "nhan-vang", xong: "nhan-xanh"}[b.trang_thai];
    return h("span", {class: "nhan " + mau}, t.tt[b.trang_thai]);
  }

  function oTienDo(b, t) {
    var chu = SM.thayThe(t.tien_do, {n: b.so_cham, tong: b.tong_muc});
    return h("div", {class: "o-tien-do"}, h("progress", {max: b.tong_muc || 1, value: b.so_cham, "aria-label": chu}), h("span", {}, chu));
  }

  function dongBai(b, t) {
    var hang = h("tr", {class: "hang-bai hang-" + b.trang_thai, tabindex: "0"},
      h("td", {}, h("strong", {}, b.bai_ma)), h("td", {class: "so"}, SM.so(b.so_y1)), h("td", {class: "so"}, SM.so(b.so_bai2)),
      h("td", {}, oTrangThai(b, t)), h("td", {}, oTienDo(b, t)),
      h("td", {}, h("a", {class: "nut-lien nho", href: "#/rate/" + b.bai_ma, "aria-label": SM.thayThe(t.mo_bai, {ma: b.bai_ma}), onclick: function (e) { e.stopPropagation(); }}, t.nut[b.trang_thai])));
    hang.addEventListener("click", function () { mo(b); });
    hang.addEventListener("keydown", function (e) { if (e.key === "Enter" && e.target === hang) mo(b); });
    return hang;
  }

  function bang(ds, t) {
    var c = t.cot;
    return h("div", {class: "cuon-ngang"}, h("table", {class: "bang bang-bai"},
      h("thead", {}, h("tr", {}, [c.ma, c.y1, c.bai2, c.tt, c.td, c.thao_tac].map(function (x) { return h("th", {scope: "col"}, x); }))),
      h("tbody", {}, ds.map(function (b) { return dongBai(b, t); }))));
  }

  /* Bộ lọc nhanh: bốn nút, nút đang chọn có màu, kèm số bài. */
  function boLoc(dem, kieu, khiChon, t) {
    return h("div", {class: "hd-che-do", role: "group", "aria-label": t.loc_nhom}, ["tat_ca", "chua", "dang_do", "xong"].map(function (k) {
      return h("button", {type: "button", class: "phu nho" + (k === kieu ? " dang-chon" : ""), "aria-pressed": k === kieu ? "true" : "false", onclick: function () { khiChon(k); }},
        t.loc[k] + " (" + dem[k] + ")");
    }));
  }

  function veDanhSach(goc, d, t) {
    var kieu = sessionStorage.getItem(KHOA_LOC) || "tat_ca", dem = SM.rateBai.dem(d.bai);
    var xongHet = sessionStorage.getItem("sm_rate_xong_het");
    sessionStorage.removeItem("sm_rate_xong_het");
    var ve = function (k) {
      sessionStorage.setItem(KHOA_LOC, k);
      var ds = SM.rateBai.loc(d.bai, k);
      khung.replaceChildren(boLoc(dem, k, ve, t), ds.length ? bang(ds, t) : h("p", {class: "mo-ta"}, t.loc_trong));
    };
    var khung = h("div", {});
    goc.replaceChildren(h("section", {class: "trang"}, h("h1", {}, t.tieu_de), xongHet ? h("p", {class: "the the-vang the-hep giua-chu", role: "status"}, SM.ui.cham_bai.xong_het) : null, khung));
    ve(kieu);
  }

  SM.trang.danhSachBai = function (goc) {
    var t = SM.ui.rate_list;
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    SM.api("GET", "/api/rate/bai").then(function (kq) {
      if (!kq.ok) { goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, SM.chuLoi(kq.ma)))); return; }
      if (!kq.data.tong) { goc.replaceChildren(h("section", {class: "trang trang-dung-mot"}, h("h1", {}, t.tieu_de), h("div", {class: "the the-vang the-hep giua-chu"}, h("p", {class: "gt-muc"}, t.trong)))); return; }
      veDanhSach(goc, kq.data, t);
    });
  };
})();
