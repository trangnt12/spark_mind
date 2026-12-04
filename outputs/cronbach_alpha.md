# Độ tin cậy nội tại của thang tự đánh giá tư duy sáng tạo (C1–C5)

Tái lập: `python scripts/cronbach_alpha.py`. Chỉ lấy người trả lời đủ 5 câu (không điền thế).
Khoảng tin cậy 95%: bootstrap phân vị, 5000 lần, hạt ngẫu nhiên 42.
Hướng 2, số bản ghi bị loại vì là dữ liệu thử: không có.

## Cách đọc

1. Alpha đo 5 câu C1–C5 (năng lực sáng tạo TỰ NHẬN THỨC) có trả lời "đi cùng nhau" không; nó không cho biết thang có đo đúng điều cần đo.
2. Quy ước thường dùng: từ 0.7 là chấp nhận được, từ 0.8 là tốt, dưới 0.6 là yếu; khoảng tin cậy càng rộng thì càng ít chắc chắn.
3. Item-total hiệu chỉnh dưới khoảng 0.3 là câu ít ăn khớp; alpha khi bỏ câu CAO hơn alpha chung nghĩa là câu đó kéo alpha xuống.
4. Câu kéo alpha xuống (bỏ đi thì alpha tăng): h1_day_du: không câu nào (item-total thấp nhất: C4); h1_chinh: không câu nào (item-total thấp nhất: C4); h1_chat: không câu nào (item-total thấp nhất: C4); h1_rat_chat: không câu nào (item-total thấp nhất: C4); h2_that: C5 (item-total thấp nhất: C5).
5. Bản chính và rất chặt đã loại người chọn một mức cho cả khối C (kiểu trả lời làm alpha cao giả), nên alpha thấp hơn bản rộng một phần do cách lọc.

## Hướng 1 đầy đủ: mọi phản hồi trong file Excel gốc, chưa lọc

Tổng 460 bản ghi; dùng n = 460 người trả lời đủ 5 câu; bỏ 0 người thiếu câu.

- Cronbach's alpha = **0.859** (KTC 95%: 0.830 đến 0.882)
- Omega McDonald (một nhân tố) = 0.859

| Câu | Trung bình | Độ lệch chuẩn | Item-total hiệu chỉnh | Alpha khi bỏ câu |
|---|---|---|---|---|
| C1 | 3.65 | 1.06 | 0.688 | 0.826 |
| C2 | 3.45 | 1.08 | 0.688 | 0.826 |
| C3 | 3.75 | 1.05 | 0.680 | 0.828 |
| C4 | 3.54 | 1.10 | 0.638 | 0.839 |
| C5 | 3.74 | 1.04 | 0.680 | 0.828 |

## Bản rộng (khóa chinh): người dùng AI, đủ dữ liệu, bỏ form chọn một mức cho cả 12 câu

Tổng 361 bản ghi; dùng n = 361 người trả lời đủ 5 câu; bỏ 0 người thiếu câu.

- Cronbach's alpha = **0.814** (KTC 95%: 0.772 đến 0.846)
- Omega McDonald (một nhân tố) = 0.814

| Câu | Trung bình | Độ lệch chuẩn | Item-total hiệu chỉnh | Alpha khi bỏ câu |
|---|---|---|---|---|
| C1 | 3.60 | 1.05 | 0.616 | 0.773 |
| C2 | 3.37 | 1.03 | 0.623 | 0.771 |
| C3 | 3.72 | 1.05 | 0.613 | 0.774 |
| C4 | 3.46 | 1.10 | 0.555 | 0.792 |
| C5 | 3.71 | 1.04 | 0.606 | 0.776 |

## Bản chính của báo cáo (khóa chat): bản rộng, bỏ thêm form chọn một mức riêng cho khối B hoặc khối C

Tổng 297 bản ghi; dùng n = 297 người trả lời đủ 5 câu; bỏ 0 người thiếu câu.

- Cronbach's alpha = **0.752** (KTC 95%: 0.699 đến 0.795)
- Omega McDonald (một nhân tố) = 0.752

| Câu | Trung bình | Độ lệch chuẩn | Item-total hiệu chỉnh | Alpha khi bỏ câu |
|---|---|---|---|---|
| C1 | 3.55 | 1.06 | 0.528 | 0.704 |
| C2 | 3.27 | 1.02 | 0.535 | 0.702 |
| C3 | 3.70 | 1.06 | 0.541 | 0.700 |
| C4 | 3.38 | 1.11 | 0.463 | 0.729 |
| C5 | 3.67 | 1.05 | 0.523 | 0.706 |

## Bản rất chặt (khóa rat_chat): bản chính, bỏ thêm form mâu thuẫn (B4_3 và B4_4 cùng từ 4 trở lên)

Tổng 231 bản ghi; dùng n = 231 người trả lời đủ 5 câu; bỏ 0 người thiếu câu.

- Cronbach's alpha = **0.729** (KTC 95%: 0.657 đến 0.783)
- Omega McDonald (một nhân tố) = 0.731

| Câu | Trung bình | Độ lệch chuẩn | Item-total hiệu chỉnh | Alpha khi bỏ câu |
|---|---|---|---|---|
| C1 | 3.45 | 1.07 | 0.541 | 0.662 |
| C2 | 3.08 | 1.01 | 0.482 | 0.685 |
| C3 | 3.58 | 1.07 | 0.532 | 0.665 |
| C4 | 3.16 | 1.08 | 0.399 | 0.717 |
| C5 | 3.52 | 1.06 | 0.494 | 0.680 |

## Hướng 2: dữ liệu thật (data_label = that hoặc thiếu nhãn), đọc ngày 04/12/2026 11:12

Tổng 47 bản ghi; dùng n = 47 người trả lời đủ 5 câu; bỏ 0 người thiếu câu.

- Cronbach's alpha = **0.685** (KTC 95%: 0.486 đến 0.806)
- Omega McDonald (một nhân tố) = 0.699

| Câu | Trung bình | Độ lệch chuẩn | Item-total hiệu chỉnh | Alpha khi bỏ câu |
|---|---|---|---|---|
| C1 | 4.09 | 0.90 | 0.650 | 0.543 |
| C2 | 3.30 | 1.02 | 0.400 | 0.653 |
| C3 | 3.91 | 0.90 | 0.523 | 0.599 |
| C4 | 3.53 | 0.97 | 0.347 | 0.675 |
| C5 | 4.02 | 0.97 | 0.314 | 0.688 |
