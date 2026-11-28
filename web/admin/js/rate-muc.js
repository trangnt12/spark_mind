/* Ô chấm của MỘT mục trong trang chấm bài: Phần 1 là một dòng gọn (đồ vật, ý, ô chọn nhóm), Phần 2 là một thẻ (tình huống, bản gốc của AI, ý tưởng, ba ô điểm).
   Nhóm A–H, X và tên ba tiêu chí lấy từ rating_guide.json (tham số ctx.huongDan). ctx = {huongDan, t (SM.ui.cham_bai), khoa, khiDoi(c)}. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;

  function luaNhom(g) {
    return g.game1.nhom.map(function (n) { return {v: n.ma, t: n.ma + " · " + n.ten}; }).concat([{v: "X", t: "X · " + g.game1.khong_cham_duoc.ten}]);
  }

  function luaDiem() {
    return [1, 2, 3, 4, 5].map(function (d) { return {v: d, t: String(d)}; }).concat([{v: "X", t: "X"}]);
  }

  function chon(id, giaTri, lua, ctx, nhan) {
    var s = h("select", {id: id, "aria-label": nhan, disabled: ctx.khoa}, h("option", {value: ""}, ctx.t.chua_chon), lua.map(function (o) { return h("option", {value: String(o.v)}, o.t); }));
    s.value = giaTri === undefined || giaTri === null ? "" : String(giaTri);
    return s;
  }

  function oGhiChu(muc, ctx) {
    var o = h("input", {type: "text", class: "o-ghi-chu", maxlength: 1000, placeholder: ctx.t.ghi_chu_goi_y, "aria-label": ctx.t.ghi_chu, disabled: ctx.khoa});
    o.value = (muc.rating && muc.rating.ghi_chu) || "";
    return o;
  }

  /* Các ô chọn điểm của mục: {khóa điểm: <select>}. */
  function cacO(muc, ctx) {
    var cu = (muc.rating && muc.rating.diem) || {}, id = "o-" + muc.item_code;
    if (muc.game === 1) return {nhom: chon(id, cu.nhom, luaNhom(ctx.huongDan), ctx, ctx.t.nhom)};
    var o = {};
    ctx.huongDan.game3.tieu_chi.forEach(function (c) { o[c.ma] = chon(id + "-" + c.ma, cu[c.ma], luaDiem(), ctx, c.ten); });
    return o;
  }

  function veY(muc, c, ctx) {
    var n = muc.noi_dung;
    return h("div", {class: "hang-y", "data-ma": muc.item_code},
      h("div", {class: "y-noi"}, h("span", {class: "y-do-vat"}, ctx.t.do_vat + ": " + n.do_vat), h("span", {class: "y-chu"}, n.cong_dung)),
      h("div", {class: "y-chon"}, c.o.nhom), c.ghiChu);
  }

  function veOChon(muc, c, ctx) {
    return ctx.huongDan.game3.tieu_chi.map(function (tc) {
      return h("label", {class: "truong-nhap o-diem", for: c.o[tc.ma].id}, h("span", {}, tc.ten), h("span", {class: "mo-ta"}, tc.hoi), c.o[tc.ma]);
    });
  }

  function veBai2(muc, c, ctx) {
    var n = muc.noi_dung, t = ctx.t;
    return h("article", {class: "the the-bai2", "data-ma": muc.item_code}, h("h3", {}, n.tinh_huong),
      h("p", {class: "o-nhan"}, t.ai_goc), h("blockquote", {class: "khung-ai-goc"}, n.ai_goc),
      h("p", {class: "o-nhan"}, t.y_tuong), h("p", {class: "y-tuong-nguoi-choi"}, n.y_tuong),
      h("div", {class: "luoi-diem"}, veOChon(muc, c, ctx)), c.ghiChu);
  }

  SM.rateMuc = {
    /* Dựng ô chấm của một mục. Trả {ma, game, el, o, ghiChu, du(), lay(), danhDau(bool)}. */
    dung: function (muc, ctx) {
      var c = {ma: muc.item_code, game: muc.game, o: cacO(muc, ctx), ghiChu: oGhiChu(muc, ctx)};
      var khoa = SM.rateBai.khoaDiem(muc.game, ctx.huongDan);
      c.el = muc.game === 1 ? veY(muc, c, ctx) : veBai2(muc, c, ctx);
      c.lay = function () {
        var diem = {};
        Object.keys(c.o).forEach(function (k) { if (c.o[k].value !== "") diem[k] = /^\d$/.test(c.o[k].value) ? Number(c.o[k].value) : c.o[k].value; });
        return {item_code: c.ma, diem: diem, ghi_chu: c.ghiChu.value};
      };
      c.du = function () { return SM.rateBai.duDiem(khoa, c.lay().diem); };
      c.danhDau = function (chua) { c.el.classList.toggle("chua-du", chua); };
      Object.keys(c.o).forEach(function (k) { c.o[k].addEventListener("change", function () { ctx.khiDoi(c); }); });
      c.ghiChu.addEventListener("input", function () { ctx.khiDoi(c); });
      return c;
    }
  };
})();
