/* Ô chấm của MỘT mục trong trang chấm bài. Phần 1: một thẻ gọn (đồ vật, ý của người chơi, hàng nút chọn nhóm). Phần 2: một thẻ rộng
   (tình huống, "AI viết" và "Người chơi viết" cạnh nhau, ba hàng chấm điểm). Nhóm A–H, X, tên tiêu chí, câu hỏi ngắn và mốc 1/3/5 đều lấy từ
   rating_guide.json (ctx.huongDan), không viết cứng chữ. ctx = {huongDan, t (SM.ui.cham_bai), khoa, khiDoi(c)}. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var DIEM = ["1", "2", "3", "4", "5", "X"];

  function luaNhom(g) {
    return g.game1.nhom.concat([g.game1.khong_cham_duoc]).map(function (n) {
      return {v: n.ma, lop: n.ma === "X" ? "nut-x" : "", noi: [h("b", {class: "chu-nhom"}, n.ma), " ", n.ten_ngan || n.ten]};
    });
  }

  function luaDiem() {
    return DIEM.map(function (d) { return {v: d, lop: "diem-" + d.toLowerCase(), noi: d}; });
  }

  function phimTat(lua) {
    var p = {};
    lua.forEach(function (l) { p[String(l.v).toLowerCase()] = String(l.v); });
    return p;
  }

  function nutChon(id, nhan, giaTri, lua, ctx, lop) {
    return SM.rateNutChon.dung({id: id, nhan: nhan, lua: lua, giaTri: giaTri, khoa: ctx.khoa, lop: lop, phim: phimTat(lua), khiDoi: function () { ctx.khiDoiO(); }});
  }

  /* Ô ghi chú ẩn: có nút chữ "+ Ghi chú" để mở/đóng. Có sẵn ghi chú đã lưu thì mở sẵn. */
  function oGhiChu(muc, ctx) {
    var t = ctx.t, o = h("input", {type: "text", class: "o-ghi-chu", maxlength: 1000, placeholder: t.ghi_chu_goi_y, "aria-label": t.ghi_chu, disabled: ctx.khoa});
    o.value = (muc.rating && muc.rating.ghi_chu) || "";
    o.hidden = o.value === "";
    var nut = h("button", {type: "button", class: "nut-chu nho-chu", "aria-expanded": "false"});
    var ve = function () {
      var mo = !o.hidden;
      nut.textContent = mo ? t.ghi_chu_an : (o.value ? t.ghi_chu_co : t.ghi_chu_them);
      nut.setAttribute("aria-expanded", mo ? "true" : "false");
    };
    nut.addEventListener("click", function () { o.hidden = !o.hidden; ve(); if (!o.hidden) o.focus(); });
    ve();
    return {o: o, vung: h("div", {class: "vung-ghi-chu"}, nut, o)};
  }

  /* Ô lý do khi chọn H hoặc X (Phần 1), hoặc X ở một tiêu chí bất kỳ (Phần 2). Không còn thuộc trường hợp đó thì ẩn nhưng GIỮ chữ đã gõ
     (phòng khi đổi lại); chữ chỉ được gửi lên server khi còn bắt buộc (xem lay()). Số ký tự tối thiểu/tối đa lấy từ rating_guide.json. */
  function oLyDo(muc, ctx) {
    var t = ctx.t, cau = ctx.huongDan.game1.ly_do_h;
    var o = h("input", {type: "text", class: "o-ly-do-h", maxlength: cau.toi_da, placeholder: t.ly_do_h_goi_y, "aria-label": t.ly_do_h, disabled: ctx.khoa});
    o.value = (muc.rating && muc.rating.group_note) || "";
    return {o: o, vung: h("div", {class: "vung-ly-do-h", hidden: true}, o), cau: cau};
  }

  /* Dấu tick xanh "đã chấm đủ" (kèm chữ cho trình đọc màn hình, không chỉ dựa vào màu). */
  function dauTick(t) {
    return h("span", {class: "dau-tick"}, SM.icon("check", 18), h("span", {class: "chi-doc"}, t.da_cham_du));
  }

  function veY(muc, c, ctx) {
    var n = muc.noi_dung;
    return h("article", {class: "hang-y", "data-ma": muc.item_code}, dauTick(ctx.t),
      h("div", {class: "y-noi"}, h("span", {class: "y-do-vat"}, ctx.t.do_vat + ": " + n.do_vat), h("span", {class: "y-chu"}, n.cong_dung)),
      h("div", {class: "y-chon"}, c.o.nhom.el, c.lyDoVung, c.ghiChuVung));
  }

  /* Biểu tượng "?" cạnh tên tiêu chí: rê chuột, chạm hoặc Tab tới để xem mốc 1, 3, 5 ngắn gọn. */
  function goiYMoc(tc, id, ctx) {
    var noi = h("span", {class: "noi-goi-y", role: "tooltip", id: id}, ["1", "3", "5"].map(function (d) { return h("span", {class: "dong-moc"}, h("b", {}, d + ": "), tc.moc[d]); }));
    var vung = h("span", {class: "goi-y-moc"});
    var nut = h("button", {type: "button", class: "nut-hoi", "aria-label": SM.thayThe(ctx.t.xem_moc, {ten: tc.ten}), "aria-describedby": id}, "?");
    nut.addEventListener("click", function () { vung.classList.toggle("mo"); });
    nut.addEventListener("blur", function () { vung.classList.remove("mo"); });
    nut.addEventListener("keydown", function (e) { if (e.key === "Escape") vung.classList.remove("mo"); });
    vung.append(nut, noi);
    return vung;
  }

  function veHangDiem(tc, c, muc, ctx) {
    var g = c.o[tc.ma];
    return h("div", {class: "hang-diem", "data-tc": tc.ma},
      h("div", {class: "hang-diem-chu"}, h("div", {class: "hang-diem-ten"}, h("strong", {}, tc.ten), goiYMoc(tc, "goi-y-" + muc.item_code + "-" + tc.ma, ctx)),
        h("p", {class: "cau-hoi"}, tc.hoi_ngan)), g.el);
  }

  function veBai2(muc, c, ctx) {
    var n = muc.noi_dung, t = ctx.t;
    return h("article", {class: "the the-bai2", "data-ma": muc.item_code}, dauTick(t), h("h3", {}, n.tinh_huong),
      h("div", {class: "hai-khung"},
        h("div", {class: "khung-ai"}, h("p", {class: "o-nhan"}, t.ai_goc), h("p", {class: "chu-khung"}, n.ai_goc)),
        h("div", {class: "khung-nguoi"}, h("p", {class: "o-nhan"}, t.y_tuong), h("p", {class: "y-tuong-nguoi-choi"}, n.y_tuong))),
      ctx.huongDan.game3.tieu_chi.map(function (tc) { return veHangDiem(tc, c, muc, ctx); }), c.lyDoVung, c.ghiChuVung);
  }

  /* Các hàng nút của mục: {khóa điểm: nhóm nút}. Phần 1 chỉ có "nhom". */
  function cacO(muc, ctx) {
    var cu = (muc.rating && muc.rating.diem) || {}, id = "o-" + muc.item_code;
    if (muc.game === 1) return {nhom: nutChon(id, ctx.t.nhom, cu.nhom, luaNhom(ctx.huongDan), ctx, "nhom-nhom")};
    var o = {};
    ctx.huongDan.game3.tieu_chi.forEach(function (tc) { o[tc.ma] = nutChon(id + "-" + tc.ma, tc.ten, cu[tc.ma], luaDiem(), ctx, "nhom-diem"); });
    return o;
  }

  /* Dải chú thích nhóm cố định phía trên Phần 1: tên nhóm, rê chuột hoặc chạm (focus) để xem ví dụ rất ngắn. */
  function chuThichNhom(huongDan, t) {
    var g = huongDan.game1;
    return h("ul", {class: "chu-thich-nhom", "aria-label": t.chu_thich_nhom}, g.nhom.concat([g.khong_cham_duoc]).map(function (n) {
      var vd = n.vi_du || n.mo_ta || "";
      return h("li", {class: "chip-nhom", tabindex: "0", "data-goi-y": vd, "aria-label": n.ma + " " + (n.ten_ngan || n.ten) + (vd ? ": " + vd : "")},
        h("b", {class: "chu-nhom"}, n.ma), " ", n.ten_ngan || n.ten);
    }));
  }

  /* Nối các hàng nút của cả bài thành một chuỗi: bấm phím tắt xong thì tiêu điểm nhảy sang hàng kế. */
  function noiHang(cac) {
    var ds = [];
    cac.forEach(function (c) { c.dsO.forEach(function (g) { ds.push(g); }); });
    ds.forEach(function (g, i) { g.ke = ds[i + 1] || null; });
  }

  function dung(muc, ctx) {
    var gc = oGhiChu(muc, ctx), c = {ma: muc.item_code, game: muc.game, ghiChu: gc.o, ghiChuVung: gc.vung};
    var ld = oLyDo(muc, ctx);
    c.lyDo = ld.o; c.lyDoVung = ld.vung;
    var khoa = SM.rateBai.khoaDiem(muc.game, ctx.huongDan), cx = Object.assign({}, ctx, {khiDoiO: function () { c.capNhat(); ctx.khiDoi(c); }});
    c.o = cacO(muc, cx);
    c.dsO = Object.keys(c.o).map(function (k) { return c.o[k]; });
    c.el = muc.game === 1 ? veY(muc, c, ctx) : veBai2(muc, c, ctx);
    c.lay = function () {
      var diem = {};
      Object.keys(c.o).forEach(function (k) { var v = c.o[k].lay(); if (v !== "") diem[k] = /^\d$/.test(v) ? Number(v) : v; });
      var kq = {item_code: c.ma, diem: diem, ghi_chu: c.ghiChu.value};
      if (c.canLyDo(diem)) kq.group_note = c.lyDo.value;   // KHÔNG gửi lý do nếu không còn H/X
      return kq;
    };
    c.canLyDo = function (diem) {
      diem = diem || c.lay().diem;
      if (muc.game === 1) return diem.nhom === ld.cau.ma_nhom || diem.nhom === "X";
      return Object.keys(diem).some(function (k) { return diem[k] === "X"; });
    };
    /* Đổi chữ gợi ý theo lựa chọn: H (không thuộc A–G) khác với X (không chấm được). */
    function veLyDo() {
      var laH = muc.game === 1 && c.lay().diem.nhom !== "X";   // chưa chọn thì để sẵn chữ của nhóm H (ô đang ẩn)
      c.lyDoVung.hidden = !c.canLyDo();
      c.lyDo.setAttribute("placeholder", laH ? ctx.t.ly_do_h_goi_y : ctx.t.ly_do_x_goi_y);
      c.lyDo.setAttribute("aria-label", laH ? ctx.t.ly_do_h : ctx.t.ly_do_x);
    }
    /* Bắt buộc lý do mà còn ngắn hơn mức tối thiểu (sau khi bỏ khoảng trắng thừa). */
    c.thieuLyDo = function () { return c.canLyDo() && Array.from(c.lyDo.value.replace(/\s+/g, " ").trim()).length < ld.cau.toi_thieu; };
    c.du = function () { return SM.rateBai.duDiem(khoa, c.lay().diem) && !c.thieuLyDo(); };
    c.capNhat = function () {
      c.el.classList.toggle("da-du", c.du());
      veLyDo();
    };
    c.danhDau = function (chua) {
      c.el.classList.toggle("chua-du", chua);
      Object.keys(c.o).forEach(function (k) {
        var hang = c.o[k].el.parentNode;
        if (hang && hang.classList) hang.classList.toggle("hang-thieu", chua && c.o[k].lay() === "");
      });
    };
    c.ghiChu.addEventListener("input", function () { ctx.khiDoi(c); });
    c.lyDo.addEventListener("input", function () { c.capNhat(); ctx.khiDoi(c); });
    c.capNhat();
    return c;
  }

  SM.rateMuc = {dung: dung, noiHang: noiHang, chuThichNhom: chuThichNhom};
})();
