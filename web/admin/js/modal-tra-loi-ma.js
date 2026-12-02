/* Khung "Xem câu trả lời" của MỘT mã tham gia (chỉ admin; nút mắt ở bảng Mã tham gia). Dữ liệu từ GET /api/admin/codes/{id}/answers.
   Chỉ nhận diện bằng mã: máy chủ không trả participant_id, email, số điện thoại, IP hay tên. Mọi chữ hiện qua textContent (SM.h), không innerHTML.
   Bàn phím: Esc đóng, Tab quay vòng trong khung, đóng xong trả tiêu điểm về nút mắt đã bấm. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  SM.trang = SM.trang || {};

  function quayVong(e, hop) {
    var ds = hop.querySelectorAll("button");
    if (e.key !== "Tab" || !ds.length) return;
    var dau = ds[0], cuoi = ds[ds.length - 1];
    if (e.shiftKey && document.activeElement === dau) { e.preventDefault(); cuoi.focus(); }
    else if (!e.shiftKey && document.activeElement === cuoi) { e.preventDefault(); dau.focus(); }
  }

  function giaTri(v, t) {
    if (v === null || v === undefined || v === "") return h("span", {class: "mo-ta"}, "—");
    return typeof v === "boolean" ? (v ? SM.ui.du_lieu.co : SM.ui.du_lieu.khong) : String(v);
  }

  /* Bảng "nhãn: giá trị" cho form B và C1–C5. */
  function bangTruong(ds, t) {
    if (!ds) return h("p", {class: "mo-ta"}, t.chua_lam);
    return h("table", {class: "bang bang-chi-tiet"}, h("tbody", {}, ds.map(function (f) {
      return h("tr", {}, h("th", {scope: "row"}, f.nhan), h("td", {}, giaTri(f.gia_tri, t)));
    })));
  }

  function soDo(g, t) {
    var dong = [];
    if (g.duration_sec !== null && g.duration_sec !== undefined) dong.push(g.duration_sec + " " + t.giay);
    dong.push(g.da_nop ? t.da_nop : t.chua_nop);
    if (g.over_time) dong.push(t.nop_tre);
    return h("p", {class: "mo-ta"}, dong.join(" · "));
  }

  function khoiGame1(g, t) {
    var y = g.tra_loi.ideas || [];
    return h("div", {}, soDo(g, t), y.length ? h("ol", {class: "ds-y"}, y.map(function (x) { return h("li", {}, typeof x === "string" ? x : JSON.stringify(x)); })) : h("p", {class: "mo-ta"}, t.khong_co_y));
  }

  function khoiGame2(g, t) {
    var a = g.tra_loi, ds = [["selected_ids", (a.selected_ids || []).join(", ")], ["score", a.score], ["n_correct", a.n_correct], ["n_wrong", a.n_wrong]];
    return h("div", {}, soDo(g, t), h("table", {class: "bang bang-chi-tiet"}, h("tbody", {}, ds.map(function (d) {
      return h("tr", {}, h("th", {scope: "row"}, t.game2_truong[d[0]]), h("td", {}, giaTri(d[1], t)));
    }))));
  }

  function khoiGame3(g, t) {
    var cac = g.tra_loi.tinh_huong || [];
    return h("div", {}, soDo(g, t), cac.map(function (m) {
      return h("div", {class: "muc-game3"}, h("strong", {}, m.tinh_huong_id),
        h("span", {class: "mo-ta"}, " · " + m.so_tu + " " + SM.ui.du_lieu.game3.so_tu + " · " + m.so_lan_dan + " " + SM.ui.du_lieu.game3.so_lan_dan + " · " +
          m.so_lan_roi_tab + " " + SM.ui.du_lieu.game3.so_lan_roi_tab + " · " + m.thoi_gian_lam + " " + SM.ui.du_lieu.game3.thoi_gian_lam),
        h("p", {class: "noi-dung-game3"}, m.noi_dung));
    }));
  }

  function khoi(tieuDe, noi) { return h("section", {class: "khoi-xem"}, h("h3", {}, tieuDe), noi); }

  function veDau(d, t) {
    var du = SM.ui.du_lieu;
    var co = d.co.length ? h("span", {}, d.co.map(function (c) { return h("span", {class: "nhan nhan-vang"}, c); })) : h("span", {class: "mo-ta"}, t.khong_co_co);
    return h("div", {class: "dau-xem"}, h("p", {}, h("strong", {}, t.ma + ": "), d.ma, " ", h("span", {class: "nhan nhan-" + d.nhan}, du.nhan[d.nhan] || d.nhan)),
      h("p", {}, h("strong", {}, t.co + ": "), co, h("span", {class: "mo-ta"}, " " + SM.thayThe(t.so_co, {n: d.so_co}))),
      d.da_dung ? null : h("p", {class: "mo-ta"}, t.chua_dung));
  }

  function veNoiDung(d) {
    var t = SM.ui.xem_ma;
    var game = function (g, ve) { return g ? ve(g, t) : h("p", {class: "mo-ta"}, t.chua_lam); };
    return h("div", {}, h("p", {class: "mo-ta"}, t.rieng_tu), veDau(d, t), khoi(t.form_b, bangTruong(d.form_b, t)), khoi(t.tu_danh_gia, bangTruong(d.tu_danh_gia, t)),
      khoi(t.game1, game(d.game1, khoiGame1)), khoi(t.game2, game(d.game2, khoiGame2)), khoi(t.game3, game(d.game3, khoiGame3)));
  }

  /* id: _id của mã (từ dòng bảng); nutMo: nút mắt đã bấm. */
  SM.trang.moXemTraLoiMa = function (id, nutMo) {
    var t = SM.ui.xem_ma, noi = h("div", {}, SM.ui.dang_tai);
    var dong = function () { lop.remove(); if (nutMo && nutMo.focus) nutMo.focus(); };
    var nutDong = h("button", {type: "button", class: "phu nho", onclick: dong}, t.dong);
    var hop = h("div", {class: "hop-xem", role: "dialog", "aria-modal": "true", "aria-label": t.tieu_de},
      h("div", {class: "hop-xem-dau"}, h("h2", {}, t.tieu_de), nutDong), h("div", {class: "hop-xem-noi"}, noi));
    var lop = h("div", {class: "lop-xem"}, h("div", {class: "lop-xem-man", onclick: dong}), hop);
    hop.addEventListener("keydown", function (e) { if (e.key === "Escape") dong(); else quayVong(e, hop); });
    document.body.appendChild(lop);
    nutDong.focus();
    SM.api("GET", "/api/admin/codes/" + encodeURIComponent(id) + "/answers").then(function (kq) {
      noi.replaceChildren(kq.ok ? veNoiDung(kq.data) : h("p", {class: "loi", role: "alert"}, SM.chuLoi(kq.ma)));
    });
    return {dong: dong, el: lop};
  };
})();
