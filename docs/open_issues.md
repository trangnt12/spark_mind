# Điểm mâu thuẫn và còn mơ hồ (lập 04/12/2026)

Trạng thái: chưa làm / đang làm / đã xong / để sau. Người quyết: Trang / thầy / Claude Code. "Đã xong" nghĩa là đã sửa trong repo; phần web chỉ có hiệu lực sau khi commit và deploy.

## A. Cần xử lý sớm
| # | Vấn đề | Trạng thái | Người quyết | Ghi chú |
|---|---|---|---|---|
| 1 | Quy ước chấm của AI khác người chấm (`rater_guide.json` xếp "chậu cây trang trí" vào B theo mục đích; `ai_scoring_conventions_v0.md` xếp theo vật tạo ra; mốc "Khả thi" khác nhau) | để sau | Trang, thầy | Phải xong trước khi khóa prompt 13/12 |
| 2 | Không chạy lại được AI trên đợt pilot để chỉnh prompt (người pilot là v1) | chưa làm | Trang | Sau `reconfirm_consent.py --apply` chỉ người từ 18 tuổi đủ điều kiện |
| 3 | Mẫu người chấm khác mẫu AI chấm; chưa chốt số người | đang làm | Trang | 04/12: mẫu chấm tay chỉ rút người AI chấm được (đã sửa code). Còn chốt số người trước sáng 21/12 |
| 4 | A4 = 4 làm xong 3 game thì trang kết quả báo lỗi; A4 = 3 vẫn nhận dự đoán | đã xong | Claude Code | Chờ deploy |
| 5 | Chữ đồng ý không khớp thực tế (IP "phát hiện trùng", họ tên, bài viết tay, thiếu IP băm/thiết bị/thời gian, cách rút dữ liệu) | đã xong | Trang | Bản chữ v2.1, chờ deploy |
| 6 | Chữ đồng ý hướng 1 trên web tự mâu thuẫn; "Xem chi tiết" hiện văn bản hướng 2 | để sau | Trang | Tháng 1 |

## B. Khoa học
| # | Vấn đề | Trạng thái | Người quyết | Ghi chú |
|---|---|---|---|---|
| 7 | Vai trò của 3 game và điểm tổng hợp game chưa định nghĩa | để sau | Trang, thầy | |
| 8 | Game 1: độ linh hoạt và độc đáo chưa có phương pháp và code | chưa làm | Trang, thầy | |
| 9 | Chưa có ngưỡng kappa chấp nhận được và cách phân xử khi lệch | để sau | thầy | |
| 10 | Chưa có luật loại chính thức khi phân tích hướng 2 | để sau | Trang, thầy | 04/12 đã chốt: không loại vì cờ; báo cáo 3 mức và độ nhạy |
| 11 | Ngưỡng cờ còn ghi "TẠM" | đã xong | Trang | Chốt 04/12 |
| 12 | Mô hình nào là chính (RF hay XGBoost); RF không được lưu; kiểm chứng hướng 2 chỉ có XGBoost | đã xong | Trang, thầy | 04/12 chốt: so macro-F1 CV hướng 1 trên bản chính 297, đủ biến; Random Forest là mô hình chính; báo cáo cả hai; số cuối chạy sau đóng băng. Web (demo, kết quả hướng 2) vẫn dùng XGBoost B4 |
| 13 | Hướng 1 không có form mới từ 05/11 (có 460, mục tiêu 1000) | chưa làm | Trang | Hạn thu 20/12 |
| 14 | Lịch hướng 1 mâu thuẫn (Google Form đến hết tháng 12 và đóng băng 23/12) | đã xong | Trang | Ngừng thu hết 20/12; Trang tự đóng Google Form |
| 15 | Mục tiêu 300 người hướng 2 (04/12: 43 hoàn thành), chưa có phương án nếu không đủ | để sau | Trang, thầy | |
| 16 | Chưa có lý do chọn ngưỡng mức 60 và 80 | chưa làm | Trang, thầy | |

## C. Tài liệu
| # | Vấn đề | Trạng thái | Người quyết | Ghi chú |
|---|---|---|---|---|
| 17 | `decisions.md` nói web hướng 1 trả kết quả và lời khuyên, code chỉ trả `ok` | đã xong | Claude Code | Sửa tài liệu theo code. Nếu muốn có tính năng thì là việc mới |
| 18 | Giữ hay bỏ pilot ghi "CHƯA QUYẾT" dù đã đổi nhãn | đã xong | Claude Code | |
| 19 | 18 người ngày 02/12 và A4 = 3 đã xác nhận nhưng báo cáo vẫn hỏi | đã xong | Claude Code | |
| 20 | KT1/KT2 còn trong `form_b.json` | đã xong | Trang | Đã xóa; web chưa từng hiển thị |
| 21 | Mục "Ba cờ" trong `decisions.md` thiếu cờ mới | đã xong | Claude Code | |
| 22 | `erd.dbml`: danh sách cờ và `flag_count` cũ | đã xong | Claude Code | |
| 23 | Khóa điểm game 3 ghi (participant_id, tinh_huong_id), thực tế là `item_code` | đã xong | Claude Code | |
| 24 | `erd.dbml`: bảng `scores` không dùng; danh sách `audit_log` thiếu | đã xong | Claude Code | |
| 25 | `data_flow.md` nhắc notebook 02–05 | đã xong | Claude Code | |
| 26 | README ghi tên trường "cần duyệt tay" trái quyết định | đã xong | Claude Code | |
| 27 | `plan.md` "Việc hôm nay 29/11" chưa đánh dấu | đã xong | Trang | Chuyển thành lịch sử; chỉ đánh dấu 2 việc có bằng chứng |
| 28 | `note_ba_overview.md` cũ một phần | đã xong | Claude Code | Sửa các chỗ lệch đã biết |
| 29 | `note_private.md` ghi sai lệnh | đã xong | Claude Code | |

## D. Code và việc chưa xác nhận
| # | Vấn đề | Trạng thái | Người quyết | Ghi chú |
|---|---|---|---|---|
| 30 | Công thức điểm sáng tạo viết hai nơi (`cleaning.py`, `research_store.py`) | chưa làm | Claude Code | |
| 31 | Hai hàm dài hơn 30 dòng (`cleaning.clean`, `run_cleaning.main`) | chưa làm | Claude Code | |
| 32 | Chưa xác nhận: S-02, S-13, S-14, dán lại Apps Script, `dong_y_url` trống | đang làm | Trang | 04/12: S-02 còn mở (tài khoản trong `.env` là `atlasAdmin`); tiêu đề bảo mật trên Render đúng; còn xem cookie và Console bằng trình duyệt |

## E. Phát sinh ngày 04/12
| # | Vấn đề | Trạng thái | Người quyết | Ghi chú |
|---|---|---|---|---|
| 33 | Chữ đồng ý nói IP băm dùng để chặn spam, nhưng chưa có code nào đọc `ip_hash` đã lưu | đã xong | Trang | Sửa chữ theo code (lưu để kiểm tra thủ công; giới hạn tốc độ dùng IP trong bộ nhớ). Không gửi thông báo cho 16 người v2. Chờ deploy |
| 34 | `data_report` dòng "AI chấm được" chỉ đếm v2 gốc | đã xong | Claude Code | Đếm cả v1 đã xác nhận lại. Phần dữ liệu công bố chuyển sang mục 38 |
| 35 | `rating_sample.py` không lọc consent: người v1 chưa xác nhận lại vẫn vào mẫu người chấm | đã xong | Claude Code | Mẫu nhãn that chỉ lấy người AI chấm được. Nút web cần deploy mới có hiệu lực |
| 36 | Ân hạn đến 22/12; lịch chấm và kappa | đã xong | Trang | Rút mẫu sáng 21/12, chấm 21–27/12, ân hạn nộp bài đến 23:59 ngày 22/12; hạn rút dữ liệu 08:00 ngày 21/12, người hoàn thành sau mốc này rút được đến trước khi chốt ngày 31/12, kappa 29–30/12, đóng băng 31/12 |
| 37 | `CLAUDE.md` mô tả hướng 1 "dự đoán bằng XGBoost" trong khi web hướng 1 không trả dự đoán | đã xong | Claude Code | Đã sửa `CLAUDE.md` |
| 38 | Dữ liệu công bố (nếu có): đề xuất chỉ gồm người đồng ý v2 hoặc đã xác nhận lại v2, VÀ đủ 18 tuổi hoặc có phụ huynh xác nhận trực tiếp | chưa làm | thầy | Hỏi thầy. Lưu ý: người dưới 18 đồng ý v2 trên web mới chỉ tự tick ô phụ huynh, nên theo tiêu chí này cũng chưa đủ nếu chưa có xác nhận trực tiếp. Chưa có script xuất |
| 39 | Hạn rút dữ liệu (08:00 ngày 21/12; sửa 14/12) chưa có trong chữ đồng ý (chữ hiện tại không nêu hạn rút) | chưa làm | Trang, thầy | Cần quyết: yêu cầu rút gửi sau mốc này xử lý thế nào |
| 40 | Chữ đồng ý nói không lưu địa chỉ IP gốc; lệnh khởi động trong README không có `--no-access-log` nên nhật ký truy cập của uvicorn trên Render có thể ghi IP | đã sửa tài liệu, chờ Render | Trang | Quyết định 13/12: tắt log truy cập từ nay; log cũ trên Render có thể còn chứa IP trong thời gian lưu của Render. Còn làm: thêm `--no-access-log` vào Start Command trên Render, deploy, xem tab Logs không còn dòng request có IP. Giờ deploy: **[CHỜ]** |
| 41 | Thay người rút dữ liệu sau khi rút mẫu | đã xong | Claude Code | Lưu danh sách thứ tự theo seed và `replace_withdrawn.py`. Cần deploy trước 21/12 nếu rút bằng nút web |
| 42 | Xóa người trên web không xóa `ai_scores`; mã mục có thể bị cấp lại | đã xong | Claude Code | Đã sửa, thêm `rating_counters`. Bản trên Render chỉ đúng sau khi deploy |
| 43 | Xóa cả một đợt chấm (đợt chưa có điểm người) không xóa `ai_scores` của đợt; sau đó không còn nối được điểm AI với người nếu họ xin rút | chưa làm | Trang | Đừng xóa đợt `that` đã chạy AI |

## F. Việc sau ngày đóng băng 23/12
| # | Vấn đề | Trạng thái | Người quyết | Ghi chú |
|---|---|---|---|---|
| 44 | Phân tích độ nhạy: huấn luyện lại không có 4 biến nền (`lop_so`, `cap_hoc`, `A2_nu`, `A2_khac`), so sánh macro-F1 và top SHAP với mô hình chính | chưa làm | Trang | Phân tích bổ sung, không dùng để chọn lại đặc trưng. Quyết định giữ 4 biến nền: `docs/decisions.md` mục 07/12/2026 |
