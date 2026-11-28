/* Logic thuần của "phần chấm" (không đụng DOM, test được bằng node): lọc mục theo đợt và phần, đếm trạng thái, tìm mục chưa xong.
   Phần 1 = game 1 (xếp công dụng vào nhóm), Phần 2 = game 3 (chấm ý tưởng). Một phần = các mục cùng đợt và cùng game, theo thứ tự đã trộn. */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});

  SM.ratePhan = {
    /* Các mục của một phần (đợt + game), giữ nguyên thứ tự server trả. */
    loc: function (muc, dot, game) { return muc.filter(function (m) { return m.dot === dot && m.game === game; }); },
    viTri: function (ds, code) { for (var i = 0; i < ds.length; i++) if (ds[i].item_code === code) return i; return -1; },
    /* Vị trí mục đầu tiên chưa chấm xong (nháp hoặc chưa chấm); -1 nếu đã xong hết. */
    dauChuaXong: function (ds) { for (var i = 0; i < ds.length; i++) if (ds[i].trang_thai !== "xong") return i; return -1; },
    dem: function (ds) {
      var k = {xong: 0, nhap: 0, chua: 0};
      ds.forEach(function (m) { k[m.trang_thai] = (k[m.trang_thai] || 0) + 1; });
      return k;
    },
    khac: function (game) { return game === 1 ? 3 : 1; },
    /* "Phần 1 · Ý 5/20" hoặc "Phần 2 · Bài 5/20" (đếm theo từng phần). t = SM.ui.cham_bai. */
    tieuDe: function (t, game, i, tong) { return SM.thayThe(game === 1 ? t.phan1_so : t.phan2_so, {i: i, tong: tong}); },
    tenPhan: function (t, game) { return game === 1 ? t.ten_phan1 : t.ten_phan2; }
  };
})();
