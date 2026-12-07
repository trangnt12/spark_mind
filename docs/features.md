# Danh sách 35 đặc trưng của mô hình (cho mục 2.2.2)

Nguồn sự thật (chỉ đọc, không sửa):
- Danh sách trắng: `src/sparkmind/modeling.py:38-42` (hằng `DAC_TRUNG`); cột cấm: `modeling.py:45-54`, hàm `kiem_tra_cot_cam` (dòng 57).
- Mã hóa: hàm `clean` ở `src/sparkmind/cleaning.py:60` (mã hóa ở dòng 91-102, câu chọn nhiều ở hàm `_nhieu` dòng 49-57).
- Bảng quy đổi chữ → số và từ khóa các lựa chọn: `src/sparkmind/columns.py` (`ORD2` dòng 13, `ORD5` dòng 15, `B1_KW`…`B7_KW` dòng 19-27, `NEG` dòng 6).
- Câu hỏi gốc: `content/form_b.json` (dùng chung cho hướng 1 web và form B hướng 2).
- Điền thiếu, one-hot: trong pipeline `modeling.py:84-91`.

Ghi chú chung: `cap_hoc` là cột chữ (THCS / THPT / Đại học / Không rõ), được one-hot trong pipeline nên mô hình thực sự nhận nhiều hơn 35 cột số, nhưng danh sách trắng đếm là 35 biến.

## Bảng đặc trưng

| Tên cột | Câu hỏi gốc | Cách mã hóa | Miền giá trị | Ghi chú |
|---|---|---|---|---|
| `lop_so` | A1. Hiện tại, bạn đang học lớp mấy hoặc là sinh viên năm thứ mấy? | Thứ bậc: Lớp 6…12 → 6…12; Sinh viên năm nhất/hai/ba/tư → 13/14/15/16; "Sinh viên năm 5 trở lên / Khác" → 17 | 6–17 (số) | `cleaning._lop` (dòng 34-46). Không khớp mẫu nào → NaN |
| `A2_nu` | A2. Giới tính của bạn là gì? | Kiểu khác: nhị phân 0/1 từ câu chọn một (`A2 == "Nữ"`) | 0, 1 | Dòng 98. A2 trống vẫn ra 0 (không NaN) |
| `A2_khac` | A2. Giới tính của bạn là gì? | Kiểu khác: nhị phân 0/1 từ câu chọn một (`A2 == "Khác"`) | 0, 1 | Dòng 99. Nam = cả hai cột bằng 0 |
| `cap_hoc` | A1 (suy ra từ `lop_so`) | Kiểu khác: nhóm chữ từ lớp (≤9 THCS; ≤12 THPT; >12 Đại học; còn lại "Không rõ"), one-hot trong pipeline | THCS, THPT, Đại học, Không rõ | `cleaning.py:110-111`; `COT_PHAN_LOAI` ở `modeling.py:37`. Sinh viên năm 5/Khác (17) rơi vào Đại học |
| `B2_so` | B2. Bạn sử dụng AI với tần suất như thế nào? | Thứ bậc: Rất hiếm khi=1; Vài lần mỗi tháng=2; Vài lần mỗi tuần=3; Hầu như mỗi ngày=4 | 1–4 | `ORD2` (`columns.py:13`), dùng ở `cleaning.py:91`. Nhận cả chữ phiếu cũ ("Vài lần/tháng") |
| `B5_so` | B5. Trung bình, mỗi lần sử dụng AI, bạn thường dành bao nhiêu thời gian? | Thứ bậc: Dưới 5 phút=1; Từ 5 đến 15 phút=2; Từ 15 đến 30 phút=3; Trên 30 phút=4 | 1–4 | `ORD5` (`columns.py:15`), `cleaning.py:92` |
| `B4_1` | B4.1 Tôi thường điều chỉnh câu hỏi (prompt) nhiều lần để nhận được câu trả lời tốt hơn. | Thang 1–5 giữ nguyên | 1–5 | Ép số ở `cleaning.py:70-71` |
| `B4_2` | B4.2 Tôi thường hỏi AI "tại sao" hoặc yêu cầu giải thích chi tiết hơn… | Thang 1–5 giữ nguyên | 1–5 | |
| `B4_3` | B4.3 Tôi thường sử dụng ngay câu trả lời của AI mà không kiểm tra lại. | Thang 1–5 giữ nguyên (KHÔNG đảo) | 1–5 | Đánh dấu `dao_chieu` trong form, nhưng chỉ đảo khi tính `diem_hanh_vi` (không phải đặc trưng) |
| `B4_4` | B4.4 Tôi thường phản biện, chỉnh sửa hoặc kết hợp câu trả lời của AI với ý kiến riêng… | Thang 1–5 giữ nguyên | 1–5 | |
| `B4_5` | B4.5 Nếu không có AI, tôi vẫn có thể hoàn thành bài tập/công việc tốt như bình thường. | Thang 1–5 giữ nguyên | 1–5 | |
| `B4_6` | B4.6 Tôi cảm thấy mình phụ thuộc vào AI khi cần suy nghĩ hoặc giải quyết vấn đề. | Thang 1–5 giữ nguyên (KHÔNG đảo) | 1–5 | Như B4_3 |
| `B4_7` | B4.7 Tôi thường sử dụng AI để tìm kiếm những ý tưởng mới lạ, thay vì chỉ tìm đáp án đúng. | Thang 1–5 giữ nguyên | 1–5 | |
| `B1_chatgpt` | B1. Bạn thường sử dụng những công cụ AI nào? | Nhị phân 0/1 cho từng lựa chọn (chứa "ChatGPT") | 0, 1 (NaN nếu B1 trống) | `_nhieu`, `cleaning.py:55` |
| `B1_gemini` | B1 | Nhị phân 0/1 (chứa "Gemini") | 0, 1 | |
| `B1_copilot` | B1 | Nhị phân 0/1 (chứa "Copilot") | 0, 1 | |
| `B1_claude` | B1 | Nhị phân 0/1 (chứa "Claude") | 0, 1 | |
| `B1_so` | B1 | Đặc trưng tổng hợp: `B1_so = B1_chatgpt + B1_gemini + B1_copilot + B1_claude` | 0–4 | `cleaning.py:57` (`min_count=1`: B1 trống → NaN). Không có cột riêng cho "Mục khác", nhưng chữ gõ ở đó vẫn được quét từ khóa (khớp chuỗi con, phân biệt hoa thường): gõ "Claude" thì `B1_claude` = 1 và `B1_so` có đếm; gõ công cụ khác thì không đếm (test: `tests/test_features_muc_khac.py`) |
| `B3_bai_tap` | B3. Bạn thường sử dụng AI vào những mục đích nào? | Nhị phân 0/1 (chứa "Giải bài tập") | 0, 1 | |
| `B3_khai_niem` | B3 | Nhị phân 0/1 (chứa "Giải thích … khái niệm") | 0, 1 | |
| `B3_viet_luan` | B3 | Nhị phân 0/1 (chứa "Viết luận" / "Viết bài luận") | 0, 1 | |
| `B3_tom_tat` | B3 | Nhị phân 0/1 (chứa "Tóm tắt") | 0, 1 | |
| `B3_brainstorm` | B3 | Nhị phân 0/1 (chứa "Brainstorm" / "Lên ý tưởng") | 0, 1 | |
| `B3_dich` | B3 | Nhị phân 0/1 (chứa "Dịch thuật") | 0, 1 | |
| `B3_giai_tri` | B3 | Nhị phân 0/1 (chứa "Trò chuyện") | 0, 1 | |
| `B3_so` | B3 | Đặc trưng tổng hợp: tổng 7 cột `B3_*` ở trên | 0–7 | Không có cột riêng cho "Mục khác"; chữ gõ ở đó vẫn được quét từ khóa (khớp chuỗi con, phân biệt hoa thường) nên chỉ được đếm nếu trùng từ khóa |
| `B6_ngan` | B6. Bạn thường đặt câu hỏi (prompt) cho AI theo những cách nào? | Nhị phân 0/1 (chứa "Gõ ngắn gọn" / "Nhập câu hỏi") | 0, 1 | |
| `B6_ngu_canh` | B6 | Nhị phân 0/1 (chứa "ngữ cảnh/vai trò" / "ngữ cảnh hoặc vai trò") | 0, 1 | |
| `B6_dinh_dang` | B6 | Nhị phân 0/1 (chứa "yêu cầu về định dạng") | 0, 1 | |
| `B6_vi_du` | B6 | Nhị phân 0/1 (chứa "ví dụ mẫu") | 0, 1 | |
| `B6_so` | B6 | Đặc trưng tổng hợp: tổng 4 cột `B6_*` ở trên | 0–4 | Không có cột riêng cho "Mục khác"; chữ gõ ở đó vẫn được quét từ khóa (khớp chuỗi con, phân biệt hoa thường) nên chỉ được đếm nếu trùng từ khóa |
| `B7_viet_lai` | B7. Sau khi nhận được câu trả lời từ AI, bạn thường làm gì nhất? | Kiểu khác: nhị phân 0/1 cho từng phương án của câu CHỌN MỘT (chứa "Đọc lướt") | 0, 1 | Cùng hàm `_nhieu` với B1/B3/B6, nên thực chất là one-hot; mỗi người đúng một cột bằng 1 |
| `B7_doi_chieu` | B7 | Như trên (chứa "So sánh" / "Đối chiếu") | 0, 1 | |
| `B7_tiep_tuc` | B7 | Như trên (chứa "Tiếp tục gõ" / "Tiếp tục nhập") | 0, 1 | |
| `B7_sao_chep` | B7 | Như trên (chứa "Sao chép") | 0, 1 | `B7_so` bị bỏ (`cleaning.py:102`) vì luôn bằng 1 |

## Đếm theo câu hỏi

| Câu | Số đặc trưng | Cột |
|---|---|---|
| A1 | 2 | `lop_so`, `cap_hoc` |
| A2 | 2 | `A2_nu`, `A2_khac` |
| A3, A4, C1–C5, C6 | 0 | không vào mô hình |
| B1 | 5 | 4 nhị phân + `B1_so` |
| B2 | 1 | `B2_so` |
| B3 | 8 | 7 nhị phân + `B3_so` |
| B4 | 7 | `B4_1`…`B4_7` |
| B5 | 1 | `B5_so` |
| B6 | 5 | 4 nhị phân + `B6_so` |
| B7 | 4 | 4 cột 0/1 |
| **Tổng** | **35** | (phần B: 31; phần A: 4) |

## Đếm theo kiểu mã hóa

| Kiểu mã hóa | Số đặc trưng | Cột |
|---|---|---|
| Nhị phân 0/1 cho từng lựa chọn của câu chọn nhiều | 15 | B1 (4), B3 (7), B6 (4) |
| Thứ bậc (bảng quy đổi) | 3 | `lop_so`, `B2_so`, `B5_so` |
| Thang 1–5 giữ nguyên | 7 | `B4_1`…`B4_7` |
| Đảo chiều | 0 | (không đặc trưng nào; đảo chỉ ở `diem_hanh_vi`) |
| Đặc trưng tổng hợp (tổng các cột 0/1) | 3 | `B1_so`, `B3_so`, `B6_so` |
| Kiểu khác | 7 | `A2_nu`, `A2_khac` (nhị phân từ câu chọn một); `B7_*` ×4 (one-hot câu chọn một); `cap_hoc` (nhóm chữ, one-hot trong pipeline) |
| **Tổng** | **35** | 15 + 3 + 7 + 0 + 3 + 7 = 35 |
