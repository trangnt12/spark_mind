/* Trang "Mẫu chấm": rút mẫu (chỉ admin), danh sách đợt, khóa/mở đợt, sửa người chấm, xóa đợt, tải CSV (chỉ admin). Viewer chỉ xem danh sách. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  SM.trang = SM.trang || {};

  function o(nhanChu, id, giaTri) {
    var el = h("input", {id: id, name: id, type: "text", autocomplete: "off"});
    el.value = giaTri === undefined ? "" : giaTri;
    return h("label", {class: "truong-nhap", for: id}, h("span", {}, nhanChu), el);
  }

  function thanBody(f, nhan, raters, thu) {
    var toiDa = f.toida.value.trim();   // để trống = lấy hết ý hợp lệ
    return {data_label: nhan.value, rating_batch: f.dot.value.trim(), n_nguoi: Number(f.nguoi.value), toi_da_y1: toiDa === "" ? null : Number(toiDa),
      seed: Number(f.seed.value), dry_run: thu, raters: raters};
  }

  /* Kết quả xem trước/rút thật: số người, tổng ý Phần 1, tổng bài Phần 2, số ý trung bình mỗi người, cảnh báo nếu thiếu người. */
  function chuKetQua(d, thu, t) {
    var chinh = SM.thayThe(thu ? t.ket_qua_xem_truoc : t.ket_qua_that, {n: d.so_nguoi, y1: d.tong_y1, b2: d.tong_bai2, tb: d.tb_y1});
    var thieu = d.thieu > 0 ? h("p", {class: "the the-vang", role: "alert"}, SM.thayThe(t.canh_bao_thieu, {n: d.so_nguoi, thieu: d.thieu})) : null;
    var het = d.can_du_bi && !d.du_bi ? h("p", {class: "the the-vang", role: "alert"}, t.canh_bao_het_du_bi) : null;
    return h("div", {}, h("p", {}, chinh), h("p", {}, SM.thayThe(t.du_bi, {db: d.du_bi})), thieu, het);
  }

  function formRut(t, sauRut) {
    var nhan = h("select", {id: "nhan", name: "nhan"}, ["thu", "pilot", "that"].map(function (x) { return h("option", {value: x}, x); }));
    var f = h("form", {class: "form-ngang"}, h("label", {class: "truong-nhap", for: "nhan"}, h("span", {}, t.nhan), nhan), o(t.dot, "dot"),
      o(t.n_nguoi, "nguoi", "30"), o(t.toi_da_y1, "toida", ""), o(t.seed, "seed", "1"));
    var tb = h("div", {role: "status"}), loi = h("p", {class: "loi", role: "alert"}), canhBao = h("p", {class: "the the-vang", role: "alert", hidden: true}, t.canh_bao_de_trong_that);
    var chon = SM.chonNguoiCham(t, [], capNhatCanhBao);
    function capNhatCanhBao(ds) { canhBao.hidden = !(nhan.value === "that" && !(ds || chon && chon.lay()).length); }
    nhan.addEventListener("change", function () { capNhatCanhBao(); });
    function gui(thu) {
      var raters = chon.lay();
      loi.textContent = ""; tb.replaceChildren();
      if (!thu && !confirm(SM.thayThe(t.xac_nhan_rut, {nhan: nhan.value, dot: f.dot.value.trim(), n: Number(f.nguoi.value), nguoi: raters.length ? raters.join(", ") : t.moi_nguoi}))) return;
      SM.api("POST", "/api/admin/rating/sample", thanBody(f, nhan, raters, thu)).then(function (kq) {
        if (!kq.ok) { loi.textContent = SM.chuLoiChiTiet(kq, t); return; }
        tb.replaceChildren(chuKetQua(kq.data, thu, t));
        if (!thu) sauRut();
      });
    }
    f.addEventListener("submit", function (e) { e.preventDefault(); });
    var hang = h("div", {class: "hai-nut"}, h("button", {type: "button", class: "phu", onclick: function () { gui(true); }}, t.xem_truoc),
      h("button", {type: "button", onclick: function () { gui(false); }}, t.rut_that));
    return h("section", {class: "the"}, h("h2", {}, t.tao), f, chon.el, canhBao, hang, tb, loi);
  }

  /* Việc khóa/mở đợt, dạng mục menu. */
  function mucKhoa(d, t, taiLai) {
    return {ten: d.locked ? t.mo : t.khoa, chay: function () {
      if (!confirm(d.locked ? t.xac_nhan_mo : t.xac_nhan_khoa)) return;
      SM.api("POST", "/api/admin/rating/batches/" + encodeURIComponent(d.name) + "/" + (d.locked ? "unlock" : "lock"), {}).then(taiLai);
    }};
  }

  /* Menu "Thao tác" của một đợt (chỉ admin): khóa/mở, sửa người chấm, tải CSV, và xóa đợt (nguy hiểm, nằm cuối). */
  function menuDot(d, t, taiLai, khu) {
    var duong = "/api/admin/rating/batches/" + encodeURIComponent(d.name) + "/export/", ql = SM.mucQuanLyDot(d, t, khu, taiLai);
    return SM.menuThaoTac(t.menu_thao_tac, [mucKhoa(d, t, taiLai), ql.sua, {ten: t.xuat_diem, href: duong + "ratings.csv"}, {ten: t.xuat_khoa, href: duong + "key.csv"}, ql.xoa]);
  }

  function dongDot(d, t, laAdmin, taiLai, khu) {
    var xem = h("button", {class: "nho phu", type: "button", onclick: function () { sessionStorage.setItem("sm_dot", d.name); location.hash = "#/rating/answers"; }}, t.xem_muc);
    return h("tr", {}, h("td", {}, h("strong", {}, d.name), d.kieu_cu ? h("p", {class: "loi", role: "alert"}, t.kieu_cu) : null), h("td", {}, h("span", {class: "nhan nhan-" + d.data_label}, d.data_label)),
      h("td", {class: "so"}, SM.so(d.so_bai)), h("td", {class: "so"}, d.so_muc["1"] + " / " + d.so_muc["3"]), h("td", {class: "so"}, SM.so(d.so_diem)), h("td", {}, d.raters.join(", ")),
      h("td", {}, h("span", {class: "nhan " + (d.locked ? "nhan-do" : "nhan-xanh")}, d.locked ? t.da_khoa : t.dang_mo)),
      h("td", {}, h("div", {class: "thao-tac"}, xem, laAdmin ? menuDot(d, t, taiLai, khu) : null)));
  }

  function bangDot(dot, t, laAdmin, taiLai, khu) {
    var c = t.cot, tieuDe = [c.dot, c.nhan, c.bai, c.muc, c.diem, c.nguoi, c.trang_thai, c.thao_tac];
    return h("div", {}, h("div", {class: "cuon-ngang"}, h("table", {class: "bang"}, h("thead", {}, h("tr", {}, tieuDe.map(function (x) { return h("th", {}, x); }))),
      h("tbody", {}, dot.map(function (d) { return dongDot(d, t, laAdmin, taiLai, khu); })))), laAdmin ? h("p", {class: "mo-ta"}, t.canh_bao_khoa) : null);
  }

  SM.trang.mauCham = function (goc) {
    var t = SM.ui.mau_cham, laAdmin = SM.me.role === "admin", ds = h("div", {}, SM.ui.dang_tai), khu = h("div", {}), tbao = h("div", {});
    function tai(thongBao) {
      tbao.replaceChildren(typeof thongBao === "string" ? h("p", {class: "the the-vang", role: "status"}, thongBao) : "");
      SM.api("GET", "/api/admin/rating/batches").then(function (kq) {
        if (!kq.ok) ds.replaceChildren(h("p", {class: "loi"}, SM.chuLoi(kq.ma)));
        else ds.replaceChildren(kq.data.dot.length ? bangDot(kq.data.dot, t, laAdmin, tai, khu) : h("p", {class: "mo-ta"}, t.trong));
      });
    }
    goc.replaceChildren(h("section", {class: "trang"}, h("h1", {}, t.tieu_de), h("p", {class: "mo-ta"}, t.mo_ta),
      laAdmin ? formRut(t, tai) : h("p", {class: "the the-vang"}, t.chi_xem), h("section", {class: "the"}, h("h2", {}, t.danh_sach), tbao, khu, ds)));
    tai();
  };
})();
