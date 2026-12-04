# Tìm hiểu quy trình làm sạch dữ liệu SparkMind (cho BA)

Ngày đọc: 04/12/2026. Chỉ đọc code, tài liệu, file Excel gốc và MongoDB Atlas (chỉ đếm số tổng hợp). Không sửa file nào của dự án.

## 0. Vài khái niệm cần biết trước

| Khái niệm | Nghĩa đơn giản |
|---|---|
| Hướng 1 | Khảo sát tự trả lời (Google Form, sau này thêm web). Dữ liệu gốc ở `survey_form1`, bản sạch ở `survey_clean` |
| Hướng 2 | Web có mã tham gia: form B, C1–C5, 3 game. Lưu ở `participants`, `behavior_answers`, `self_assessment`, `game_responses` |
| Đặc trưng (feature) | Cột đầu vào cho mô hình, giống tham số đầu vào của một hàm |
| Nhãn đầu ra | Cái mô hình cần đoán: mức sáng tạo **tự nhận thức** (từ C1–C5) |
| Rò rỉ (leakage) | Đầu vào vô tình chứa đáp án, làm kết quả đẹp giả |
| Cờ (flag) | Cột đánh dấu đúng/sai. Tự nó không xóa gì |

**Lưu ý đường dẫn:** không có file `src/sparkmind/run_cleaning.py`. File thật là `scripts/run_cleaning.py`; logic nằm ở `src/sparkmind/cleaning.py`.

---

## 1. Các bước làm sạch theo thứ tự chạy

### 1.1. `scripts/run_cleaning.py` (người điều phối)

1. **Đọc dữ liệu gốc** (dòng 31–36). Mặc định đọc `survey_form1` từ MongoDB; có `--tu-excel` thì đọc `data/raw/data_raw.xlsx`. Kết quả là một bảng, mỗi dòng một form, và số form được in ra.
2. **Gọi `clean()` rồi `gan_co_trung_mau()`** (dòng 37–39). `clean()` xử lý từng form; `gan_co_trung_mau()` so các form với nhau. Kết quả là bảng sạch có thêm cột điểm, cờ và cột số.
3. **In bảng lọc T2 và số form mỗi đợt** (dòng 40–41). Dùng các cột `in_*` và `dot`. Chỉ để xem.
4. **Ghi `survey_clean`** (dòng 18–21, 43–45; bỏ qua nếu `--tu-excel`). Ghi theo `_id` (có rồi thì thay) và giữ nguyên `data_label` đang có. `survey_form1` không bị đụng.
5. **Xuất file nếu có `--csv` hoặc `--tu-excel`** (dòng 46–54). Ghi ba CSV (main, strict, very_strict), `data_with_flags.xlsx` và `T2_filter_steps.csv` vào `data/processed/`.

### 1.2. Bên trong `clean()` (`cleaning.py`, dòng 60–112)

| # | Bước (dòng) | Làm gì và dùng cột nào | Kết quả |
|---|---|---|---|
| 1 | Bổ sung cột thiếu (61–65) | Sao chép bảng; thiếu cột nào trong `RAW_KEYS` (`thoi_gian, A1–A4, B1–B7, B4_1–B4_7, C1–C6`) thì thêm cột trống. | Bảng luôn có đủ cột |
| 2 | Gán đợt thu (66–67, hàm `gan_dot` 19–28) | Dựa vào ngày ở `thoi_gian` và quy tắc trong `columns.py`. Nếu `nguon = web` thì đợt là `web`. | Cột `dot`: `dot1_rai_rac`, `dot2_16/9`, `dot3_4-5/11`, `dot4_sau_5_11`, `dot5_form_v2`, `web`, `dot_khac` |
| 3 | Điểm sáng tạo (69–72) | Đổi B4 và C1–C5 thành số. Điểm = (tổng C1–C5 − 5) / 20 × 100, chỉ tính khi đủ 5 câu. | `diem_sang_tao` (0–100) |
| 4 | Điểm hành vi (73–76) | Đảo chiều B4_3 và B4_6 (lấy 6 trừ giá trị) vì là câu tiêu cực, rồi lấy trung bình B4. | `diem_hanh_vi` (1–5). Không dùng làm đặc trưng |
| 5 | Chia mức (77–78) | Điểm dưới 60 là `Thap`, từ 60 đến dưới 80 là `Trung_binh`, từ 80 là `Cao`. | `muc` (nhãn đầu ra) |
| 6 | Cờ chất lượng (80–88) | Xét `A4`, B4_1–B4_7, C1–C5. | `dung_ai`, `du_lieu_day_du`, `co_mot_muc_12`, `co_mot_muc_C`, `co_mot_muc_B`, `co_mau_thuan` |
| 7 | Mã hóa câu có thứ tự (91–96) | `B2`, `B5`, `C6`: đổi chữ thành số theo bảng, nhận cả chữ cũ và mới. C6 có chữ lạ thì bằng −1, trống thì để trống. | `B2_so` (1–4), `B5_so` (1–4), `C6_so` (0–2) |
| 8 | Lớp và giới tính (97–99) | `A1` thành số: lớp 6–12, năm đại học 1–5 thành 13–17, chữ lạ thành trống. `A2` thành hai cột 0/1. | `lop_so`, `A2_nu`, `A2_khac` (Nam là cả hai bằng 0) |
| 9 | Câu chọn nhiều (100–102) | `B1, B3, B6, B7`: tìm từ khóa trong chữ trả lời, mỗi phương án một cột 0/1, kèm cột đếm. Cột đếm `B7_so` bị bỏ. | `B1_*`, `B1_so`, `B3_*`, `B3_so`, `B6_*`, `B6_so`, `B7_*` |
| 10 | Ba bản dữ liệu (104–108) | Nền: dùng AI và đủ B4 + C. Sau đó loại dần theo cờ. | `in_chinh`, `in_chat`, `in_rat_chat` |
| 11 | Cấp học (109–111) | Từ `lop_so`: đến 9 là THCS, 10–12 THPT, trên 12 Đại học, trống là "Không rõ". | `cap_hoc` |
| 12 | Tên trường (112, `school_matching.py`) | Chuẩn hóa chữ ở `A3`, suy cấp từ tên, khớp với `content/schools.csv` (khớp chắc, rồi khớp gần đúng cùng cấp). | `truong_*`, `truong_khop`, `truong_do_giong`, `truong_mau_thuan_cap` |

**Bước ngoài `clean()`:** `gan_co_trung_mau()` (dòng 115–125) đánh dấu `trung_mau` cho mọi form có toàn bộ câu trả lời A1–C6 (trừ giờ nộp) giống hệt một form khác.

**Form mới nộp:** `src/sparkmind/ingest.py` (hàm `nhan_form`) gọi `clean()` cho đúng form đó. `trung_mau` chỉ có sau lần chạy `run_cleaning.py` kế tiếp.

---

## 2. Mọi cờ chất lượng

### 2.1. Hướng 1 (`cleaning.py`, `school_matching.py`)

**Không cờ nào xóa dữ liệu.** Một số cờ được dùng để đặt `in_*`, tức loại người khỏi một bản phân tích (vẫn còn trong `survey_clean`).

| Cờ | Điều kiện / ngưỡng | Dòng | Chỉ đánh dấu hay có loại? |
|---|---|---|---|
| `dung_ai` | `A4` bắt đầu bằng "Có" | cleaning.py:81 | **Loại** khỏi cả 3 bản nếu sai (dòng 105) |
| `du_lieu_day_du` | Đủ B4_1–B4_7 và C1–C5 | 82–84 | **Loại** khỏi cả 3 bản nếu sai (105) |
| `co_mot_muc_12` | Cả 12 câu (7 B4 + 5 C) cùng một giá trị | 85 | **Loại** khỏi cả 3 bản (106) |
| `co_mot_muc_C` | 5 câu C cùng một giá trị | 86 | **Loại** khỏi bản 297 và 231 (107) |
| `co_mot_muc_B` | 7 câu B4 cùng một giá trị (số gốc, chưa đảo) | 87 | **Loại** khỏi bản 297 và 231 (107) |
| `co_mau_thuan` | B4_3 ≥ 4 **và** B4_4 ≥ 4 | 88 | **Loại** khỏi bản 231 (108) |
| `trung_mau` | Mọi câu trả lời giống hệt form khác | 115–125 | **Chỉ đánh dấu** |
| `truong_mau_thuan_cap` | Cấp suy từ tên trường khác cấp suy từ lớp | school_matching.py:221–222 | Chỉ đánh dấu |
| `truong_khop` | `khop_gan_dung` khi độ giống ≥ 0.90; `khop_doan` từ 0.60 đến dưới 0.90; dưới 0.60 là `chua_chuan_hoa` | school_matching.py:118–119, 202 | Chỉ là trạng thái, không loại |

### 2.2. Hướng 2 (`flags.py`, ngưỡng ở `config.py` dòng 31–40)

**Tất cả chỉ đánh dấu.** Kết quả chỉ được ghi vào `participants.flags` và `participants.flag_count` bằng `$set` (`flags_store.py` dòng 30 và 61). Không xóa, không từ chối bài, không báo người chơi. Quy tắc ghi ở `flags.py` dòng 3 và `config.py` dòng 29.

| Cờ (`mã:bước`) | Điều kiện / ngưỡng | Dòng trong `flags.py` | Tính vào `flag_count`? |
|---|---|---|---|
| `lam_qua_nhanh:form_b`, `:khoi_c` | Có ít nhất 3 câu đo được và ≥ 60% câu cách câu trước dưới 1000 ms; **hoặc** tổng thời gian form B < 40 giây, khối C < 15 giây | 40–51, 74–75 | Có |
| `lam_qua_nhanh:game1`, `:game2` | Thời gian game < 20 giây | 83–85 | Có |
| `lam_qua_nhanh:game3` | Một tình huống bất kỳ < **30** giây, hoặc cả game < 60 giây | 123–126 | Có |
| `mot_dap_an:form_b`, `:khoi_c` | Trả lời đủ khối và mọi câu cùng một mức | 54–58, 76–77 | Có |
| `bi_gian_doan:form_b`, `:khoi_c` | Một khoảng > 180 giây, hoặc ẩn tab > 120 giây | 61–66, 78–79 | **Không** (tham khảo) |
| `game2_chon_het_hoac_khong:game2` | Chọn tất cả ý hoặc không chọn ý nào | 88–93, 149–150 | **Không** (tham khảo) |
| `copy_ai_goc:game3` | Một bài giữ ≥ 80% từ của câu gốc AI **và** từ mới < 40% | 101–115, 127–128 | Có |

- Ngưỡng được ghi chú trong code là **tạm**.
- Ngoài ra `game_responses.over_time` đánh dấu nộp trễ quá 15 giây so với giới hạn (`game_store.py` dòng 15, 93). Chỉ đánh dấu.
- `ip_hash` được tài liệu ghi là "để gắn cờ", nhưng tôi **không thấy** luật cờ nào dùng nó.

### 2.3. Số người dính cờ hướng 2 (đọc 04/12, nhãn `that`, 47 người)

| Cờ | Số người |
|---|---|
| `lam_qua_nhanh:form_b` / `:khoi_c` | 10 / 10 |
| `lam_qua_nhanh:game1` / `:game2` / `:game3` | 5 / 5 / 4 |
| `mot_dap_an:form_b` / `:khoi_c` | 3 / 6 |
| `bi_gian_doan:form_b` / `:khoi_c` | 1 / 1 |
| `game2_chon_het_hoac_khong` | 1 |
| Người có `flag_count` > 0 | 17 (trong đó 16 đã hoàn thành) |

---

## 3. Quy tắc LOẠI người ra khỏi dữ liệu phân tích

"Loại" ở đây nghĩa là **không nằm trong bản phân tích**. Bản ghi gốc vẫn còn.

### 3.1. Hướng 1

| Quy tắc | Loại khỏi bản | Số người bị loại ở bước đó | Vì sao |
|---|---|---|---|
| Không dùng AI hiện tại (`A4` không bắt đầu "Có") | 361, 297, 231 | 28 (23 "đã từng dùng, nay không dùng" + 5 "chưa bao giờ") | Đề tài dự đoán từ hành vi dùng LLM |
| Thiếu B4 hoặc C | 361, 297, 231 | 0 thêm (trong nhóm đang dùng AI) | Không tính được điểm và đặc trưng chính |
| Cùng một mức cho cả 12 câu | 361, 297, 231 | 71 | Dấu hiệu trả lời cho xong; B4 có câu đảo chiều nên chọn một mức khó hợp lý |
| Cùng một mức cho cả khối C **hoặc** cả khối B4 | 297, 231 | 64 | Tiêu chí chất lượng định trước: loại người trả lời một chiều (`docs/decisions.md`, chốt 20/11) |
| Mâu thuẫn B4_3 ≥ 4 và B4_4 ≥ 4 | 231 | 66 | "Dùng ngay không kiểm tra" đi cùng "thường phản biện, chỉnh sửa" được coi là mâu thuẫn |

Chi tiết bước 64 người: 54 chỉ một mức ở C, 14 chỉ một mức ở B, trong đó 4 người cả hai (54 + 14 − 4 = 64).

### 3.2. Hướng 2

- **Chưa có quy tắc loại nào trong code** cho dữ liệu mô hình hướng 2. Chỉ có cờ. Có áp luật 361/297/231 cho hướng 2 hay không: **không rõ**.
- **Mẫu cho người chấm** chỉ nhận người có ít nhất 1 ý game 1 hợp lệ và đủ hai ô game 3 (`rating_sample.py` dòng 75–78). Ý game 1 bị loại nếu: rỗng, chỉ là tên đồ vật, dưới 2 từ, hoặc trùng (`score_game1.py`).
- **AI chấm** chỉ nhận người đồng ý consent v2 trở lên (`consent.py`, `scripts/ai_score.py`).

### 3.3. Khác với "loại khỏi phân tích"

| Loại việc | Ví dụ |
|---|---|
| Từ chối ngay lúc nộp (không lưu) | Thiếu câu bắt buộc, mã lựa chọn lạ, không đồng ý, lớp 6–12 thiếu ô người lớn, bot điền trường ẩn, gửi quá nhiều, bài quá lớn |
| Xóa thật | Chỉ dữ liệu nhãn `thu` / `pilot` (`du_lieu_thu.py`), hoặc admin xóa tay từng bản ghi. Không bao giờ xóa được `survey_form1` qua web |

---

## 4. Luồng mẫu từ dữ liệu thô đến dữ liệu phân tích

### 4.1. Hướng 1 (tính lại hôm nay, khớp giữa Excel và Atlas)

| Bước | Còn lại | Giảm | Lý do | Tạo bởi |
|---|---|---|---|---|
| Phản hồi gốc | **460** | – | Toàn bộ `survey_form1` (cả 460 là `excel_import`) | `import_excel.py` |
| Giữ người đang dùng AI, đủ dữ liệu | 432 | 28 | Không còn dùng hoặc chưa dùng | cleaning.py:81–84, 105 |
| Bản rộng (khóa `chinh`) | **361** | 71 | Một mức cho cả 12 câu | cleaning.py:106 |
| Bản chặt, **bản chính của báo cáo** (khóa `chat`) | **297** | 64 | Một mức cho cả C hoặc cả B4 | cleaning.py:107 |
| Bản rất chặt (khóa `rat_chat`) | **231** | 66 | Mâu thuẫn B4_3 và B4_4 | cleaning.py:108 |

**Cảnh báo tên gọi:** khóa `chinh` **không** phải bản chính. Bản chính của báo cáo là `chat` = 297 (`config.BAN_CHINH`).

Theo đợt thu:

| Đợt | 460 | 361 | 297 | 231 |
|---|---|---|---|---|
| `dot1_rai_rac` | 41 | 33 | 31 | 22 |
| `dot2_16/9` | 257 | 208 | 173 | 135 |
| `dot3_4-5/11` | 162 | 120 | 93 | 74 |

Phân bố mức:

| Bản | Thấp | Trung bình | Cao |
|---|---|---|---|
| 361 | 119 | 150 | 92 |
| 297 | 103 | 119 | 75 |
| 231 | 97 | 98 | 36 |

- `survey_clean` trên Atlas có 461 bản ghi: 460 nhãn `that` và 1 bài thử web nhãn `thu`.
- `trung_mau`: 2 form (đều thuộc dot3), đều đã nằm ngoài ba bản do cờ khác.
- Mô hình đang chạy trên web được huấn luyện trên bản 297, đọc từ Excel (`scripts/train_b4.py`).

### 4.2. Hướng 2 hiện tại (đọc Atlas ngày 04/12, đang thu, số còn thay đổi)

| Bước | Còn lại (nhãn `that`) | Giảm | Lý do |
|---|---|---|---|
| Mã tham gia đã tạo | 316 | – | Thêm 2 mã nhãn `thu` không tính |
| Mã đã dùng = người tham gia | 47 | 269 | Mã chưa dùng |
| Đã nộp form B và C1–C5 | 47 | 0 | |
| Hoàn thành cả 3 game | 46 | 1 | Chưa làm xong |
| Đã dùng AI (A4 = 1 hoặc 2) trong số đã hoàn thành | 45 | 1 | A4 = 3 |
| *Giả định* nếu áp luật bản 361 | 42 | 3 | Một mức cả 12 câu |
| *Giả định* nếu áp luật bản 297 | 39 | 3 | Một mức ở C hoặc B4 |
| *Giả định* nếu áp luật bản 231 | 33 | 6 | Mâu thuẫn |

Ba dòng *giả định* do tôi tự đếm để tham khảo. Code dự án **chưa** làm việc này; không đưa vào báo cáo khi chưa có script tái lập.

Thành phần 47 người:

| Nhóm | Số người | Ngày bắt đầu (theo giờ lưu trong DB) | Consent |
|---|---|---|---|
| Pilot (thuê), đã đổi nhãn `pilot` thành `that` ngày 01/12 | 10 | 25–28/11 | v1 |
| Tình nguyện | 21 | 02/12 | v1 |
| Tình nguyện | 16 | 03/12 | v2 |

(31 người v1 gồm 30 đã hoàn thành và 1 chưa.) Đợt chấm thử có 38 mục (nhãn `pilot`). Chưa có mẫu chấm thật.

---

## 5. Cột bị cấm đưa vào mô hình

Mô hình dùng hai lớp chặn (`modeling.py` dòng 36–68): **danh sách trắng** `DAC_TRUNG` (35 đặc trưng) và **danh sách cấm**. Hàm `kiem_tra_cot_cam` báo lỗi nếu lọt.

| Nhóm cột cấm | Vì sao |
|---|---|
| `C1`–`C5`, `diem_sang_tao`, `muc` | Chính là đáp án hoặc dùng để tính đáp án (rò rỉ trực tiếp) |
| `C6`, `C6_so` | Thuộc khối sáng tạo, không phải hành vi dùng LLM. Chỉ dùng trong phân tích bổ sung |
| `dot`, `nguon`, `thoi_gian`, `batch` | Phản ánh cách và lúc thu; mô hình có thể "học vẹt" theo đợt |
| `id`, `_id`, cột bắt đầu `truong`, `ten_truong` | Định danh; tên trường dễ làm mô hình nhớ nhóm người và lộ thông tin |
| Bắt đầu bằng `in_`, `co_` | Cờ lọc, nhiều cờ tính từ C nên rò rỉ |
| `flags`, `flag_count`, bắt đầu `flag`, `lam_qua_nhanh`, `mot_dap_an`, `bi_gian_doan`, `game2_chon_het_hoac_khong`, `copy_ai_goc`, `trung_mau` | Chỉ để xét chất lượng; chủ yếu chỉ có ở một hướng |
| `thoi_gian_cau`, `khoang_ms`, `sua_cuoi_ms`, `an_tab_ms`, `tong_ms`, `ty_le_cau_nhanh`, `duration_sec`, `thoi_gian_lam_bai`, bắt đầu `thoi_gian`, `khoang_`, `ty_le_cau` | Đo cách làm bài, không phải đặc điểm cần nghiên cứu; nhiễu |
| `so_tu`, `so_lan_dan`, `so_lan_roi_tab`, `thoi_gian_lam`, `tinh_huong_id`, `noi_dung`, `nop_luc`, `paste_count`, `tab_leave_count`, `answer_length`, bắt đầu `so_tu`, `so_lan_` | Hành vi và nội dung khi chơi game, chỉ có ở hướng 2 |

Các cột như `email`, `ip_hash`, `diem_hanh_vi`, `data_label` không nằm trong danh sách cấm nhưng cũng không vào được vì không có trong danh sách trắng.

**35 đặc trưng được dùng:** `lop_so`, `A2_nu`, `A2_khac`, `cap_hoc`, `B2_so`, `B5_so`, `B4_1`–`B4_7`, 4 cột B1 + `B1_so`, 7 cột B3 + `B3_so`, 4 cột B6 + `B6_so`, 4 cột B7. (`cap_hoc` tách thành 3 cột 0/1 khi huấn luyện.) Mô hình phục vụ trên web chỉ dùng **7 câu B4**.

---

## 6. Cách ẩn danh (không in giá trị thật)

| Dữ liệu | Xử lý | Ghi chú |
|---|---|---|
| Email hướng 1 | **Không đưa vào MongoDB** | File Excel gốc **có** cột email; `doc_excel` chỉ giữ `RAW_KEYS` nên bị bỏ. File Excel trên máy vẫn còn email (`data/raw/`, đã gitignore) |
| Câu trả lời hướng 1 | Lưu trong `survey_form1`, `survey_clean` | Gồm tên trường A3 dạng chữ tự do |
| Mã form hướng 1 (`_id`) | 20 ký tự đầu của SHA-1 nội dung form | Mục đích là chống trùng, không phải ẩn danh |
| Email hướng 2 | **Lưu dạng rõ** trong `participants` (chữ thường, bỏ khoảng trắng) | Web quản trị che bớt, không xuất vào CSV |
| IP hướng 2 | Không lưu IP thô; lưu `ip_hash` = HMAC-SHA256 với khóa bí mật | Cùng IP cho cùng mã, không dò ngược được nếu khóa không lộ |
| IP hướng 1 web | Chỉ băm trong bộ nhớ để giới hạn tốc độ, không lưu | |
| `user_agent`, tên trường, lớp, giới (hướng 2) | Lưu (user_agent cắt 300 ký tự) | Không hiện `user_agent` ra giao diện |
| `session_token` | Lưu trong `participants` | Không xuất, không hiện |
| Số điện thoại, họ tên | Không thu | Người chơi vẫn có thể tự gõ vào ô tự do |
| Bài gửi cho người chấm | Chỉ mã mục và mã bài; `participant_id` chỉ quản trị thấy | |
| Bài gửi cho AI | Chỉ các trường nội dung trong danh sách trắng; email và số điện thoại bị che bằng mẫu nhận dạng | Không che được tên người hay tên trường gõ trong bài |
| Mật khẩu quản trị | Băm scrypt | |
| Phiên quản trị | Lưu SHA-256 của token | |
| Bộ đếm đăng nhập sai | SHA-256 của "username\|IP", **không có khóa bí mật** | Yếu hơn HMAC; bản ghi tự hết hạn |
| Chuỗi kết nối, khóa API | Chỉ ở `.env` | |
| Bản sao lưu `backups/` | Có email và băm mật khẩu | Đã gitignore, cần giữ kín |

**Khi viết báo cáo:** đây là **giả danh** (pseudonymization), chưa phải ẩn danh hoàn toàn, vì dữ liệu hướng 2 vẫn nối được với email qua `participant_id`. Bộ dữ liệu công bố (nếu có) chỉ gồm người consent v2, và **chưa có script xuất**.

---

## 7. Form cũ so với form mới

### 7.1. B1, B3, B6, B7 có đổi định dạng trả lời không?

| Câu | Dữ liệu cũ thực tế (nhóm dùng AI): số phương án khớp mỗi người | Form mới (`form_b.json`) | Kết luận |
|---|---|---|---|
| B1 | 1: 193, 2: 173, 3: 50, 4: 15, 0: 1 | `chon_nhieu` | Vẫn chọn nhiều |
| B3 | Từ 1 đến 7 phương án | `chon_nhieu` | Vẫn chọn nhiều |
| B6 | Từ 1 đến 4 phương án (431 người) | `chon_nhieu` | Vẫn chọn nhiều |
| B7 | 430/430 đúng 1 phương án | `chon_mot` | Vẫn chọn một |

- Cấu hình form Google cũ không có trong repo; kết luận trên suy ra từ dữ liệu. `form_changes_log.md` không ghi đổi định dạng nào ở bốn câu này.
- **Nhưng câu hỏi B1 đổi nghĩa:** "Bạn thường dùng công cụ AI nào **nhất**?" thành "Bạn thường sử dụng **những** công cụ AI nào?". Người trả lời có thể chọn số lượng khác đi, ảnh hưởng `B1_so`.
- Code xử lý B7 bằng cùng hàm câu chọn nhiều, ra 4 cột 0/1 và bỏ cột đếm. Với câu chọn một, cách này đúng.

### 7.2. Nhãn lựa chọn đổi chữ có ánh xạ đúng không?

Tôi đã chạy thử **từng lựa chọn của form mới** qua `clean()`, và kiểm tra dữ liệu cũ.

| Câu | Form mới | Dữ liệu cũ | Điểm cần chú ý |
|---|---|---|---|
| A1 | Đúng: lớp 6–12 → 6–12; năm nhất đến tư → 13–16; "năm 5 trở lên / Khác" → 17 | Đúng, không ai bị trống | **Không tương đương:** "Khác" cũ → trống ("Không rõ"), còn "năm 5 trở lên / Khác" mới → 17, Đại học. Người chọn "Khác" thật sẽ bị xếp sai. Dữ liệu cũ không có ai chọn "Khác" |
| B3 | Đúng cả 7 phương án | Đúng; phần không khớp là chữ "Mục khác" | "Mục khác" không được đếm vào `B3_so` |
| B5 | Đúng, 1–4 | Đúng | |
| B6 | Đúng cả 4 phương án | Đúng | |
| B7 | Đúng cả 4 phương án | Đúng; 2 người dùng AI để trống | |
| B2, C6 (kiểm thêm) | Đúng | Đúng | |

Hạn chế của cách tìm từ khóa: nếu chữ tự do ở "Mục khác" chứa từ khóa (ví dụ tên một công cụ), nó sẽ được tính là đã chọn phương án đó. Phân biệt chữ hoa và chữ thường.

Dữ liệu cũ có vài ô B1/B3/B6 kết thúc bằng dấu phẩy (7 / 8 / 2 ô). Không ảnh hưởng việc tìm từ khóa.

### 7.3. Ghép mã cũ và mã mới

| Form cũ | Form mới | Khóa nội bộ | Xử lý ở đâu |
|---|---|---|---|
| Lưới `C`, dòng C1–C5 | Lưới `C1`, dòng C1.1–C1.5 | `C1`–`C5` | `columns.ten_ngan` (nhận `[C1.x` trước, rồi `[Cx`); `khoaTuNhanDong` trong Apps Script |
| Câu `C6` | Câu `C2` | `C6` | `ten_ngan`: tiêu đề "C2." hoặc "C6." → `C6`; Apps Script cũng đổi `C2` → `C6` |

- Logic ghép **đúng theo code**, và dữ liệu cũ đọc ra đủ C1–C6.
- **Chưa kiểm chứng trên dữ liệu thật của form mới:** `survey_form1` hiện không có bản ghi nào `nguon = google_form`. Chỉ có kiểm thử tự động và phép chạy thử của tôi.
- Apps Script phải được dán bản mới vào Google Form. Đã dán hay chưa: **không rõ**.
- Trong `form_b.json`, khóa `C2` là phát biểu sáng tạo thứ hai (nhãn hiển thị C1.2), còn nhãn hiển thị "C2." là khóa `C6`. Rất dễ nhầm.

### 7.4. Đặc trưng có thể không cùng dạng giữa hướng 1 và hướng 2

Hướng 1 (kể cả web) lưu **chữ**. Hướng 2 lưu **mã số dạng chuỗi** (ví dụ chọn nhiều là `"1,3"`). `cleaning.py` chỉ hiểu chữ, và tôi **không thấy code nào** đổi dữ liệu hướng 2 thành 35 đặc trưng. Nếu viết bộ đổi, chú ý:

| Đặc trưng | Hướng 1 sau làm sạch | Mã hướng 2 | Rủi ro nếu dùng thẳng mã |
|---|---|---|---|
| `lop_so` | 6–17 | `grade` 1–12 | Lệch 5 đơn vị |
| `A2_nu`, `A2_khac` | 0/1 | `gender` 1 Nam, 2 Nữ, 3 Khác | Phải tách cột |
| `cap_hoc` | Chữ | Suy từ `grade` | Phải suy lại |
| `B2_so` | 4 = hầu như mỗi ngày | 1 = hầu như mỗi ngày | **Ngược chiều** |
| `B5_so` | 1–4 | 1–4 | Cùng chiều |
| `B4_1`–`B4_7` | Số 1–5 | Số 1–5 | Cùng dạng |
| `B1_*`, `B3_*`, `B6_*` | 0/1 từ chữ | Danh sách mã; "Mục khác" lưu riêng | Phải tách mã; không tính mã "Mục khác" vào cột đếm |
| `B7_*` | 0/1 theo chữ | Một mã: 1 sao chép, 2 viết lại, 3 đối chiếu, 4 tiếp tục | Thứ tự mã khác thứ tự cột |
| `C6_so` (phụ) | 2 = có giải/sản phẩm | `c6` 1 = có giải/sản phẩm, 3 = chưa | **Ngược chiều** |
| `dung_ai` | Chữ bắt đầu "Có" | `a4` 1 hoặc 2 | Phải ánh xạ |

Ngoài định dạng, còn khác về **đo lường**: toàn bộ 460 form hướng 1 dùng câu chữ cũ, hướng 2 dùng chữ mới (ví dụ B4.3 "chấp nhận luôn" thành "sử dụng ngay"), khác cả nguồn người tham gia và môi trường làm bài. Hai bộ có đo như nhau hay không: **không rõ**, cần so phân bố trước khi gộp.

Phần dự đoán trên web hướng 2 chỉ dùng B4 nên không bị lỗi ánh xạ ở bảng trên.

---

## 8. Điều chưa rõ hoặc dễ gây hiểu nhầm khi viết báo cáo

### Cần quyết hoặc kiểm tra sớm

1. **21 người bắt đầu ngày 02/12**, trước ngày mở thu 3/12, đang mang nhãn `that`, consent v1. Là dữ liệu thật hay thử: **không rõ**. Cần Trang xác nhận.
2. **AI chỉ chấm được người consent v2:** hiện 16 trong 46 người hoàn thành. Kế hoạch cũ ghi "chấm toàn bộ bài game 3". Báo cáo phải nêu số thật.
3. **Pilot đã gộp vào `that`** nên có thể lọt vào mẫu chấm thật, trong khi pilot là bộ dùng để chỉnh prompt AI. Nguy cơ kết quả so AI với người đẹp hơn thực tế. Cũng phải ghi việc văn bản đồng ý đã đổi sau khi pilot làm.
4. **Google Form từ 20/11:** Atlas không có bản ghi `google_form` nào. Không có người nộp, hay đường tự động chưa chạy: **không rõ**. 460 vẫn là số cũ.
5. **Nguy cơ trùng khi nhập lại Excel:** mã form tính cả giờ nộp; 459/460 dấu thời gian trong Excel có phần lẻ giây, còn Apps Script gửi tới giây. Cùng một form đi hai đường có thể ra hai `_id`, trái với ghi chú "không bị trùng". `trung_mau` chỉ đánh dấu.
6. **Web hướng 1 chưa trả kết quả cho người làm:** `decisions.md` mô tả "nhận mức, điểm, 3 yếu tố, lời khuyên", nhưng `/api/huong1/submit` chỉ trả `ok`.

### Cách diễn đạt khoa học

7. Luôn viết "năng lực sáng tạo **tự nhận thức**", không viết "đo năng lực sáng tạo".
8. Bản 297 lọc dựa trên độ biến thiên của chính **C (đầu ra)** và B4 (đầu vào). Lọc có thể đổi phân bố và kết quả; vì vậy phải báo cáo đủ 361, 297, 231 ở các bảng riêng.
9. Bản 231 lọc bằng B4_3 và B4_4, đều là đặc trưng mô hình: chỉ để đối chiếu.
10. "Mâu thuẫn" B4_3/B4_4 là một giả định: một người có thể vừa có lúc dùng ngay, vừa có lúc phản biện. Cờ này dính 137/432 người dùng AI.
11. `decisions.md` (mục cờ chống gian lận) viết hướng 1 kiểm soát chất lượng bằng bộ lọc B4_3/B4_4 "(bản `chat`, `rat_chat`)". Theo code, **chỉ `rat_chat`** dùng B4_3/B4_4.
12. Người "đã từng dùng AI" (23) có trả lời phần B nhưng bị loại. Kết luận chỉ áp dụng cho người **đang dùng**.
13. Dữ liệu chủ yếu từ hai đợt đông (dot2, dot3); nhóm tự nhiên chỉ 31 người trong bản 297. Không suy rộng.
14. B4 và C cùng là tự khai trong một bảng hỏi: một phần tương quan có thể do kiểu trả lời chung. B4_3, B4_6 tiêu cực vẫn tương quan dương với điểm.
15. Tên trường: 130/460 là `khop_doan` (đoán gần đúng). Chỉ thống kê theo cấp học.

### Tài liệu lệch code

| Chỗ lệch | Tài liệu / chú thích | Code đang chạy |
|---|---|---|
| Ngưỡng thời gian mỗi tình huống game 3 | `decisions.md`: 20 giây | `config.py`: **30 giây** |
| `thoi_gian_lam` game 3 | `decisions.md`: máy chủ tính | `erd.dbml`, `flags.py`: trình duyệt đo |
| `du_doan()` khi thiếu câu | Chú thích: dùng trung vị | Để trống (NaN) cho XGBoost tự xử lý |
| Tên bảng và cột | `erd.dbml`: `survey_raw`, `in_main`, `flag_straightline_12`... | MongoDB: `survey_form1`, `in_chinh`, `co_mot_muc_12`... |
| README | Nhắc notebook 05; "server... còn lại làm từ 21/11" | Repo có notebook 01–04; server đã có nhiều chức năng |

### Số liệu và tái lập

16. Số mục 4.1 tái lập được bằng `python scripts/run_cleaning.py --tu-excel` (lệnh này **ghi file** vào `data/processed/`) hoặc notebook 01.
17. Số hướng 2 (mục 2.3, 4.2) và các phép đếm ở mục 3, 7 là đếm một lần bằng script tạm, **chưa có lệnh trong repo**. Muốn trích vào báo cáo thì cần thêm script, và đóng băng dữ liệu (kế hoạch sáng 23/12).
18. Nhập thiếu B ở hướng 1 (ví dụ B7 trống) được điền trung vị trong mô hình, không bị loại.
19. Số dot4, dot5: chưa có dữ liệu.
