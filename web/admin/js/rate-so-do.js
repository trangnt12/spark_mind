/* Trình bày trực quan (sơ đồ, thẻ, ảnh) cho vài khối của trang Hướng dẫn chấm. Chữ và đường dẫn ảnh lấy từ content/rater_guide.json:
   khối có "so_do" được vẽ thành sơ đồ thay cho đoạn văn; danh sách có "kieu" được vẽ thành thẻ. Prompt AI bỏ qua hai trường này nên vẫn đọc nguyên văn. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var h = SM.h;
  var RE_CHON = /^(.*?) → Chọn ([A-H]) \(([^)]*)\)\.? *(.*)$/;

  function hoaDau(chu) { return chu.charAt(0).toUpperCase() + chu.slice(1); }

  function muiTen(chu) { return h("span", {class: "sd-mui", "aria-hidden": "true"}, chu || "→"); }

  /* Ba bước làm một bài, nối bằng mũi tên. */
  function buoc(d) {
    var o = [];
    d.buoc.forEach(function (b, i) {
      if (i) o.push(muiTen());
      o.push(h("div", {class: "sd-buoc"}, h("strong", {}, b.dau), h("span", {}, b.chu)));
    });
    return h("div", {class: "sd-hang"}, o);
  }

  /* Sơ đồ chọn nhóm: mỗi dòng một câu hỏi và kết quả tương ứng. */
  function quyetDinh(d) {
    return h("ol", {class: "sd-quyet-dinh"}, d.hoi.map(function (q) {
      return h("li", {}, h("span", {class: "sd-hoi"}, q.hoi),
        h("span", {class: "sd-nhanh"}, q.nhanh.map(function (n) { return h("span", {class: "sd-tra-loi"}, h("b", {}, n.khi), muiTen(), n.chon); })));
    }));
  }

  /* Ý gốc ở trên, hai câu trả lời rẽ xuống, mỗi câu ghi tiêu chí được đánh giá cao. */
  function cay(d) {
    return h("div", {class: "sd-cay"}, h("div", {class: "sd-goc"}, h("small", {}, d.nhan_goc), d.goc), muiTen("↓"),
      h("div", {class: "sd-luoi"}, d.nhanh.map(function (n) {
        return h("div", {class: "sd-the"}, h("p", {class: "sd-y"}, "“" + n.y + "”"), h("p", {}, n.vi_sao), h("span", {class: "sd-nhan"}, n.tieu_chi + " ↑"));
      })));
  }

  /* "câu trả lời → Chọn <mã> (<tên nhóm>) vì ..." thành thẻ: câu trả lời, huy hiệu nhóm, lý do chữ nhỏ. Câu không theo mẫu thì giữ nguyên. */
  function theNhom(muc) {
    var m = RE_CHON.exec(muc);
    if (!m) return h("li", {class: "sd-the sd-rong"}, muc);
    return h("li", {class: "sd-the"}, h("p", {class: "sd-y"}, m[1]),
      h("p", {class: "sd-chon"}, muiTen(), h("span", {class: "huy-hieu-nhom"}, m[2]), h("strong", {}, m[3])),
      m[4] ? h("p", {class: "sd-ly-do"}, hoaDau(m[4])) : null);
  }

  function theX(muc) {
    return h("li", {class: "sd-the sd-x"}, h("span", {class: "sd-dau-x", "aria-hidden": "true"}, "X"), h("span", {}, muc));
  }

  /* "Tên tiêu chí: mô tả" thành ba thẻ có thang 1–5. */
  function theTieuChi(muc) {
    var i = muc.indexOf(": ");
    return h("li", {class: "sd-the"}, h("strong", {class: "sd-ten"}, muc.slice(0, i)), h("p", {}, hoaDau(muc.slice(i + 2))), h("span", {class: "sd-nhan"}, "1 – 5"));
  }

  function quyTacDiem(muc, nhan) {
    return h("li", {class: "sd-the"}, h("span", {class: "sd-so"}, nhan), h("p", {}, muc));
  }

  /* Ảnh đồ vật kèm công dụng ghi trên đề: nhắc lại đúng công dụng đó thì chọn X. */
  function dayAnh(anh) {
    return h("div", {class: "sd-anh"}, anh.map(function (a) {
      return h("figure", {}, h("img", {src: a.src, alt: a.ten, width: 90, height: 90}), h("figcaption", {}, h("span", {}, a.ten), h("strong", {}, a.cong_dung), h("span", {class: "sd-dau-x"}, "X")));
    }));
  }

  SM.rateSoDo = {
    soDo: function (k) {
      var d = k.so_do, ve = {buoc: buoc, quyet_dinh: quyetDinh, cay: cay}[d.kieu];
      return h("div", {class: "sd"}, k.dam ? h("p", {class: "sd-dau-de"}, k.dam) : null, d.chu_ngan ? h("p", {class: "hd-doan"}, d.chu_ngan) : null, ve(d));
    },
    ds: function (k) {
      var ve = {vi_du_nhom: theNhom, the_x: theX, the_tieu_chi: theTieuChi}[k.kieu];
      var muc = k.muc.map(function (m, i) { return k.kieu === "quy_tac_diem" ? quyTacDiem(m, k.nhan[i]) : ve(m); });
      return h("div", {class: "sd"}, h("ul", {class: "sd-luoi sd-" + k.kieu}, muc), k.anh ? dayAnh(k.anh) : null);
    }
  };
})();
