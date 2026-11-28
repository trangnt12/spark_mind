/* Trang chủ của người chấm (#/rate-home) và trang chọn phần (#/rate khi chưa chọn mục).
   Dữ liệu từ GET /api/rate/home: tiến độ từng phần và thống kê CỦA CHÍNH người đăng nhập (không có điểm đã cho, không có số liệu người khác). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  SM.trang = SM.trang || {};
  var DA_HIEN_SLIDE = "sm_rate_slide_da_hien";   // sessionStorage: chỉ tự bật slide một lần mỗi lần mở trình duyệt

  function oSo(nhan, giaTri) { return h("div", {class: "o-so"}, h("span", {class: "o-nhan"}, nhan), h("span", {class: "o-gia-tri"}, SM.so(giaTri))); }

  function nutDi(ma, chu, chinh) { return h("a", {class: chinh ? "nut-chinh" : "nut-lien", href: "#/rate/" + ma}, chu); }

  /* Thẻ một phần: tổng, đã chấm, nháp, chưa chấm, thanh tiến độ, nút bắt đầu/tiếp tục và xem lại. */
  function theMotPhan(p) {
    var t = SM.ui.rate_home, cb = SM.ui.cham_bai, xong = p.xong === p.tong;
    var ten = p.game === 1 ? cb.ten_phan1 : cb.ten_phan2, nhanTien = SM.thayThe(t.tien_do, {n: p.xong, tong: p.tong});
    var tiep = xong ? null : nutDi(p.ma_tiep, p.xong + p.nhap === 0 ? t.bat_dau : t.tiep_tuc, true);
    return h("article", {class: "the the-phan"}, h("h3", {}, ten),
      h("div", {class: "luoi-o"}, oSo(p.game === 1 ? t.tong_y : t.tong_bai, p.tong), oSo(t.da_cham, p.xong), oSo(t.nhap, p.nhap), oSo(t.chua, p.chua)),
      h("p", {class: "mo-ta"}, nhanTien), h("progress", {max: p.tong || 1, value: p.xong, "aria-label": nhanTien + " · " + ten}),
      h("div", {class: "thao-tac"}, tiep, nutDi(p.ma_dau, t.xem_lai, xong)));
  }

  /* "Việc của bạn": mỗi đợt hai thẻ (Phần 1, Phần 2). Dùng cả ở trang chủ và trang chọn phần. */
  SM.rateHome = {
    viec: function (d) {
      var t = SM.ui.rate_home;
      return h("section", {class: "viec-cua-ban"}, h("h2", {}, t.viec), d.dot.map(function (dot) {
        return h("div", {class: "dot-viec"}, h("h3", {class: "ten-dot"}, SM.thayThe(t.dot, {ten: dot.name}), dot.locked ? h("span", {class: "nhan nhan-vang"}, t.da_khoa) : null),
          h("div", {class: "luoi-2"}, dot.phan.map(theMotPhan)));
      }));
    },
    khongCoBai: function () {
      var t = SM.ui.rate_home;
      return h("div", {class: "the the-vang"}, h("p", {class: "gt-muc"}, t.khong_co_bai), h("p", {class: "mo-ta"}, t.khong_co_bai_phu));
    }
  };

  function dongThongKe(nhan, giaTri) { return h("div", {class: "o-so"}, h("span", {class: "o-nhan"}, nhan), h("span", {class: "o-gia-tri chu-nho"}, giaTri)); }

  /* Thống kê cá nhân: thời gian trung bình, ước tính còn lại, lần chấm gần nhất, số mục hôm nay. KHÔNG hiện phân bố điểm. */
  function thongKe(ca) {
    var t = SM.ui.rate_home, tg = t.thoi_gian;
    var o = [];
    [["phan1", t.ten_phan1], ["phan2", t.ten_phan2]].forEach(function (p) {
      o.push(dongThongKe(SM.thayThe(t.tb_phan, {phan: p[1]}), SM.thoiLuong(ca[p[0]].tb_giay, tg)));
      o.push(dongThongKe(SM.thayThe(t.con_lai, {phan: p[1]}), SM.thoiLuong(ca[p[0]].con_lai_giay, tg)));
    });
    o.push(dongThongKe(t.lan_cuoi, ca.lan_cuoi ? SM.gio(ca.lan_cuoi) : t.chua_cham), dongThongKe(t.hom_nay, SM.so(ca.hom_nay)));
    return h("section", {class: "the"}, h("h2", {}, t.thong_ke), h("p", {class: "mo-ta"}, t.ghi_rieng), h("div", {class: "luoi-o"}, o));
  }

  /* Bộ slide lần đầu: lớp phủ có nút Bỏ qua. Không bao giờ bị kẹt: Esc hoặc Bỏ qua đều đóng. */
  function moSlideLanDau(goc, the) {
    SM.rateGuide.tai().then(function (kq) {
      if (!kq.ok) return;
      var dong = function () { lop.remove(); };
      var s = SM.rateGuide.dungSlide(kq.data, {khiBoQua: dong, khiXong: function () { dong(); the.classList.add("an"); }});
      var lop = h("div", {class: "lop-slide", role: "dialog", "aria-modal": "true", "aria-label": kq.data.huong_dan.tieu_de}, h("div", {class: "lop-slide-hop"}, s.el));
      lop.addEventListener("keydown", function (e) { if (e.key === "Escape") dong(); });
      goc.appendChild(lop);
      s.el.focus();
    });
  }

  function theNhac(goc) {
    var t = SM.ui.rate_home;
    var the = h("section", {class: "the the-vang the-nhac", role: "region", "aria-label": t.nhac_tieu_de}, h("h2", {}, t.nhac_tieu_de), h("p", {}, t.nhac_mo_ta),
      h("div", {class: "thao-tac"}, h("button", {type: "button", onclick: function () { moSlideLanDau(goc, the); }}, t.xem_slide),
        h("a", {class: "nut-lien", href: "#/rate-guide"}, t.xem_huong_dan)));
    return the;
  }

  function khoiBatDau() {
    var t = SM.ui.rate_home;
    return h("section", {class: "the"}, h("h2", {}, t.bd_tieu_de), h("p", {class: "mo-ta"}, t.bd_mo_ta),
      h("div", {class: "thao-tac"}, h("a", {class: "nut-lien", href: "#/rate-guide"}, t.xem_huong_dan), h("a", {class: "nut-lien", href: "#/rate-guide"}, t.xem_slide)));
  }

  function veTrangChu(goc, d) {
    var t = SM.ui.rate_home, the = d.da_xem_huong_dan ? null : theNhac(goc);
    var viec = d.dot.length ? SM.rateHome.viec(d) : SM.rateHome.khongCoBai();
    goc.replaceChildren(h("section", {class: "trang trang-chu-cham"}, h("h1", {}, SM.thayThe(t.chao, {ten: d.ten})), h("p", {class: "mo-ta"}, t.chao_phu),
      the, viec, d.dot.length ? thongKe(d.ca_nhan) : null, khoiBatDau()));
    if (the && !sessionStorage.getItem(DA_HIEN_SLIDE)) { sessionStorage.setItem(DA_HIEN_SLIDE, "1"); moSlideLanDau(goc, the); }
  }

  function veLoi(goc, ma) { goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, SM.chuLoi(ma)))); }

  SM.trang.rateHome = function (goc) {
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    SM.api("GET", "/api/rate/home").then(function (kq) { if (kq.ok) veTrangChu(goc, kq.data); else veLoi(goc, kq.ma); });
  };

  /* #/rate khi chưa chọn mục: chỉ hiện các thẻ phần để chọn. */
  SM.trang.chonPhan = function (goc) {
    var cb = SM.ui.cham_bai;
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    SM.api("GET", "/api/rate/home").then(function (kq) {
      if (!kq.ok) { veLoi(goc, kq.ma); return; }
      goc.replaceChildren(h("section", {class: "trang"}, h("h1", {}, cb.tieu_de), h("p", {class: "mo-ta"}, cb.mo_ta),
        kq.data.dot.length ? SM.rateHome.viec(kq.data) : SM.rateHome.khongCoBai()));
    });
  };
})();
