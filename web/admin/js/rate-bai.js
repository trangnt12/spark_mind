/* Logic thuần của việc chấm theo BÀI (không đụng DOM, test được bằng node).
   Một bài = toàn bộ phần làm của MỘT người chơi (ẩn danh): Phần 1 là các ý game 1, Phần 2 là hai ô game 3.
   Trạng thái bài do server tính: "chua" (chưa lưu gì), "dang_do" (đã lưu nhưng chưa đủ), "xong" (mọi mục đã chấm đủ). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});
  var TRANG_THAI = ["chua", "dang_do", "xong"];

  SM.rateBai = {
    TRANG_THAI: TRANG_THAI,
    /* Lọc danh sách bài theo trạng thái ("tat_ca" = giữ hết), giữ nguyên thứ tự server trả (thứ tự bài đã trộn). */
    loc: function (ds, kieu) { return kieu === "tat_ca" || !kieu ? ds.slice() : ds.filter(function (b) { return b.trang_thai === kieu; }); },
    dem: function (ds) {
      var k = {tat_ca: ds.length, chua: 0, dang_do: 0, xong: 0};
      ds.forEach(function (b) { k[b.trang_thai] = (k[b.trang_thai] || 0) + 1; });
      return k;
    },
    /* Chia các mục của một bài thành Phần 1 (game 1) và Phần 2 (game 3), giữ thứ tự. */
    chiaPhan: function (muc) {
      return {p1: muc.filter(function (m) { return m.game === 1; }), p2: muc.filter(function (m) { return m.game === 3; })};
    },
    /* Các khóa điểm phải chọn của một mục: game 1 chỉ "nhom"; game 3 là ba tiêu chí trong rating_guide.json. */
    khoaDiem: function (game, huongDan) {
      return game === 1 ? ["nhom"] : huongDan.game3.tieu_chi.map(function (c) { return c.ma; });
    },
    /* Mục đã chấm đủ chưa: mọi khóa điểm đều có giá trị (X cũng là một giá trị). diem = {khóa: giá trị}. */
    duDiem: function (khoa, diem) {
      return khoa.every(function (k) { return diem[k] !== undefined && diem[k] !== null && diem[k] !== ""; });
    },
    /* Số mục đã chấm đủ trong một bài, từ trạng thái hiện tại của các ô (không cần chờ lưu). */
    soMucDu: function (cac) { return cac.filter(function (c) { return c.du(); }).length; }
  };
})();
