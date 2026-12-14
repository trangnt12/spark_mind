/* Trang SUS (admin, viewer): số liệu theo nhãn dữ liệu, bảng bài trả lời (bấm xem chi tiết), xuất CSV. CHỈ ĐỌC, không có nút sửa hay xóa.
   Chữ lấy từ content/admin_ui.json (mục sus); dữ liệu đưa vào trang bằng textContent (qua SM.h). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  SM.trang = SM.trang || {};

  function so(v) { return v === null || v === undefined ? "—" : new Intl.NumberFormat("vi-VN", {maximumFractionDigits: 2}).format(v); }
  function the(tieuDe, noiDung) { return h("section", {class: "the"}, h("h2", {}, tieuDe), noiDung); }
  function bang(dauBang, hang) {
    return h("div", {class: "cuon-ngang"}, h("table", {class: "bang bang-nho"},
      dauBang ? h("thead", {}, h("tr", {}, dauBang.map(function (c) { return h("th", {}, c); }))) : null, h("tbody", {}, hang)));
  }

  function theTomTat(d, t) {
    var muc = ["so_phieu", "trung_binh", "do_lech_chuan", "trung_vi", "nho_nhat", "lon_nhat"];
    return the(t.tom_tat, h("div", {class: "luoi-o"}, muc.map(function (k) {
      return h("div", {class: "o-so"}, h("span", {class: "o-nhan"}, t[k]), h("span", {class: "o-gia-tri"}, so(d[k])));
    })));
  }

  /* Khung chi tiết một bài: đủ câu hỏi kèm câu trả lời. Esc hoặc bấm nền để đóng, đóng xong trả tiêu điểm về nút đã bấm. */
  function noiDungPhieu(d, p, t) {
    var dong = [h("tr", {}, h("th", {scope: "row"}, d.cau_1), h("td", {}, p.nhom_doi_tuong))];
    d.cau.forEach(function (c) { dong.push(h("tr", {}, h("th", {scope: "row"}, c.chu), h("td", {}, d.thang[p.tra_loi[c.id] - 1]))); });
    dong.push(h("tr", {}, h("th", {scope: "row"}, d.cau_3), h("td", {}, p.gop_y || t.bo_trong)));
    return h("div", {}, h("p", {class: "mo-ta"}, t.thoi_diem + ": " + SM.gio(p.gui_luc) + " · " + t.diem + ": " + so(p.diem_sus) + " · " + t["nguon_" + p.nguon]),
      h("table", {class: "bang bang-chi-tiet bang-sus"}, h("tbody", {}, dong)));
  }

  function moPhieu(d, p, t, nutMo) {
    var dong = function () { lop.remove(); if (nutMo && nutMo.focus) nutMo.focus(); };
    var nutDong = h("button", {type: "button", class: "phu nho", onclick: dong}, t.dong);
    var hop = h("div", {class: "hop-xem", role: "dialog", "aria-modal": "true", "aria-label": t.chi_tiet},
      h("div", {class: "hop-xem-dau"}, h("h2", {}, t.chi_tiet), nutDong), h("div", {class: "hop-xem-noi"}, noiDungPhieu(d, p, t)));
    var lop = h("div", {class: "lop-xem"}, h("div", {class: "lop-xem-man", onclick: dong}), hop);
    hop.addEventListener("keydown", function (e) {
      if (e.key === "Escape") dong(); else if (e.key === "Tab") { e.preventDefault(); nutDong.focus(); }
    });
    document.body.appendChild(lop);
    nutDong.focus();
  }

  function theBaiTraLoi(d, t) {
    var hang = d.phieu.map(function (p) {
      var nut = h("button", {type: "button", class: "nho phu"}, t.xem);
      return h("tr", {class: "hang-sus", onclick: function () { moPhieu(d, p, t, nut); }},
        h("td", {class: "ngan"}, SM.gio(p.gui_luc)), h("td", {}, p.nhom_doi_tuong), h("td", {}, h("strong", {}, so(p.diem_sus))),
        h("td", {}, t["nguon_" + p.nguon]), h("td", {}, p.gop_y.length > 80 ? p.gop_y.slice(0, 80) + "…" : p.gop_y || "—"), h("td", {}, nut));
    });
    return the(t.bai_tra_loi, h("div", {}, h("p", {class: "mo-ta"}, t.bai_tra_loi_ghi_chu),
      bang([t.thoi_diem, t.vai_tro, t.diem, t.nguon, t.gop_y, ""], hang)));
  }

  SM.trang.sus = function (goc) {
    var t = SM.ui.sus, noi = h("div", {});
    var chon = h("select", {id: "sus-nhan"}, h("option", {value: "that"}, t.nhan_that), h("option", {value: "thu"}, t.nhan_thu));
    var xuat = h("a", {class: "nut-lien"}, t.xuat_csv);
    function tai() {
      xuat.setAttribute("href", "/api/admin/sus/export.csv?nhan=" + chon.value);
      noi.replaceChildren(h("p", {}, SM.ui.dang_tai));
      SM.api("GET", "/api/admin/sus?nhan=" + chon.value).then(function (kq) {
        if (!kq.ok) { noi.replaceChildren(h("p", {class: "loi"}, SM.chuLoi(kq.ma))); return; }
        var d = kq.data;
        noi.replaceChildren.apply(noi, d.so_phieu ? [theTomTat(d, t), theBaiTraLoi(d, t)] : [h("p", {class: "the"}, t.rong)]);
      });
    }
    chon.addEventListener("change", tai);
    goc.replaceChildren(h("section", {class: "trang"}, h("div", {class: "dong-tieu-de"}, h("h1", {}, t.tieu_de),
      h("div", {class: "cong-cu cong-cu-sus"}, h("label", {for: "sus-nhan"}, t.nhan + " ", chon), xuat,
        h("button", {class: "nho phu", type: "button", onclick: tai}, t.lam_moi))), h("p", {class: "mo-ta"}, t.mo_ta), noi));
    tai();
  };
})();
