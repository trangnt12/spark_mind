/* Ô chọn NHIỀU người chấm có tìm kiếm (multi-select combobox), dùng ở form rút mẫu và khung "Sửa người chấm".
   Danh sách lấy từ server: chỉ tài khoản rater đang hoạt động, chỉ hiện username. Người đã chọn hiện thành chip ngay trong ô (có nút ×).
   Tên đã lưu trong đợt mà không còn là rater hợp lệ hiện nhãn "không tồn tại" bên dưới ô, KHÔNG nằm trong lựa chọn, nên khi lưu sẽ bị gỡ ra.
   Dùng: var o = SM.chonNguoiCham(t, daChon, khiDoi); o.el để gắn vào trang; o.lay() trả danh sách username đang chọn (theo thứ tự danh sách).
   SM.chonNguoiCham.dung(...) nhận sẵn danh sách (không gọi API) để test bằng DOM giả.
   Trạng thái nằm trong một đối tượng s: s.t chữ giao diện, s.raters tất cả username, s.chon {username: true}, s.hien các dòng đang lọc,
   s.act dòng đang tô (-1 = không), s.mo đang mở, s.p các phần tử (o, khung, ds, ...). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var dem = 0;                                   // mỗi ô một id riêng (cho aria-controls, aria-activedescendant)

  /* Bỏ dấu và chữ hoa để tìm "không phân biệt hoa thường, không dấu". */
  function boDau(x) { return String(x).normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase(); }
  function datCon(cha, ds) { cha.replaceChildren.apply(cha, ds); }   // luôn trải mảng ra, không bao giờ đưa mảng vào replaceChildren
  function nam(n, goc) { while (n) { if (n === goc) return true; n = n.parentNode; } return false; }
  function lay(s) { return s.raters.filter(function (x) { return s.chon[x]; }); }

  /* Dựng các phần tử của ô (chưa gắn sự kiện). */
  function dungPhan(t, id) {
    var p = {id: id, chipHop: h("span", {class: "cnc-chips"})};
    p.o = h("input", {type: "text", id: id + "-o", class: "cnc-nhap", role: "combobox", autocomplete: "off", spellcheck: "false", "aria-autocomplete": "list",
      "aria-expanded": "false", "aria-controls": id + "-ds", "aria-label": t.chon_nguoi_nhan, placeholder: t.chon_tim});
    p.khung = h("div", {class: "cnc-khung"}, p.chipHop, p.o);
    p.ds = h("ul", {class: "cnc-ds", id: id + "-ds", role: "listbox", "aria-multiselectable": "true", "aria-label": t.chon_nguoi_nhan});
    p.nutTat = h("button", {type: "button", class: "nho phu"}, t.chon_tat_ca);
    p.nutBo = h("button", {type: "button", class: "nho phu"}, t.bo_chon);
    p.chan = h("div", {class: "cnc-chan"}, p.nutTat, p.nutBo);
    p.hop = h("div", {class: "cnc-hop an", id: id + "-hop"}, p.ds, p.chan);
    p.doc = h("span", {class: "cnc-doc", role: "status", "aria-live": "polite"});   // báo cho trình đọc màn hình số người đã chọn
    p.goc = h("div", {class: "cnc-goc"}, p.khung, p.hop, p.doc);
    return p;
  }

  function veChip(s) {
    datCon(s.p.chipHop, lay(s).map(function (ten) {
      var x = h("button", {type: "button", class: "cnc-x", "aria-label": SM.thayThe(s.t.chon_bo_ten, {ten: ten}), onclick: function () { sua(s, ten, false); s.p.o.focus(); }}, "×");
      return h("span", {class: "cnc-chip"}, h("span", {}, ten), x);
    }));
  }

  function dongDs(s, ten, i) {
    return h("li", {id: s.p.id + "-" + i, role: "option", class: "cnc-dong" + (s.chon[ten] ? " chon" : "") + (i === s.act ? " act" : ""), "aria-selected": s.chon[ten] ? "true" : "false",
      onmousedown: function (e) { e.preventDefault(); }, onclick: function () { sua(s, ten, !s.chon[ten]); s.p.o.focus(); }},
      h("span", {class: "cnc-tick", "aria-hidden": "true"}, s.chon[ten] ? "✓" : ""), h("span", {}, ten));
  }

  function veDs(s) {
    datCon(s.p.ds, s.hien.length ? s.hien.map(function (ten, i) { return dongDs(s, ten, i); }) : [h("li", {class: "cnc-trong", role: "presentation"}, s.t.chon_khong_khop)]);
    if (s.act >= 0 && s.hien[s.act]) s.p.o.setAttribute("aria-activedescendant", s.p.id + "-" + s.act); else s.p.o.removeAttribute("aria-activedescendant");
  }

  function ve(s) {
    veChip(s); veDs(s);
    s.p.doc.textContent = SM.thayThe(s.t.chon_da_chon, {n: lay(s).length});
    if (s.khiDoi) s.khiDoi(lay(s));
  }
  function sua(s, ten, v) { s.chon[ten] = v; ve(s); }
  function datTatCa(s, v) { s.raters.forEach(function (x) { s.chon[x] = v; }); ve(s); }
  function loc(s, chu) { var k = boDau(chu.trim()); s.hien = s.raters.filter(function (x) { return boDau(x).indexOf(k) >= 0; }); }

  function dat(s, m) {
    s.mo = m; s.p.hop.classList.toggle("an", !m); s.p.o.setAttribute("aria-expanded", m ? "true" : "false");
    if (!m) s.act = -1;
    veDs(s);
  }
  function di(s, b) {
    if (!s.mo) dat(s, true);
    if (!s.hien.length) return;
    s.act = (s.act + b + s.hien.length) % s.hien.length; veDs(s);
  }
  function chonAct(s) { var ten = s.hien[s.act]; if (ten) sua(s, ten, !s.chon[ten]); }

  /* Bàn phím trên ô nhập. Space chỉ chọn khi đang tô một dòng và chưa gõ chữ (còn lại là gõ bình thường). */
  function phim(s, e) {
    var k = e.key, o = s.p.o, ds = lay(s);
    if (k === "ArrowDown" || k === "ArrowUp") { e.preventDefault(); di(s, k === "ArrowDown" ? 1 : -1); }
    else if (k === "Enter") { e.preventDefault(); if (!s.mo) dat(s, true); else chonAct(s); }
    else if (k === " " && s.mo && s.act >= 0 && !o.value) { e.preventDefault(); chonAct(s); }
    else if (k === "Escape" && s.mo) { e.preventDefault(); dat(s, false); }
    else if (k === "Backspace" && !o.value && ds.length) sua(s, ds[ds.length - 1], false);
  }

  /* Gắn sự kiện. Đóng khi bấm ra ngoài hoặc Tab ra khỏi ô (Tab giữa ô nhập và hai nút cuối danh sách vẫn giữ mở). */
  function ganSuKien(s) {
    var p = s.p;
    p.o.addEventListener("input", function () { loc(s, p.o.value); s.act = s.hien.length ? 0 : -1; if (!s.mo) dat(s, true); else veDs(s); });
    p.o.addEventListener("keydown", function (e) { phim(s, e); });
    p.khung.addEventListener("mousedown", function (e) { if (e.target !== p.o) e.preventDefault(); p.o.focus(); dat(s, true); });
    p.chan.addEventListener("mousedown", function (e) { e.preventDefault(); });
    p.nutTat.addEventListener("click", function () { datTatCa(s, true); });
    p.nutBo.addEventListener("click", function () { datTatCa(s, false); });
    function ngoai(e) {
      if (p.goc.isConnected === false) { document.removeEventListener("mousedown", ngoai); return; }   // ô đã bị gỡ khỏi trang: tự dọn
      if (s.mo && !nam(e && e.target, p.goc)) dat(s, false);
    }
    document.addEventListener("mousedown", ngoai);
    p.goc.addEventListener("focusout", function () { setTimeout(function () { if (s.mo && !nam(document.activeElement, p.goc)) dat(s, false); }, 0); });
  }

  /* Dựng ô chọn từ danh sách đã có. raters: username hợp lệ. la: tên đã lưu nhưng không còn hợp lệ. */
  function dung(t, raters, daChon, la, khiDoi) {
    var id = "cnc" + (++dem), s = {t: t, raters: raters, chon: {}, hien: raters.slice(), act: -1, mo: false, khiDoi: khiDoi, p: dungPhan(t, id)};
    (daChon || []).forEach(function (x) { if (raters.indexOf(x) >= 0) s.chon[x] = true; });
    var hangSai = la.length ? h("div", {class: "cnc-hang-sai"}, la.map(function (x) { return h("span", {class: "cnc-chip cnc-sai"}, SM.thayThe(t.chon_khong_ton_tai, {ten: x})); })) : null;
    if (!raters.length) return {el: h("div", {}, h("span", {class: "nhan-truong"}, t.chon_nguoi_nhan), h("p", {class: "mo-ta"}, t.chon_chua_co), hangSai), lay: function () { return []; }};
    ganSuKien(s); ve(s);
    return {el: h("div", {}, h("label", {class: "nhan-truong", for: id + "-o"}, t.chon_nguoi_nhan), s.p.goc, hangSai, h("p", {class: "mo-ta"}, t.chon_de_trong)),
      lay: function () { return lay(s); }};
  }

  /* Hàm công khai: tải danh sách rater từ server rồi dựng ô. Trước khi tải xong, lay() trả nguyên danh sách đã lưu (bấm lưu sớm không làm mất người chấm). */
  SM.chonNguoiCham = function (t, daChon, khiDoi) {
    var loi = h("p", {class: "loi", role: "alert"});
    var el = h("div", {class: "chon-nguoi-cham"}, h("span", {class: "nhan-truong"}, t.chon_nguoi_nhan), h("p", {class: "mo-ta"}, t.dang_tai_ds), loi);
    var ref = {el: el, lay: function () { return (daChon || []).slice(); }};
    SM.api("GET", "/api/admin/rating/raters").then(function (kq) {
      if (!kq.ok) { loi.textContent = SM.chuLoi(kq.ma); return; }
      var co = {}; kq.data.raters.forEach(function (x) { co[x] = true; });
      var r = dung(t, kq.data.raters, daChon, (daChon || []).filter(function (x) { return !co[x]; }), khiDoi);
      el.replaceChildren(r.el);
      ref.lay = r.lay;
    });
    return ref;
  };
  SM.chonNguoiCham.dung = dung;
})();
