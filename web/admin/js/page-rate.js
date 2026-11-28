/* Trang chấm bài (#/rate/<mã mục>). Chấm theo HAI PHẦN riêng: Phần 1 (game 1) và Phần 2 (game 3); một phần = các mục cùng đợt, cùng game, theo thứ tự đã trộn.
   Bố cục rộng: trái là nội dung cần đọc, phải là khung chấm điểm cố định khi cuộn (màn hẹp thì xếp dọc).
   Người chấm chỉ thấy mục được giao và điểm của chính mình. Điểm được lưu khi bấm "Lưu và tiếp theo", khi chuyển mục, hoặc khi rời trang.
   Thời gian chấm đo ở trình duyệt (trừ lúc ẩn tab). Cách lưu điểm, thang điểm, mã nhóm không đổi: chỉ đổi cách hiển thị. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var huongDan = null;     // hướng dẫn chấm (content/rating_guide.json), tải một lần
  var dangMo = null;       // mục đang mở: {code, lay(): thân yêu cầu lưu, ban: có thay đổi chưa lưu, tg: bộ đo giờ}
  SM.trang = SM.trang || {};

  function P() { return SM.ratePhan; }

  /* Bộ đo thời gian: cộng dồn giây khi tab đang hiện. */
  function boDoGio() {
    var tong = 0, bat = document.hidden ? null : Date.now();
    function dung() { if (bat !== null) { tong += Date.now() - bat; bat = null; } }
    function chay() { if (bat === null && !document.hidden) bat = Date.now(); }
    function ghi() { if (document.hidden) dung(); else chay(); }
    document.addEventListener("visibilitychange", ghi);
    return {giay: function () { dung(); chay(); return Math.round(tong / 1000); },
      xong: function () { document.removeEventListener("visibilitychange", ghi); }};
  }

  function luu(m, khiXong) {
    var t = m.tg.giay();
    return SM.api("PUT", "/api/rate/items/" + encodeURIComponent(m.code) + "/rating", {diem: m.lay().diem, ghi_chu: m.lay().ghi_chu, thoi_gian_cham_giay: m.daGui ? 0 : t})
      .then(function (kq) { if (kq.ok) { m.daGui = true; m.ban = false; } if (khiXong) khiXong(kq); return kq; });
  }

  /* Lưu mục trước đó nếu còn thay đổi (khi người dùng bấm Back, đổi menu...). */
  function luuNeuBan() {
    var m = dangMo;
    if (!m) return Promise.resolve();
    dangMo = null;
    m.tg.xong();
    return m.ban && !m.khoa ? luu(m) : Promise.resolve();
  }
  SM.trang.roiChamBai = luuNeuBan;   // app.js gọi khi người chấm sang trang khác

  function chonMa(duong) { var m = /^\/rate\/([A-Za-z0-9-]+)$/.exec(duong); return m ? m[1] : null; }

  function chon(id, giaTri, lua, khoa, t) {
    var s = h("select", {id: id, disabled: khoa}, h("option", {value: ""}, t.chua_chon), lua.map(function (o) { return h("option", {value: String(o.v)}, o.t); }));
    s.value = giaTri === undefined || giaTri === null ? "" : String(giaTri);
    return s;
  }

  function nhan(chu, o, phu) {
    return h("label", {class: "truong-nhap", for: o.id}, h("span", {}, chu), phu ? h("span", {class: "mo-ta"}, phu) : null, o);
  }

  function noiDungGame1(muc, t) {
    var c = muc.noi_dung, g = t.g1;
    return [h("p", {class: "o-nhan"}, g.do_vat), h("p", {class: "gt-muc gt-lon"}, c.do_vat),
      h("p", {class: "o-nhan"}, g.cong_dung), h("p", {class: "gt-muc gt-lon"}, c.cong_dung)];
  }

  function noiDungGame3(muc, t) {
    var c = muc.noi_dung, g = t.g3;
    return [h("p", {class: "o-nhan"}, g.tinh_huong), h("p", {class: "gt-muc gt-lon"}, c.tinh_huong),
      h("p", {class: "o-nhan"}, g.ai_goc), h("blockquote", {class: "khung-ai-goc gt-lon"}, c.ai_goc),
      h("p", {class: "o-nhan"}, g.y_tuong), h("p", {class: "gt-muc gt-lon y-nguoi-choi"}, c.y_tuong)];
  }

  /* Các ô chọn điểm của mục (cách chọn không đổi so với trước). */
  function cacO(muc, cu, khoa, t) {
    var o = {}, hang = [];
    if (muc.game === 1) {
      var lua = huongDan.game1.nhom.map(function (n) { return {v: n.ma, t: n.ma + " · " + n.ten}; }).concat([{v: "X", t: "X · " + huongDan.game1.khong_cham_duoc.ten}]);
      o.nhom = chon("o-nhom", cu.nhom, lua, khoa, t);
      hang.push(nhan(t.g1.nhom, o.nhom));
    } else {
      var thang = [1, 2, 3, 4, 5].map(function (d) { return {v: d, t: String(d)}; }).concat([{v: "X", t: "X"}]);
      huongDan.game3.tieu_chi.forEach(function (c) { o[c.ma] = chon("o-" + c.ma, cu[c.ma], thang, khoa, t); hang.push(nhan(c.ten, o[c.ma], c.hoi)); });
    }
    return {o: o, hang: hang};
  }

  /* Khung chấm điểm; trả {phanTu, o, ghiChu, lay(), du(): đã chọn đủ các ô chưa}. */
  function oChonDiem(muc, t) {
    var cu = (muc.rating && muc.rating.diem) || {}, khoa = muc.locked, ghiChu = h("textarea", {id: "ghi-chu", rows: 2, maxlength: 1000, disabled: khoa});
    ghiChu.value = (muc.rating && muc.rating.ghi_chu) || "";
    var c = cacO(muc, cu, khoa, t), o = c.o;
    return {phanTu: [h("div", {class: "luoi-chon"}, c.hang), nhan(t.ghi_chu, ghiChu)], o: o, ghiChu: ghiChu,
      du: function () { return Object.keys(o).every(function (k) { return o[k].value !== ""; }); },
      lay: function () {
        var diem = {};
        Object.keys(o).forEach(function (k) { if (o[k].value !== "") diem[k] = /^\d$/.test(o[k].value) ? Number(o[k].value) : o[k].value; });
        return {diem: diem, ghi_chu: ghiChu.value};
      }};
  }

  function chuyenToi(ds, i) { if (i >= 0 && i < ds.length) location.hash = "#/rate/" + ds[i].item_code; }

  /* Hàng số mục có màu: đã chấm, nháp, chưa chấm, mục đang xem. Bấm số để nhảy tới mục đó. */
  function hangSoMuc(ds, i, t, nhay) {
    var ten = {xong: t.tt_xong, nhap: t.tt_nhap, chua: t.tt_chua};
    var nut = ds.map(function (m, k) {
      var dang = k === i;
      return h("button", {type: "button", class: "so-muc so-" + m.trang_thai + (dang ? " so-dang" : ""), "aria-current": dang ? "true" : null,
        "aria-label": SM.thayThe(t.muc_nhay, {i: k + 1, tt: dang ? t.tt_dang : ten[m.trang_thai]}), onclick: function () { nhay(k); }}, String(k + 1));
    });
    var thich = ["xong", "nhap", "chua", "dang"].map(function (k) {
      return h("span", {class: "chu-thich"}, h("i", {class: "so-mau so-" + (k === "dang" ? "chua so-dang" : k), "aria-hidden": "true"}), t["tt_" + k]);
    });
    return h("nav", {class: "the so-muc-khung", "aria-label": t.ds_muc}, h("div", {class: "luoi-so-muc"}, nut), h("p", {class: "mo-ta chu-thich-dong"}, thich));
  }

  function thanhTienDoPhan(ds, game, t) {
    var k = P().dem(ds), chu = SM.thayThe(SM.ui.rate_home.tien_do, {n: k.xong, tong: ds.length});
    return h("div", {class: "tien-do-cham"}, h("p", {class: "mo-ta"}, P().tenPhan(t, game) + " · " + chu), h("progress", {max: ds.length || 1, value: k.xong, "aria-label": chu}));
  }

  /* Nút "Xem bảng mốc": mở ngăn kéo cạnh trang, đúng bảng của loại mục đang chấm (lấy từ rating_guide.json). */
  function nutBangMoc(game, t) {
    var tt = SM.ui.rate_guide, tieu = game === 1 ? t.bang_nhom_tieu_de : t.bang_moc_tieu_de;
    var nut = h("button", {type: "button", class: "phu", onclick: function () {
      var bang = game === 1 ? SM.rateBang.nhom(huongDan.game1, tt) : SM.rateBang.moc(huongDan.game3);
      SM.rateNganKeo.mo(document.getElementById("trang-cham"), tieu, bang, nut);
    }}, t.xem_bang_moc);
    return nut;
  }

  /* Ngữ cảnh `nc` gom mọi thứ của mục đang chấm: goc, d (danh sách), ds (các mục của phần), muc, i, t, m (trạng thái lưu), cho (ô điểm). */
  function veMuc(goc, d, ds, muc, i, t) {
    var cho = oChonDiem(muc, t), baoLoi = h("p", {class: "loi", role: "alert"}), canhBao = h("p", {class: "the the-vang canh-bao", role: "status", hidden: true}, t.canh_bao_chua_du);
    var m = {code: muc.item_code, lay: cho.lay, ban: false, khoa: muc.locked, tg: boDoGio(), daGui: false, daBao: false};
    dangMo = m;
    var danh = function () { m.ban = true; m.daBao = false; baoLoi.textContent = ""; canhBao.hidden = true; };
    Object.keys(cho.o).forEach(function (k) { cho.o[k].addEventListener("change", danh); });
    cho.ghiChu.addEventListener("input", danh);
    dungTrang({goc: goc, d: d, ds: ds, muc: muc, i: i, t: t, m: m, cho: cho, baoLoi: baoLoi, canhBao: canhBao});
  }

  /* Sang mục thứ k của phần (lưu trước nếu có thay đổi; lưu lỗi thì ở lại và báo). */
  function den(nc, k) {
    var moi = function () { dangMo = null; nc.m.tg.xong(); chuyenToi(nc.ds, k); };
    if (nc.m.ban && !nc.m.khoa) luu(nc.m, function (kq) { if (kq.ok) moi(); else nc.baoLoi.textContent = t_loi(nc, kq); }); else moi();
  }

  function t_loi(nc, kq) { return nc.t.loi_luu + " " + SM.chuLoi(kq.ma); }

  /* Cập nhật trạng thái mục vừa lưu để hàng số mục đúng. */
  function datTrangThai(nc, kq) { nc.ds[nc.i].trang_thai = kq.data && kq.data.hoan_tat ? "xong" : "nhap"; }

  /* "Lưu và tiếp theo": chưa chọn đủ ô thì cảnh báo một lần (bấm lần nữa mới lưu nháp). */
  function bamLuuTiep(nc) {
    var cuoi = nc.i + 1 >= nc.ds.length;
    if (!nc.cho.du() && !nc.m.daBao) { nc.m.daBao = true; nc.canhBao.hidden = false; return; }
    luu(nc.m, function (kq) {
      if (!kq.ok) { nc.baoLoi.textContent = t_loi(nc, kq); return; }
      datTrangThai(nc, kq);
      if (cuoi) hoanThanhCuoi(nc); else den(nc, nc.i + 1);
    });
  }

  /* Đã lưu mục cuối: hết nháp và hết mục chưa chấm thì chúc mừng; còn không thì nhắc và chỉ tới mục chưa xong. */
  function hoanThanhCuoi(nc) {
    var con = nc.ds.filter(function (m) { return m.trang_thai !== "xong"; }), vt = P().dauChuaXong(nc.ds);
    if (!con.length) { dangMo = null; nc.m.tg.xong(); veXong(nc); return; }
    var nut = nc.ds[vt].item_code === nc.muc.item_code ? null : h("button", {type: "button", class: "nho", onclick: function () { den(nc, vt); }}, nc.t.toi_muc_chua_xong);
    nc.baoLoi.replaceChildren(h("span", {}, SM.thayThe(nc.t.con_chua_xong, {n: con.length}) + " ", nut));   // h bỏ qua nut=null (replaceChildren(null) sẽ in chữ "null")
    capNhatHangSo(nc);
  }

  function capNhatHangSo(nc) {
    var cu = nc.goc.querySelector(".so-muc-khung");
    if (cu && cu.parentNode) cu.parentNode.replaceChild(hangSoMuc(nc.ds, nc.i, nc.t, function (k) { den(nc, k); }), cu);
  }

  /* Màn chúc mừng khi chấm xong một phần: số mục đã chấm, về trang chủ hoặc sang phần kia. */
  function veXong(nc) {
    var t = nc.t, game = nc.muc.game, kia = P().loc(nc.d.muc, nc.muc.dot, P().khac(game));
    var kiaChua = kia.length && kia.some(function (m) { return m.trang_thai !== "xong"; });
    var sang = kiaChua ? h("a", {class: "nut-lien", href: "#/rate/" + kia[P().dauChuaXong(kia)].item_code}, SM.thayThe(t.sang_phan, {phan: P().tenPhan(t, P().khac(game))})) : null;
    nc.goc.replaceChildren(h("section", {class: "trang trang-xong"}, h("div", {class: "the the-xong"}, h("h1", {}, SM.thayThe(t.xong_tieu_de, {phan: P().tenPhan(t, game)})),
      h("p", {class: "gt-muc"}, SM.thayThe(t.xong_so, {n: nc.ds.length})),
      h("div", {class: "thao-tac"}, h("a", {class: "nut-chinh", href: "#/rate-home"}, t.ve_trang_chu), sang,
        h("a", {class: "nut-lien", href: "#/rate/" + nc.ds[0].item_code}, t.xem_lai_phan)))));
  }

  function nhanNutLuu(nc) {
    var t = nc.t;
    return nc.i + 1 >= nc.ds.length ? t.luu_hoan_thanh : (nc.cho.du() ? t.luu_tiep : t.luu_nhap_tiep);
  }

  function khungDiem(nc) {
    var t = nc.t, muc = nc.muc, cuoi = nc.i + 1 >= nc.ds.length;
    var nutLuu = h("button", {type: "button", class: "nut-luu-chinh", disabled: muc.locked, onclick: function () { bamLuuTiep(nc); }}, nhanNutLuu(nc));
    Object.keys(nc.cho.o).forEach(function (k) { nc.cho.o[k].addEventListener("change", function () { nutLuu.textContent = nhanNutLuu(nc); }); });
    return h("aside", {class: "the cham-diem", "aria-label": t.khung_cham}, nc.cho.phanTu, muc.locked ? h("p", {class: "the the-vang"}, t.da_khoa) : null, nc.canhBao,
      h("div", {class: "thao-tac hang-nut-cham"}, h("button", {type: "button", class: "phu", disabled: nc.i === 0, onclick: function () { den(nc, nc.i - 1); }}, t.truoc), nutLuu,
        h("button", {type: "button", class: "phu", disabled: cuoi, onclick: function () { den(nc, nc.i + 1); }}, t.sau)), nc.baoLoi,
      h("div", {class: "thao-tac cham-tien-ich"}, nutBangMoc(muc.game, t),
        h("a", {class: "nut-lien", href: "#/rate-guide/all", target: "_blank", rel: "noopener"}, t.mo_huong_dan)));
  }

  function dungTrang(nc) {
    var t = nc.t, muc = nc.muc, doc = muc.game === 1 ? noiDungGame1(muc, t) : noiDungGame3(muc, t);
    nc.goc.replaceChildren(h("section", {class: "trang trang-cham", id: "trang-cham"},
      h("div", {class: "dong-tieu-de"}, h("h1", {}, P().tieuDe(t, muc.game, nc.i + 1, nc.ds.length)), h("p", {class: "mo-ta"}, SM.thayThe(t.dot_ten, {ten: muc.dot}))),
      thanhTienDoPhan(nc.ds, muc.game, t), hangSoMuc(nc.ds, nc.i, t, function (k) { den(nc, k); }),
      h("div", {class: "cham-luoi"}, h("article", {class: "the cham-doc"}, doc), khungDiem(nc))));
  }

  function veLoi(goc, ma) { goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, SM.chuLoi(ma)))); }

  function taiHuongDan() {
    return huongDan ? Promise.resolve(true) : SM.api("GET", "/api/rate/guide").then(function (kq) { if (kq.ok) huongDan = kq.data; return kq.ok; });
  }

  function veKhongCoPhan(goc, t) {
    goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, t.khong_phan), h("a", {class: "nut-lien", href: "#/rate-home"}, t.ve_trang_chu)));
  }

  function moMuc(goc, d, code, t) {
    var vt = P().viTri(d.muc, code);
    if (vt < 0) { veKhongCoPhan(goc, t); return; }
    var dot = d.muc[vt].dot, ds = P().loc(d.muc, dot, d.muc[vt].game);
    SM.api("GET", "/api/rate/items/" + encodeURIComponent(code)).then(function (r) {
      if (r.ok) veMuc(goc, d, ds, Object.assign({}, r.data, {dot: dot}), P().viTri(ds, code), t); else veLoi(goc, r.ma);
    });
  }

  SM.trang.chamBai = function (goc) {
    var t = SM.ui.cham_bai, code = chonMa((location.hash || "#/").slice(1));
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    luuNeuBan().then(function () {
      if (!code) { SM.trang.chonPhan(goc); return null; }
      return taiHuongDan().then(function (ok) { return ok ? SM.api("GET", "/api/rate/items") : {ok: false, ma: "khac"}; });
    }).then(function (kq) {
      if (!kq) return;
      if (kq.ok) moMuc(goc, kq.data, code, t); else veLoi(goc, kq.ma);
    });
  };
})();
