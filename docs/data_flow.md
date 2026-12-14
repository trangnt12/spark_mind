# Luồng dữ liệu

```
Google Form ──(Apps Script)──┐
Web hướng 1 (form tự chấm) ──┼──► survey_form1  (DỮ LIỆU GỐC, không sửa)
File Excel cũ ──(import)─────┘          │
                                        │ làm sạch từng form (clean)
                                        ▼
                                  survey_clean  (có điểm, cờ chất lượng, in_chinh/in_chat/in_rat_chat)
                                        │
                  ┌─────────────────────┴───────────────┐
                  ▼                                     ▼
          Notebook 02–04                        Mô hình đã lưu (models/) cho server dự đoán
```

## Nguyên tắc
1. **Dữ liệu gốc không bao giờ bị sửa.** Mọi thứ khác tính lại được từ `survey_form1`.
2. **Mỗi form có một mã (`_id`) tính từ nội dung.** Nhập lại cùng một form không tạo bản sao.
3. **Cờ chất lượng tính riêng cho từng form** (chọn một mức, mâu thuẫn...). Vì vậy form mới được làm sạch ngay khi nộp và kết quả giống hệt làm sạch lại cả bảng (có test kiểm tra điều này).
4. **Gắn cờ, không xóa.** Ba bản dữ liệu là ba bộ lọc trên cùng một bảng.

## Khi có form mới
- Từ Google Form: Apps Script gửi sang server, server ghi `survey_form1`, làm sạch form đó, ghi `survey_clean`.
- Từ web (`/huong-1/khao-sat`, mở từ tháng 1): server nhận mã lựa chọn, đổi thành chữ y hệt Google Form, rồi làm đúng như trên với `nguon = "web"` (thêm trường `thoi_gian_lam_bai`). Không thu email hay tên.
- Làm sạch cả bảng bất cứ lúc nào: `python scripts/run_cleaning.py` (cũng gắn cờ `trung_mau` cho các form có mọi câu trả lời giống hệt nhau, kể cả giữa google_form và web).

## Mô hình KHÔNG tự huấn luyện lại mỗi lần có form
Số trong báo cáo phải cố định. Quy ước:
- Làm sạch: tự động, mỗi form mới.
- Huấn luyện lại và xuất bảng, hình: chạy tay (notebook 03, 04, `scripts/train_b4.py`, `scripts/train_rf.py`) khi cần xem số mới.
- Khi chốt số cho báo cáo: **đóng băng** một phiên bản dữ liệu (`scripts/freeze_data.py`: mốc cắt, số dòng, SHA-256), rồi `scripts/reproduce_all.py --du-lieu <bản đó>`; mọi bảng trong báo cáo lấy từ lần chạy này.

## Hướng 2 (web có mã tham gia)
```
Người tham gia ─► participants, behavior_answers, self_assessment, game_responses (dữ liệu gốc hướng 2)
                      │
                      ├─► make_rating_sample.py ─► rating_items ─► ratings (người) và ai_scores (AI, chạy cục bộ)
                      └─► export_h2_features.py ─► outputs/h2_*.csv ─► validate_h2.py (kiểm chứng ngoài mẫu)
```
Lịch: cả hai hướng ngừng thu hết 20/12/2026 (hướng 2 đóng 23:59 ngày 20/12, đã sửa trong Cài đặt ngày 13/12, và có ân hạn nộp bài 48 giờ đến hết 22/12); đóng băng hướng 1 ngày 23/12; rút mẫu chấm sáng 21/12, chấm 21–27/12, ân hạn nộp bài đến 23:59 ngày 22/12; hạn rút dữ liệu 08:00 ngày 21/12, người hoàn thành sau mốc này rút được đến trước khi chốt ngày 31/12, kappa 29–30/12, đóng băng hướng 2 ngày 31/12. Mẫu chấm thật chỉ gồm người AI cũng chấm được (consent v2, hoặc v1 đã xác nhận lại). Đợt chấm lưu cả danh sách thứ tự theo seed; ai rút dữ liệu sau đó thì xóa trên web rồi chạy `replace_withdrawn.py` để lấy người dự bị kế tiếp.

## Khóa chuẩn của một form
`thoi_gian, A1, A2, A3, A4, B1, B2, B3, B4_1..B4_7, B5, B6, B7, C1..C5, C6, nguon`.
Apps Script và web đều phải gửi đúng các khóa này (xem `src/sparkmind/columns.py`).

## Phiếu SUS (đánh giá mức độ dễ sử dụng)
- Trang `/sus` (mở bằng công tắc ở trang Cài đặt) → `POST /api/sus/submit` → collection `sus_responses`. Không nối với bất kỳ collection nào khác.
- Xem và xuất CSV ở trang quản trị mục "SUS"; số cho báo cáo: `python scripts/sus_report.py`.
