/* Trang chấm chi tiết MỘT BÀI (#/rate/<mã bài>): toàn bộ phần làm của một người chơi (ẩn danh), cuộn một trang.
   Phần 1: các ý game 1, mỗi ý bấm chọn một nhóm. Phần 2: hai tình huống game 3, mỗi tình huống ba hàng nút điểm. Thanh dưới cố định: Bài trước, Lưu, Lưu và bài tiếp theo.
   Điểm vẫn lưu theo TỪNG MỤC (server nhận một lần cả bài, chỉ các mục đã đổi). Thời gian chấm ghi cho từng mục (trừ lúc ẩn tab).
   Người chấm chỉ thấy bài được giao và điểm của chính mình. Bảng nhóm và bảng mốc lấy từ rating_guide.json qua /api/rate/guide. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var huongDan = null;     // rating_guide.json, tải một lần
  var dangMo = null;       // bài đang mở: {ban(): còn điểm chưa lưu, luu(): lưu nháp, thoat(): gỡ bộ đo giờ và cảnh báo rời trang}
  SM.trang = SM.trang || {};

  function maBai(duong) { var m = /^\/rate\/([A-Za-z0-9-]+)$/.exec(duong); return m ? m[1] : null; }

  function soBan(nc) { return Object.keys(nc.ban).length; }

  /* Gửi các mục đã đổi lên server (một lần cho cả bài). Thành công thì bỏ cờ "đã đổi" của đúng những mục vừa gửi và trừ giờ đã gửi. */
  function luuDoi(nc) {
    var chup = Object.assign({}, nc.ban);
    var doi = nc.cac.filter(function (c) { return chup[c.ma]; });
    var chan = doi.filter(function (c) { return c.thieuLyDo && c.thieuLyDo(); });   // mục H/X chưa có lý do: không gửi (server cũng từ chối)
    var gui = doi.filter(function (c) { return chan.indexOf(c) < 0; }).map(function (c) { return Object.assign(c.lay(), {thoi_gian_cham_giay: nc.tg.giay(c.ma)}); });
    return SM.api("PUT", "/api/rate/bai/" + encodeURIComponent(nc.d.bai_ma), {muc: gui}).then(function (kq) {
      if (kq.ok) gui.forEach(function (g) { if (nc.ban[g.item_code] === chup[g.item_code]) delete nc.ban[g.item_code]; nc.tg.tru(g.item_code, g.thoi_gian_cham_giay); });
      return kq.ok && chan.length ? {ok: false, ma: "thieu_ly_do_h"} : kq;   // lưu được các mục khác nhưng báo còn mục H/X thiếu lý do
    });
  }

  /* Rời bài (lưu nháp nếu còn thay đổi). Gọi khi người chấm sang trang khác; lưu hỏng thì báo bằng hộp thoại vì trang cũ đã đóng. */
  function luuNeuBan() {
    var m = dangMo;
    if (!m) return Promise.resolve();
    dangMo = null;
    var xong = m.ban() ? m.luu() : Promise.resolve({ok: true});
    return xong.then(function (kq) { m.thoat(); if (!kq.ok) alert(SM.ui.cham_bai.loi_luu_roi); });
  }
  SM.trang.roiChamBai = luuNeuBan;   // app.js gọi mỗi lần đổi trang

  function baoLoi(nc, kq) { nc.loi.textContent = nc.t.loi_luu + " " + SM.chuLoi(kq.ma); nc.tinNhan.textContent = ""; }

  function danhDauChuaDu(nc) {
    var thieu = nc.cac.filter(function (c) { return !c.du(); });
    nc.cac.forEach(function (c) { c.danhDau(!c.du()); });
    if (thieu.length && thieu[0].el.scrollIntoView) thieu[0].el.scrollIntoView({block: "center", behavior: "smooth"});
    return thieu.length;
  }

  /* Cập nhật thanh tiến độ của bài theo các ô đang chọn (đã chấm đủ / tổng mục). */
  function capNhatTienDo(nc) {
    var n = SM.rateBai.soMucDu(nc.cac), chu = SM.thayThe(nc.t.tien_do_bai, {n: n, tong: nc.cac.length});
    nc.tienDo.value = n;
    nc.tienDo.setAttribute("aria-label", chu);
    nc.tienChu.textContent = chu;
  }

  function khiDoi(nc, c) {
    nc.ban[c.ma] = (nc.ban[c.ma] || 0) + 1;
    nc.daBao = false;
    nc.loi.textContent = ""; nc.tinNhan.textContent = ""; nc.canhBao.hidden = true;
    c.danhDau(false);
    nc.tg.chon(c.ma);
    capNhatTienDo(nc);
  }

  /* Chuyển trang sau khi đã lưu: dọn bộ đo giờ trước để việc đổi trang không lưu lần nữa. */
  function chuyen(nc, ma, xongHet) {
    dangMo = null;
    nc.thoat();
    if (xongHet) sessionStorage.setItem("sm_rate_xong_het", "1");
    location.hash = ma ? "#/rate/" + ma : "#/rate";
  }

  /* Chặn Lưu khi còn mục chọn H/X chưa có lý do: báo rõ, đánh dấu mục đó, đưa tiêu điểm vào ô lý do đầu tiên. Trả true nếu bị chặn. */
  function chanThieuLyDo(nc) {
    var thieu = nc.cac.filter(function (c) { return c.thieuLyDo && c.thieuLyDo(); });
    if (!thieu.length) return false;
    nc.cac.forEach(function (c) { c.danhDau(thieu.indexOf(c) >= 0); });
    nc.loi.textContent = SM.thayThe(nc.t.thieu_ly_do_h, {n: thieu.length, min: huongDan.game1.ly_do_h.toi_thieu});
    nc.tinNhan.textContent = ""; nc.canhBao.hidden = true;
    if (thieu[0].el.scrollIntoView) thieu[0].el.scrollIntoView({block: "center", behavior: "smooth"});
    thieu[0].lyDo.focus();
    return true;
  }

  function luuNut(nc, khiXong) {
    if (!nc.khoa && chanThieuLyDo(nc)) return;
    nc.tinNhan.textContent = nc.t.dang_luu; nc.loi.textContent = "";
    luuDoi(nc).then(function (kq) {
      if (!kq.ok) { baoLoi(nc, kq); return; }
      nc.tinNhan.textContent = nc.t.da_luu;
      khiXong(kq.data);
    });
  }

  /* "Lưu": lưu nháp; nếu còn mục chưa đủ thì đánh dấu rõ (vẫn đã lưu). */
  function bamLuu(nc) {
    luuNut(nc, function () {
      var n = danhDauChuaDu(nc);
      nc.canhBao.hidden = n === 0;
      nc.canhBao.textContent = SM.thayThe(nc.t.chua_du, {n: n});
    });
  }

  /* "Lưu và bài tiếp theo": bài còn mục chưa đủ thì cảnh báo một lần (đã lưu nháp), bấm lần nữa mới sang bài sau. */
  function bamLuuTiep(nc) {
    if (nc.khoa) { chuyen(nc, nc.d.sau_ma, false); return; }
    luuNut(nc, function (kq) {
      var n = danhDauChuaDu(nc);
      if (n && !nc.daBao) { nc.daBao = true; nc.canhBao.hidden = false; nc.canhBao.textContent = SM.thayThe(nc.t.chua_du, {n: n}); return; }
      chuyen(nc, kq.tiep_ma, !kq.tiep_ma && kq.trang_thai === "xong");
    });
  }

  /* "Bài trước": lưu nháp nếu có thay đổi (lưu hỏng thì ở lại và báo), rồi sang bài trước. */
  function bamTruoc(nc) {
    if (nc.khoa || !soBan(nc)) { chuyen(nc, nc.d.truoc_ma, false); return; }
    luuNut(nc, function () { chuyen(nc, nc.d.truoc_ma, false); });
  }

  function thanhDuoi(nc) {
    var t = nc.t, khoa = nc.khoa;
    var truoc = h("button", {type: "button", class: "phu", disabled: !nc.d.truoc_ma, onclick: function () { bamTruoc(nc); }}, t.bai_truoc);
    var luu = h("button", {type: "button", class: "phu", disabled: khoa, onclick: function () { bamLuu(nc); }}, t.luu);
    var tiep = h("button", {type: "button", onclick: function () { bamLuuTiep(nc); }}, t.luu_tiep);
    return h("div", {class: "thanh-duoi"}, truoc, h("div", {class: "thanh-duoi-giua"}, nc.canhBao, nc.tinNhan, nc.loi), luu, tiep);
  }

  /* Ngăn kéo "Bảng mốc": hai bảng lấy từ rating_guide.json, mở cạnh trang (không rời trang). */
  function nutBangMoc(nc) {
    var t = nc.t, tt = SM.ui.rate_guide;
    var nut = h("button", {type: "button", class: "phu nho", onclick: function () {
      var noi = h("div", {}, h("h3", {}, t.bang_nhom_tieu_de), SM.rateBang.nhom(huongDan.game1, tt), h("h3", {}, t.bang_diem_tieu_de), SM.rateBang.moc(huongDan.game3));
      SM.rateNganKeo.mo(document.getElementById("trang-cham"), t.bang_tieu_de, noi, nut);
    }}, t.bang_moc);
    return nut;
  }

  function thanTren(nc) {
    var t = nc.t, d = nc.d;
    nc.tienDo = h("progress", {max: nc.cac.length || 1, value: 0});
    nc.tienChu = h("span", {class: "mo-ta"});
    return h("div", {class: "thanh-bai"}, h("h1", {}, SM.thayThe(t.bai_so, {i: d.vi_tri, tong: d.tong_bai})),
      h("div", {class: "tien-do-bai"}, nc.tienDo, nc.tienChu), nutBangMoc(nc));
  }

  /* Một khối của trang (Phần 1 hoặc Phần 2): tiêu đề, (Phần 1: dải chú thích nhóm), danh sách thẻ. */
  function khoiPhan(nc, ten, ds, lop, chuThich) {
    return h("section", {class: "khoi-phan"}, h("h2", {}, ten), chuThich || null, h("div", {class: lop}, ds.map(function (c) { return c.el; })));
  }

  function veBai(nc) {
    var phan = {p1: nc.cac.filter(function (c) { return c.game === 1; }), p2: nc.cac.filter(function (c) { return c.game === 3; })};
    nc.goc.replaceChildren(h("section", {class: "trang trang-cham", id: "trang-cham"}, thanTren(nc),
      nc.khoa ? h("p", {class: "the the-vang"}, nc.t.da_khoa) : null,
      phan.p1.length ? khoiPhan(nc, nc.t.phan1, phan.p1, "ds-y", SM.rateMuc.chuThichNhom(huongDan, nc.t)) : null,
      phan.p2.length ? khoiPhan(nc, nc.t.phan2, phan.p2, "ds-bai2") : null, thanhDuoi(nc)));
    capNhatTienDo(nc);
  }

  /* Dựng trạng thái của bài đang mở: các ô chấm, bộ đo giờ, cảnh báo rời trang. */
  function moBai(goc, d, t) {
    var nc = {goc: goc, d: d, t: t, khoa: d.locked, ban: {}, daBao: false, tg: SM.rateDoGio(), loi: h("p", {class: "loi", role: "alert"}),
      tinNhan: h("p", {class: "mo-ta tin-nhan", role: "status"}), canhBao: h("p", {class: "canh-bao", role: "status", hidden: true})};
    var ctx = {huongDan: huongDan, t: t, khoa: d.locked, khiDoi: function (c) { khiDoi(nc, c); }};
    nc.cac = d.muc.map(function (m) { return SM.rateMuc.dung(m, ctx); });
    SM.rateMuc.noiHang(nc.cac);   // phím tắt xong một hàng thì nhảy sang hàng kế
    if (nc.cac.length) nc.tg.chon(nc.cac[0].ma);
    nc.cac.forEach(function (c) { c.el.addEventListener("focusin", function () { nc.tg.chon(c.ma); }); c.el.addEventListener("pointerdown", function () { nc.tg.chon(c.ma); }); });
    var roi = function (e) { if (soBan(nc)) { e.preventDefault(); e.returnValue = t.chua_luu_roi; } };
    window.addEventListener("beforeunload", roi);
    nc.thoat = function () { nc.tg.xong(); window.removeEventListener("beforeunload", roi); };
    dangMo = {ban: function () { return soBan(nc) > 0 && !nc.khoa; }, luu: function () { return luuDoi(nc); }, thoat: nc.thoat};
    veBai(nc);
  }

  function veLoi(goc, ma) {
    goc.replaceChildren(h("section", {class: "trang"}, h("p", {class: "loi"}, ma === "bai_khong_co" ? SM.ui.cham_bai.khong_bai : SM.chuLoi(ma)),
      h("a", {class: "nut-lien", href: "#/rate"}, SM.ui.cham_bai.ve_danh_sach)));
  }

  function taiHuongDan() {
    return huongDan ? Promise.resolve(true) : SM.api("GET", "/api/rate/guide").then(function (kq) { if (kq.ok) huongDan = kq.data; return kq.ok; });
  }

  SM.trang.chamBai = function (goc) {
    var t = SM.ui.cham_bai, ma = maBai((location.hash || "#/").slice(1));
    goc.replaceChildren(h("section", {class: "trang"}, SM.ui.dang_tai));
    luuNeuBan().then(function () {
      return taiHuongDan().then(function (ok) { return ok ? SM.api("GET", "/api/rate/bai/" + encodeURIComponent(ma)) : {ok: false, ma: "khac"}; });
    }).then(function (kq) { if (kq.ok) moBai(goc, kq.data, t); else veLoi(goc, kq.ma); });
  };
})();
