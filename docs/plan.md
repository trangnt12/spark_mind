# Lịch làm việc 20/11/2026 – 11/1/2027
Nguồn: bảng `notebook_hang_ngay` của Trang. Mốc đã chốt (đổi 23/11/2026): thử nghiệm 29/11, ~~mở thu hướng 2 từ 1/12 đến 20/12~~ (bản cũ; nay 3/12 đến hết 20/12, xem lịch 29/11), báo cáo cuối tháng 12. Việc đã xong: cài đặt, notebook 01, nạp MongoDB, endpoint nhận Google Form (19/11).

> **Lịch ngày 29/11/2026 thay thế bản ngày 23/11 ở bảng bên dưới (từ dòng 29/11 trở đi) và ở mục "Lịch cuối năm".** Các dòng cũ giữ lại chỉ để tra lịch sử; lịch có hiệu lực là mục "Lịch mới (29/11/2026)" ngay dưới đây.

## Việc ngày 29/11/2026 (đã qua, giữ làm lịch sử)
Ô chưa đánh dấu nghĩa là CHƯA ĐƯỢC XÁC NHẬN trong repo, không chắc là chưa làm.
- [ ] Xem giao diện người chấm trên máy (trang chủ có thẻ và biểu đồ khi dữ liệu rỗng, danh sách bài, chấm chi tiết, hướng dẫn).
- [x] Chạy prompt S-01 (khóa đăng nhập theo tên) và S-08 (ghim phiên bản): xong 27/11, xem `docs/decisions.md` mục "Khóa đăng nhập theo tên và ghim thư viện". (Còn việc nhỏ: chưa build thử trên Render, sẽ biết khi deploy tối nay.)
- [ ] Kiểm tra Console (F12) không có lỗi CSP ở `/`, `/huong-1`, `/play`, `/admin`, trang chấm, trang hướng dẫn.
- [ ] Điền `huong1_url` (link Google Form chính thức); kiểm tra Google Form: tắt thu email, tắt giới hạn 1 phản hồi. (Ghi chú: `content/landing_ui.json` hiện đã có một link `forms.gle`, Trang cần xác nhận đó là link chính thức; chưa kiểm Google Form.)
- [ ] Đọc kỹ slide trong `content/rater_guide.json` (slide 5, 7, 8).
- [ ] Commit từng nhóm thay đổi (không có `.env`, `outputs/`, `backups/`).
- [ ] Tối (nhóm pilot đã nghỉ): sao lưu Atlas, deploy, kiểm tra cookie Secure và HttpOnly, Console không lỗi CSP.
- [x] Trên bản đã deploy: xóa các đợt chấm cũ, rút đợt pilot (nhãn `pilot`, 9 người, seed 2711, chọn `rater_01`, `rater_02`, `test_rate`).
- [ ] Nhắn hai người chấm (không gấp, họ chấm từ thứ Ba 1/12); hỏi họ có rảnh 21 đến 27/12 và bao nhiêu giờ mỗi ngày.
- [x] Quyết định giữ hay bỏ dữ liệu pilot (giữ, đổi nhãn 01/12) (xem `docs/decisions.md` mục 29/11).
- [ ] Sau pilot: đổi tài khoản Atlas riêng cho Render (S-02) vào buổi tối.

Việc để sau: tạo mã thật theo lô, đặt `han_dong_huong2`, mở thu 3/12; S-10 chưa làm (ghi vào hạn chế báo cáo).

## Lịch mới (29/11/2026, cập nhật 04/12; thay thế bản ngày 23/11 và "Lịch cuối năm" bên dưới)
| Ngày | Việc |
|---|---|
| 29–30/11 | Deploy lên Render, kiểm tra bảo mật, sao lưu Atlas TRƯỚC khi deploy. |
| 1–4/12 | Hai người chấm (`rater_01`, `rater_02`) chấm thử đợt pilot trên web, gửi ghi chú và thời gian mỗi bài. Họ chỉ chấm được từ thứ Ba 1/12. |
| 3/12 (Thứ Năm) | MỞ THU THẬT hướng 2. |
| 3–20/12 | Kiểm tra và sao lưu hằng ngày; viết chương 1 đến 3; viết script chấm AI (chỉ Sonnet 5.5, ngân sách 5 USD; script xong 2/12) trước khoảng 10/12; chốt điểm tổng hợp game. |
| 20/12 (Chủ nhật) | CẢ HAI HƯỚNG ngừng thu hết ngày: đóng Google Form (hướng 1); `han_dong_huong2` = cuối ngày 20/12; sao lưu. Người hướng 2 bắt đầu trước hạn vẫn làm tiếp trong ân hạn 48 giờ đến hết 22/12 (giữ, chốt 04/12). |
| trước sáng 21/12 | Ghi xác nhận lại v2 (`reconfirm_consent.py`) cho người đã đủ xác nhận: chỉ người đó mới vào được mẫu chấm. |
| 21/12 (08:00) | HẠN RÚT DỮ LIỆU. Người hoàn thành sau mốc này rút được đến trước khi chốt ngày 31/12. |
| 21/12 (sáng) | Rút mẫu chấm MỘT lần duy nhất theo người, nhãn `that`, đủ điều kiện bài làm VÀ AI chấm được (v2, hoặc v1 đã xác nhận lại); loại 9 người đã chấm thử; ghi tên đợt, seed và số người vào `docs/decisions.md`. Số người **[CHỜ]**. |
| ~~23/12 (sáng)~~ 17/12 ✅ | (Đã làm sớm ngày 17/12, mốc cắt 17/12 17:07) Sao lưu, ĐÓNG BĂNG dữ liệu và mô hình HƯỚNG 1; chạy `freeze_data.py` rồi `reproduce_all.py` (xem "Danh sách đóng băng" cuối file; kiểm định ngoài, có và không có bài bị cờ, `make_contrib_thresholds.py`, `train_b4.py`, ~~cập nhật demo: 6/10, ±10, `model_version`~~ nay: KHÔNG thay mô hình trên web, quyết định 14/12). |
| 21–27/12 | Chấm tay hướng 2 (người chấm). AI chấm thẳng từ bài nộp mọi bài có cho phép AI chấm (game 1 và 3; quyết định 14/12, code chưa làm). |
| 22/12 (23:59) | Hết ân hạn NỘP BÀI (nộp tiếp 48 giờ của hướng 2; hạn đóng trong Cài đặt đã sửa thành 23:59 ngày 20/12, ngày 13/12). Ai rút dữ liệu sau khi rút mẫu: xóa trên web rồi chạy `scripts/replace_withdrawn.py` (README, mục "Khi có người rút dữ liệu"). |
| 29–30/12 | Tính kappa, so điểm AI với điểm người. |
| 31/12 | ĐÓNG BĂNG dữ liệu và kết quả chấm HƯỚNG 2; chạy lại kiểm chứng ngoài mẫu. |
| 28/12–2/1 | Viết kết quả và bàn luận (số hướng 2 cuối cùng điền sau khi đóng băng 31/12). |
| 2–3/1/2027 | Gửi thầy bản gần hoàn chỉnh. |
| 11/1/2027 | Nộp điện tử về trường. |
| Tháng 1 (tùy chọn) | Mở hướng 1 trên web (đổi `huong1_url` và dòng "Hướng dẫn dùng Google Form"); xuất CSV Google Form và kiểm tra số lượng TRƯỚC khi xóa form. |

**Đã quyết (29/11, cập nhật 04/12):** bên thu thật được báo "đến 20/12"; `han_dong_huong2` = cuối ngày 20/12; cả hai hướng ngừng thu hết 20/12; giữ ân hạn 48 giờ; đóng băng hướng 1 ~~ngày 23/12~~ (nay: đã đóng băng 17/12, mốc cắt 17/12 17:07); rút mẫu chấm sáng 21/12, chấm 21–27/12, ân hạn nộp bài đến 23:59 ngày 22/12; hạn rút dữ liệu 08:00 ngày 21/12, người hoàn thành sau mốc này rút được đến trước khi chốt ngày 31/12, kappa 29–30/12, đóng băng hướng 2 ngày 31/12; pilot đã đổi nhãn sang `that` (01/12).

**[CHỜ QUYẾT ĐỊNH]** còn lại:
- Số người trong mẫu chấm (chọn theo thời gian mỗi bài đo ở pilot).

| Ngày | Việc | Kết quả |
|---|---|---|
| 20/11 ✅ | Notebook 02 (mô tả, Cronbach alpha, so sánh nhóm, tương quan); nội dung form B và 3 game nháp trong `content/` | Bảng T1–T5, nội dung game nháp (đã xong) |
| 21/11 ✅ | Server, Render, Apps Script, hướng 2 lát cắt 1, tạo mã | Server chạy trực tuyến (đã xong) |
| 22/11 ✅ | Giao diện nhập mã, đồng ý, thông tin cơ bản, form B, game 1, chữ khớp form, ảnh game, giao diện xanh lá | Game 1 chơi được (đã xong) |
| 23/11 | Notebook 03: RF, XGBoost, baseline, CV 5 lớp lặp lại trên 3 bản dữ liệu | Bảng so sánh mô hình |
| 24/11 | Notebook 04: SHAP, kiểm tra `pred_contribs`, lưu mô hình | Biểu đồ SHAP, file mô hình |
| 25/11 ✅ | `/api/predict` (API dự đoán), mô hình B4, demo, trang kết quả, endpoint `/api/admin/memory`, chữ kết quả đã duyệt | Mốc: lõi hướng 1 xong (đã xong; còn "Danh sách đóng băng mô hình sáng 23/12") |
| 24–27/11 | Game 2 + `completed_at` khi đủ 3 game (✅ đã xong 24/11, game 3 ✅ xong 25/11); cờ chống gian lận bản gọn (đo thời gian từng câu, không có câu kiểm tra chú ý; ✅ xong 24/11); tạo mã hàng loạt theo lô (✅ xong 24/11); game 3 | Cả 3 game chơi được, cờ chống gian lận, mã theo lô (✅ game 3 và luồng hoàn thành xong 25/11) |
| 28/11 | Thử trên điện thoại; script sao lưu MongoDB (✅ script xong 25/11, còn chạy thử thật) | Danh sách lỗi, bản sao lưu |
| 29/11 | Thử nghiệm ~20 người (gắn nhãn `pilot`) | Danh sách lỗi từ người thử |
| 30/11 | ~~Sửa lỗi; xóa dữ liệu pilot; chạy thử script chấm AI~~ (thay thế bản ngày 29/11: deploy, kiểm tra bảo mật, sao lưu; giữ hay bỏ pilot quyết ngày 29/11, nghiêng về giữ, nếu giữ thì relabel pilot thành `that`; script chấm AI viết trước ~10/12) | Bản ổn định |
| 1/12 | ~~MỞ THU HƯỚNG 2 (đến 20/12)~~ (thay thế bản ngày 29/11: mở thu thật dời sang 3/12; 1–4/12 là hai người chấm chấm thử pilot) | |
| trước 10/12 | Web quản trị chấm (phiên 3) xong | Trang quản trị chấm |
| trước 15/12 | Phiên 4 xong | |

## Việc phát sinh
- 28/11 (chấm theo BÀI, rút mẫu theo NGƯỜI, thay thế thiết kế người chấm trước đó): mỗi bài là toàn bộ phần làm của một người chơi (Phần 1 các ý game 1, Phần 2 hai ô game 3); trang "Mẫu chấm" rút theo số người (`rating_sample.py`, `scripts/make_rating_sample.py --n-people`); người chấm có trang chủ, danh sách bài, chấm một bài một trang, hướng dẫn slide (`rating_bai.py`, `rater_home.py`, `web/admin/js/page-rate*.js`). Kappa vẫn theo mục. Đợt cũ (rút theo mục) phải xóa và rút lại. Xem `docs/decisions.md` mục "Chấm theo BÀI". [TODO] Trang duyệt chữ giao diện/slide và cách tính thời gian theo mục; [TODO] xóa các đợt cũ trên Atlas (nếu có) bằng web trước khi rút lại.
- 28/11 (thiết kế lại trải nghiệm người chấm): trang chủ rater (`#/rate-home`, thống kê cá nhân), chấm theo hai phần với bố cục hai cột, ngăn kéo "Xem bảng mốc", trang Hướng dẫn dạng slide và đọc toàn bộ (`content/rater_guide.json`, `web/admin/js/page-rate*.js`, `rate-*.js`, `src/sparkmind/rater_home.py`, `tests/test_rater_home.py`, `tests/rater_ui_dom_test.js`). Xem `docs/decisions.md` mục cuối. [TODO] Trang duyệt chữ slide và chữ trên giao diện; [TODO] quyết định có cho admin thấy menu của rater không (hiện chỉ gõ đường dẫn).
- 28/11 (quản trị đợt chấm): trang "Mẫu chấm" có thêm nút "Sửa người chấm" và "Xóa đợt" (`src/sparkmind/rating_batch_admin.py`, `server/admin_rating_batch_api.py`, `web/admin/js/page-rating-batch-admin.js`, `tests/test_rating_batch_admin.py`). **Quy tắc: đợt nhãn `that` đã có điểm KHÔNG xóa được qua web** (phải dùng quy trình riêng, hỏi Trang trước); chỉ đợt `thu`/`pilot` mới xóa kèm điểm; đợt khóa không xóa, không sửa. Xem `docs/decisions.md` mục cuối. Bổ sung cùng ngày: người chấm chọn từ danh sách (`rating-nguoi-cham.js`, `GET /api/admin/rating/raters`), server kiểm tra tên, xem trước theo từng tình huống game 3.
- 26/11 (phiên 3, chấm điểm trên web): rút mẫu (`scripts/make_rating_sample.py` và nút ở trang quản trị), trang chấm cho `rater` (`#/rate`), tiến độ, độ đồng thuận (Cohen's kappa, kappa trọng số bậc hai), xem câu trả lời, xuất CSV, dọn dữ liệu thử có kèm điểm chấm. Còn cần Trang duyệt: bảng mốc 1–5 game 3 (`content/rating_guide.json`), ngưỡng kappa tối thiểu 20 mục và ngưỡng "lệch" 2 điểm; còn lại: điểm AI (`ai_scores`) ở phiên sau. Xem `docs/decisions.md` mục "Chấm điểm trên web".
- 25/11 (sao lưu MongoDB): `scripts/backup_mongo.py`, `scripts/restore_mongo.py`, `src/sparkmind/backup.py`, `tests/test_backup.py`; sao lưu chỉ đọc, khôi phục chỉ vào database mới. Việc còn lại: chạy sao lưu thật hằng ngày từ 28/11 và thử khôi phục vào database tạm một lần. Xem `docs/decisions.md` mục cuối.
- 24/11 (cờ và lô mã): `src/sparkmind/flags.py`, `flags_store.py`, `scripts/compute_flags.py`, `web/thoigian.js` (đo thời gian từng câu), cờ `lam_qua_nhanh`, `mot_dap_an`, `bi_gian_doan` ở `participants.flags`; `make_codes.py --batch`; trang quản trị có cột/lọc cờ, thống kê cờ ở Tổng quan, thống kê theo lô mã. Quyết định của Trang: KHÔNG thêm câu kiểm tra chú ý. Việc còn lại: chỉnh ngưỡng `config.CO_*` sau pilot 29/11 rồi chạy `python scripts/compute_flags.py`.
- 22/11: `tests/test_form_text.py` (kiểm tra chữ trên giao diện khớp nội dung form).
- 22/11: `docs/credits.md` (ghi nguồn, tác giả ảnh game: gạch, chai, ghế).

- 25/11 (thiết kế lại luồng game 1–2–3): game 2 nộp chỉ trả {ok}, đáp án chỉ ở `GET /api/research/review` sau `completed_at`; game 3 một màn, menu trái, một lần nộp, đo thời gian từng ô; khối hướng dẫn bốn mục từ content; tên nút thống nhất ("Tiếp tục", cuối game 3 "Nộp bài"); trang tổng kết có nút "Xem lại bài của bạn" (`web/review.js`, `web/game_chung.js`). Xem `docs/decisions.md` mục cuối.
- 25/11 (trang tổng kết): khối "Mô hình đã dựa vào đâu?" thu gọn, 4 gạch đầu dòng; số 6/10 và ±10 gom về `results_ui.json` > `so_mo_hinh`; nút "Xem lại kết quả bài làm" dưới điểm, mở thẳng `#xem-lai` (F5, Back đúng chỗ, chỉ khi đã hoàn thành); thẻ cảm ơn mailto ở cuối trang. Test: `tests/test_result_page.py`.
- 24/11 (tối): luồng quay lại/khôi phục theo từng màn (F5 giữ màn, quay lại mọi trang, hỏi tiếp tục hay làm mới khi vào lại), nút "Tiếp tục", nút xanh trang giới thiệu bên phải, bỏ dòng "Không phải bạn?".
- 24/11 (chiều): sửa viền lỗi bị đè, bản nháp `sessionStorage` (`web/nhap.js`), `no-cache` cho `/play`, xem lại game đã nộp, dải tên game, bố cục game 2 mới.
- 24/11 (sửa): kết quả game 2 tô xanh/đỏ có ✓/✗; `GET /api/research/progress` (`src/sparkmind/progress.py`, `server/progress_api.py`) để F5 hoặc nhập lại mã về đúng bước dở dang, điền sẵn câu trả lời, khóa sửa khảo sát sau `completed_at`; đổi `edited_at`/`edit_count` thành `sua_luc`/`so_lan_sua`.
- 24/11: game 2 (`server/game2.py`, `src/sparkmind/game2_store.py`, `score_game2.py`, `web/game2.js`) và `completed_at` (`game_store.kiem_tra_hoan_thanh`, danh sách `config.GAME_BAT_BUOC`).
- 23/11: `docs/rubric_game1.md` và `src/sparkmind/score_game1.py` (lọc ý hợp lệ, đếm fluency; không chấm lúc nộp).
- **Làm khi phân tích (sau khi thu xong, sau 20/12):** chấm đa dạng (flexibility) và độc đáo (originality) của game 1. AI gán nhóm công dụng cho từng ý hợp lệ và gom ý tương tự; 2 người chấm kiểm tra lại một mẫu (cùng mẫu rút một lần sáng 21/12, xem lịch mới). Độc đáo tính trong cùng đồ vật, ý xuất hiện ở dưới 5% người chơi. Chi tiết: `docs/rubric_game1.md`.

- 26/11 (phiên 4b, sức khỏe hệ thống và rà soát bảo mật): trang `#/health` (`src/sparkmind/health.py`, `server/admin_health_api.py`, `web/admin/js/page-health.js`), `docs/security_review.md` (15 phát hiện, có mức độ), sửa ngay: tiêu đề bảo mật toàn site, giới hạn body 256 KB, bộ đếm tốc độ không phình RAM, tắt `/docs`. Test: `tests/test_health_security.py`. **Việc còn lại cho Trang (nên xong trước 29/11):** chọn cách chặn dò mật khẩu admin khi IP giả được (S-01), tạo tài khoản Atlas `readWrite` riêng cho Render (S-02), mở thử 5 trang sau khi deploy xem Console có lỗi CSP (S-14), kiểm cờ Secure của cookie (S-13); trước 1/12: ghim `requirements-server.txt` (S-08). Phiên 4 phần còn lại (nếu có) vẫn trước 15/12.
- 26/11 (hướng 1 trên web, kênh thu thứ hai, đóng mặc định): `/huong-1/khao-sat` (`server/huong1_web.py`, `src/sparkmind/form1_web.py`, `web/survey1*.js`, `content/survey1_ui.json`, `tests/test_huong1_web.py`, `tests/survey1_dom_test.js`); lưu `survey_form1` với `nguon="web"`; cờ `trung_mau` trong `run_cleaning.py`. Việc còn lại cho Trang: xác nhận các chỗ không khớp ở `docs/decisions.md` (mục "Hướng 1 trên web"), đối chiếu văn bản đồng ý với Google Form; từ tháng 1 bật công tắc `huong1_web_mo` và đổi `huong1_url` ở `content/landing_ui.json`.
- 26/11 (landing page): `/` landing đầy đủ + popup chọn hướng + `/huong-1` (`web/landing*.js`, `landing.css`, `huong1.js`, `server/landing_page.py`, `content/landing_ui.json`, `tests/test_landing.py`, `tests/landing_dom_test.js`, `tests/huong1_dom_test.js`). Việc còn lại cho Trang: `dong_y_url`; (đã xong 28/11: thời gian hướng 2 đồng bộ "khoảng 15–20 phút", xem decisions.md); xem các chỗ chưa khớp văn bản đồng ý.

## Ba game (đã chốt hướng)
1. Đồ vật bí ẩn (kiểu AUT): số ý, số ý hợp lệ (AI lọc), độ độc đáo theo tần suất.
2. Soi lỗi AI (đã xong 24/11): 12 ý, 5 ý sai, chọn ý cho là sai, +1/−1, tối thiểu 0, tối đa 5, chấm tự động; không nói số ý sai.
3. Làm tốt hơn AI (đã xong 25/11): 2 tình huống cố định (`g3_t1`, `g3_t2`), mỗi tình huống viết từ 80 ký tự trở lên (đếm ký tự, đổi 25/11), tối đa 800 ký tự; không hiện điểm cho người chơi. Chấm AI (collection riêng): cả game 1 và game 3, chấm thẳng từ mọi bài nộp có cho phép AI chấm (quyết định 14/12, thay "chỉ toàn bộ bài game 3"); ~~2 người chấm kiểm tra trên mẫu 100–150 bài rút đều hai tình huống~~ (bản cũ, thay ngày 29/11) nay mẫu chấm người rút theo số người một lần sáng 21/12 [CHỜ: số người theo thời gian mỗi bài ở pilot]. Rubric sẽ viết cùng script chấm (bản nháp cũ `them_y_moi`/`khac_goc`/`kha_thi` đã bỏ khỏi file nội dung).
Nội dung nháp: `content/games/`, `content/form_b.json`.

## Lịch cuối năm (cập nhật 23/11/2026) — BẢN CŨ, ĐÃ BỊ THAY bởi lịch 29/11, xem "Lịch mới (29/11/2026)" ở đầu file; giữ để tra lịch sử
Lý do đổi (23/11, nay đã bị thay): thu hướng 2 mở sớm hơn (1/12 thay vì 7/12) và kéo dài 1/12–20/12 để đủ 300 người; vì vậy dồn việc code và thử nghiệm vào 24–30/11.
| Ngày | Việc |
|---|---|
| 1/12 | ~~Mở thu hướng 2~~ (nay 3/12) |
| trước 10/12 | Web quản trị chấm (phiên 3) xong |
| 12–15/12 | ~~Rút mẫu (khoảng 100–150 bài) cho 2 người chấm; người chấm chỉ kiểm chứng điểm AI trên mẫu này~~ (nay: rút một lần sáng 21/12) |
| trước 15/12 | Phiên 4 xong |
| 20/12 | Hướng 2 đóng thu (vẫn đúng: cuối ngày 20/12) |
| 22/12 | ~~Chốt (đóng băng) dữ liệu~~ (nay: sáng 23/12); hướng 1 đóng thu (khoảng) |
| 23/12 | ~~Hạn chót người chấm nộp kết quả~~ (nay: người chấm 21–27/12) |
| 23–27/12 | ~~Chạy lại mô hình, SHAP, Kappa~~ (nay: mô hình hướng 1 sáng 23/12, kappa 29–30/12) |
| 24/12–2/1 | Viết đề án |
| 2–3/1/2027 | Gửi thầy bản gần hoàn chỉnh |
| 11/1/2027 | Nộp điện tử về trường |

## Danh sách đóng băng mô hình hướng 1 (ĐÃ LÀM ngày 17/12, thay lịch sáng 23/12)
Bản chính thức: `outputs/freeze/h1_20261217_20261217_170854` (mốc cắt 17/12 17:07 giờ VN, 1041 phiếu, `chinh_thuc: true`).
Làm theo thứ tự, mỗi bước chạy xong mới sang bước sau:
1. `python scripts/backup_mongo.py`.
2. `python scripts/freeze_data.py --source h1 --cutoff "2026-12-17 17:07"`. Xem `chinh_thuc: true`, ghi lại tên thư mục.
3. `python scripts/reproduce_all.py --du-lieu outputs/freeze/<bản h1>`: ra toàn bộ bảng, hình, mô hình trong `outputs/reproduce/<ngày_giờ>/`. Đọc số, đọc lại phần chữ diễn giải.
4. KHÔNG chép mô hình mới vào `models/`: web giữ mô hình n = 297 đến sau khi bảo vệ (quyết định 14/12). `content/results_ui.json` không đổi.
5. Ghi số thật của đề án vào `docs/decisions.md` (lấy từ `ket_qua.json` và các bảng của lần chạy), gồm bảng độ nhạy câu chữ `T12_sensitivity_wording.csv`.
6. Chạy `python -m pytest tests -q`, rồi commit. Không cần deploy.

Ngày 31/12 (hướng 2): `freeze_data.py --source h2 --cutoff "2026-12-22 23:59"`, rồi `reproduce_all.py --du-lieu outputs/freeze/h1_20261217_20261217_170854 --h2 <bản h2>`.
