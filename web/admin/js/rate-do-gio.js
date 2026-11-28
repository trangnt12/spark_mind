/* Bộ đo thời gian chấm TỪNG MỤC trong một trang có nhiều mục. Thời gian chỉ chạy khi tab đang hiện, và chỉ tính cho mục đang được chú ý:
   mục nào vừa được bấm hoặc chọn thì giờ tính cho mục đó (mục đầu tiên của bài là mục được chú ý lúc mở trang).
   opt.now, opt.an: hàm thay cho Date.now và document.hidden (để test). */
(function () {
  "use strict";
  var SM = (window.SM = window.SM || {});

  SM.rateDoGio = function (opt) {
    opt = opt || {};
    var now = opt.now || Date.now, an = opt.an || function () { return document.hidden; };
    var tong = {}, dang = null, bat = null;   // tong: mili giây mỗi mục; dang: mục đang tính giờ; bat: lúc đoạn đang chạy bắt đầu (null = đang dừng)
    function chot() { if (dang !== null && bat !== null) tong[dang] = (tong[dang] || 0) + now() - bat; bat = null; }
    function chay() { if (dang !== null && bat === null && !an()) bat = now(); }
    function ghi() { if (an()) chot(); else chay(); }
    document.addEventListener("visibilitychange", ghi);
    return {
      chon: function (ma) { chot(); dang = ma; chay(); },
      /* Số giây đã cộng dồn của một mục (chưa trừ đi). */
      giay: function (ma) { chot(); chay(); return Math.round((tong[ma] || 0) / 1000); },
      /* Trừ số giây đã gửi lên server thành công. */
      tru: function (ma, n) { tong[ma] = Math.max(0, (tong[ma] || 0) - n * 1000); },
      xong: function () { chot(); document.removeEventListener("visibilitychange", ghi); }
    };
  };
})();
