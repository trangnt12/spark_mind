# Sự kiện từ code để viết đề án (lập 07/12/2026)

Cách lập: chỉ đọc code, tài liệu, file mô tả mô hình và các bảng kết quả đã lưu. Với `data/raw/data_raw.xlsx` chỉ đọc **dòng tiêu đề**. Không kết nối DB, không đọc `.env`, **không chạy lại huấn luyện**: mọi con số dưới đây là số ĐÃ LƯU trong repo, chưa được chạy lại hôm nay.

Số dòng (`file:dòng`) đúng tại ngày lập; code đổi thì phải kiểm lại.

---

## Đọc trước khi viết

1. **Google Form không chỉ có chữ cũ.** Theo tài liệu và code, form đổi sang chữ v2 từ 20/11/2026 (`docs/decisions.md:42-47`; đợt `dot5_form_v2` ở `src/sparkmind/columns.py:41`). File Excel hiện có tiêu đề **chữ cũ**. `docs/open_issues.md:24` ghi chưa có form mới từ 05/11 (460 form). Vậy: 460 form là chữ cũ; form Google nộp từ 20/11 trở đi (nếu có) là chữ mới.
2. **File Excel có cột "Địa chỉ email"** (cột cuối dòng tiêu đề). Mình không đọc dữ liệu nên không biết cột có giá trị hay không. Code bỏ cột này khi đọc (`src/sparkmind/loaders.py:15`). Chưa kiểm thì đừng viết "Google Form không thu email" (`docs/plan.md:11` còn để trống ô "tắt thu email").
3. **Phân tích theo cờ ở hướng 2 chưa có code** (xem mục 7 và mục "Điểm mâu thuẫn").

---

## A. Chữ câu hỏi hướng 1 và hướng 2

Nguồn:
- Hướng 1: dòng 1 của `data/raw/data_raw.xlsx`, sheet "Câu trả lời biểu mẫu 1" (ghi tắt `xlsx cột N`, N đếm từ 0).
- Hướng 2: `content/form_b.json` (khớp `docs/survey_v2.md`).
- **Lựa chọn trả lời của hướng 1 không nằm trong dòng tiêu đề.** Chữ cũ của lựa chọn lấy từ `docs/form_changes_log.md` và `src/sparkmind/columns.py`.

Quy ước: bỏ mã đầu câu ("A1.", "[C1. ]") khi so. "Khác (dấu chấm)" = chỉ thêm dấu chấm cuối câu.

### A1. C1–C5 (khóa nội bộ C1..C5; trên form mới nhãn là C1.1–C1.5)

| Mã | Chữ hướng 1 | Chữ hướng 2 | So sánh | Căn cứ |
|---|---|---|---|---|
| C1 | Tôi thường nghĩ ra được nhiều ý tưởng khác nhau cho một vấn đề | Tôi thường nghĩ ra được nhiều ý tưởng khác nhau cho cùng một vấn đề. | Khác | xlsx cột 18; form_b.json:375 |
| C2 | Tôi thường đưa ra được những ý tưởng khác lạ, ít người nghĩ tới | Tôi thường đưa ra được những ý tưởng mới lạ, ít người nghĩ tới. | Khác | xlsx cột 19; form_b.json:380 |
| C3 | Tôi có thể nhìn một vấn đề theo nhiều góc độ khác nhau | Tôi có thể nhìn nhận một vấn đề từ nhiều góc độ khác nhau. | Khác | xlsx cột 20; form_b.json:385 |
| C4 | Tôi tự tin vào khả năng sáng tạo của bản thân | Tôi tự tin vào khả năng sáng tạo của bản thân. | Khác (dấu chấm) | xlsx cột 21; form_b.json:390 |
| C5 | Tôi thường phát triển ý tưởng ban đầu thành một giải pháp chi tiết, hoàn chỉnh hơn | Tôi thường phát triển ý tưởng ban đầu thành một giải pháp cụ thể và hoàn chỉnh hơn. | Khác | xlsx cột 22; form_b.json:395 |

Câu dẫn và thang của khối C:
- Hướng 1: "Vui lòng cho biết mức độ đồng ý của bạn với các phát biểu sau:"; thang "1 = Hoàn toàn không đồng ý … 3 = Phân vân/Trung lập … 5 = Hoàn toàn đồng ý" (xlsx cột 18–22).
- Hướng 2: "Bạn hãy cho biết mức độ đồng ý của mình với các phát biểu sau:" (form_b.json:430); thang "1 - …", "3 - Phân vân / Trung lập" (form_b.json:6-12).

### A2. A1–A4

| Mã | Chữ hướng 1 | Chữ hướng 2 | So sánh | Căn cứ |
|---|---|---|---|---|
| A1 | Bạn hiện đang là học sinh/sinh viên năm thứ mấy? | Hiện tại, bạn đang học lớp mấy hoặc là sinh viên năm thứ mấy? | Khác | xlsx cột 1; form_b.json:16 |
| A2 | Giới tính của bạn là: | Giới tính của bạn là gì? | Khác | xlsx cột 2; form_b.json:85 |
| A3 | Hiện tại, bạn đang theo học tại trường nào? | Bạn hiện đang theo học tại trường nào? | Khác | xlsx cột 3; form_b.json:106 |
| A4 | Hiện tại, bạn có sử dụng các công cụ AI hội thoại như ChatGPT, Gemini, Copilot, Claude,... không? | (cùng chữ) | **Giống hệt** (bản cũ chỉ thừa một dấu cách cuối) | xlsx cột 4; form_b.json:114 |

Lựa chọn:
- A1: "Năm 1/2/3/4 Đại học" → "Sinh viên năm nhất/hai/ba/tư"; "Khác" → "Sinh viên năm 5 trở lên / Khác" (form_changes_log.md:5-9).
- A2: Nam, Nữ, Khác; bản cũ "Khác " thừa dấu cách (form_changes_log.md:11).
- A3: hướng dẫn "Người tham gia nhập tên trường" → "Vui lòng nhập tên trường" (form_changes_log.md:13).
- A4: "Đã từng dùng nhưng hiện không dùng nữa" → "Đã từng sử dụng nhưng hiện tại không còn sử dụng" (form_changes_log.md:14).

### A3. B1–B7

| Mã | Chữ hướng 1 | Chữ hướng 2 | So sánh | Căn cứ |
|---|---|---|---|---|
| B1 | Bạn thường dùng công cụ AI nào nhất? | Bạn thường sử dụng những công cụ AI nào? | Khác, **đổi nghĩa** | xlsx cột 5; form_b.json:142 |
| B2 | Tần suất sử dụng AI của bạn | Bạn sử dụng AI với tần suất như thế nào? | Khác | xlsx cột 6; form_b.json:172 |
| B3 | Bạn thường dùng AI cho mục đích gì? | Bạn thường sử dụng AI vào những mục đích nào? | Khác | xlsx cột 7; form_b.json:203 |
| B4 (câu dẫn) | Đánh giá mức độ đồng ý với các câu sau | Bạn hãy cho biết mức độ đồng ý của mình với các phát biểu sau: | Khác | xlsx cột 8; form_b.json:245 |
| B4_1 | Tôi thường sửa lại câu hỏi (prompt) nhiều lần để có câu trả lời tốt hơn | Tôi thường điều chỉnh câu hỏi (prompt) nhiều lần để nhận được câu trả lời tốt hơn. | Khác | xlsx cột 8; form_b.json:251 |
| B4_2 | Tôi thường hỏi AI "tại sao" hoặc yêu cầu giải thích sâu hơn, không chỉ lấy đáp án | Tôi thường hỏi AI "tại sao" hoặc yêu cầu giải thích chi tiết hơn, thay vì chỉ nhận đáp án. | Khác | xlsx cột 9; form_b.json:256 |
| B4_3 | Tôi thường chấp nhận luôn câu trả lời của AI mà không kiểm tra lại | Tôi thường sử dụng ngay câu trả lời của AI mà không kiểm tra lại. | Khác | xlsx cột 10; form_b.json:261 |
| B4_4 | Tôi thường phản biện, chỉnh sửa hoặc kết hợp câu trả lời AI với ý riêng của mình | Tôi thường phản biện, chỉnh sửa hoặc kết hợp câu trả lời của AI với ý kiến riêng của mình. | Khác | xlsx cột 11; form_b.json:267 |
| B4_5 | Nếu không có AI, tôi vẫn có thể hoàn thành bài tập/công việc tốt như bình thường | (cùng chữ, có dấu chấm) | Khác (dấu chấm) | xlsx cột 12; form_b.json:272 |
| B4_6 | Tôi cảm thấy phụ thuộc vào AI khi cần suy nghĩ hoặc giải quyết vấn đề | Tôi cảm thấy mình phụ thuộc vào AI khi cần suy nghĩ hoặc giải quyết vấn đề. | Khác | xlsx cột 13; form_b.json:277 |
| B4_7 | Tôi thường dùng AI để tìm ý tưởng mới, khác lạ, thay vì chỉ tìm đáp án đúng | Tôi thường sử dụng AI để tìm kiếm những ý tưởng mới lạ, thay vì chỉ tìm đáp án đúng. | Khác | xlsx cột 14; form_b.json:283 |
| B5 | Trung bình mỗi lần dùng AI, bạn dành khoảng bao lâu? | Trung bình, mỗi lần sử dụng AI, bạn thường dành bao nhiêu thời gian? | Khác | xlsx cột 15; form_b.json:291 |
| B6 | Bạn thường đặt câu hỏi (Prompt) cho AI theo cách nào? (Chọn các phương án đúng) | Bạn thường đặt câu hỏi (prompt) cho AI theo những cách nào? + hướng dẫn "Chọn các phương án phù hợp" | Khác | xlsx cột 16; form_b.json:316,318 |
| B7 | Sau khi AI đưa ra câu trả lời, thao tác phổ biến nhất của bạn là gì? | Sau khi nhận được câu trả lời từ AI, bạn thường làm gì nhất? | Khác | xlsx cột 17; form_b.json:347 |

C6 (trên form mới là C2): "…bạn có từng tham gia các hoạt động/cuộc thi đòi hỏi sự sáng tạo (NCKH, thi vẽ/viết/code, dự án...) không?" → "…bạn đã từng tham gia hoạt động hoặc cuộc thi nào đòi hỏi sự sáng tạo (như nghiên cứu khoa học, thi vẽ/viết/lập trình, thực hiện dự án,...) chưa?" (xlsx cột 23; form_b.json:400).

### A4. Lựa chọn của B2, B5, B7

**B2** (cũ: columns.py:13, form_changes_log.md:17-18; mới: form_b.json:175-190)

| Hướng 1 | Hướng 2 | So sánh |
|---|---|---|
| Hầu như mỗi ngày | Hầu như mỗi ngày | Giống |
| Vài lần/tuần | Vài lần mỗi tuần | Khác |
| Vài lần/tháng | Vài lần mỗi tháng | Khác |
| Rất hiếm khi | Rất hiếm khi | Giống |

**B5** (columns.py:15, form_changes_log.md:35-36; form_b.json:294-309)

| Hướng 1 | Hướng 2 | So sánh |
|---|---|---|
| Dưới 5 phút | Dưới 5 phút | Giống |
| 5–15 phút | Từ 5 đến 15 phút | Khác |
| 15–30 phút | Từ 15 đến 30 phút | Khác |
| Trên 30 phút | Trên 30 phút | Giống |

**B7** (form_changes_log.md:44-47; form_b.json:349-366)

| Hướng 1 | Hướng 2 |
|---|---|
| Sao chép (Copy) nguyên văn để sử dụng ngay | Sao chép nguyên văn câu trả lời để sử dụng ngay |
| Đọc lướt, lấy ý chính rồi tự viết lại bằng văn phong của mình | Đọc lướt, chọn lọc ý chính rồi tự viết lại bằng văn phong của mình |
| So sánh thông tin AI đưa ra với các nguồn khác (Google, sách...) | Đối chiếu thông tin AI cung cấp với các nguồn khác (Google, sách,...) |
| Tiếp tục gõ các lệnh phụ để bắt AI sửa đổi, mở rộng | Tiếp tục nhập yêu cầu để AI chỉnh sửa hoặc mở rộng câu trả lời |

**Thứ tự lựa chọn trên Google Form cũ: không có trong code.** Thứ tự dòng ở các bảng trên theo hướng 2; không dùng để kết luận có đổi thứ tự hay không. Muốn biết phải xem lại Google Form (lịch sử chỉnh sửa hoặc ảnh chụp).

Lựa chọn của B3, B6 cũng đổi chữ: form_changes_log.md:20-25 và 39-42.

### A5. Tóm tắt khác chữ (cho 2.2.1, 2.2.3)

- **Giống hệt:** chỉ câu hỏi A4.
- **Chỉ thêm dấu chấm:** C4, B4_5.
- **Đổi từ ngữ:** C1 (thêm "cùng"), C2 ("khác lạ" → "mới lạ"), C3 ("nhìn … theo" → "nhìn nhận … từ"), C5 ("chi tiết," → "cụ thể và"); B4_1, B4_2, B4_3, B4_4, B4_6, B4_7; A1, A2, A3, B2, B3, B5, B7; câu dẫn B4 và C.
- **Đổi nghĩa hoặc yêu cầu trả lời:** B1 ("nào nhất" → "những công cụ nào"); B6 ("phương án đúng" → "phương án phù hợp") (hai điểm này đã ghi ở decisions.md:443); B4_3 ("chấp nhận luôn" → "sử dụng ngay") nên đọc lại và tự quyết có đáng nêu không.
- **Đổi ví dụ:** không thấy đổi nội dung ví dụ; B6 chỉ đổi "VD:" thành "ví dụ:", C6 viết đầy đủ "NCKH", "code".
- **Đổi thứ tự lựa chọn:** không có trong code.
- Code nhận cả chữ cũ và mới khi mã hóa (columns.py:12-30).

---

## B. Thiết kế đánh giá

### 3. Kiểm định chéo

- `RepeatedStratifiedKFold`, **phân tầng theo mức** (`muc`), **5 fold × 10 lần lặp = 50 lần**, `random_state=42` (modeling.py:31-32, 145-151).
- Mọi mô hình dùng chung các lần chia (modeling.py:148). Hồi quy cũng dùng đúng các lần chia đó (notebook 03, hàm `chay_ban`).
- Tiền xử lý (điền trung vị, chuẩn hóa cho mô hình tuyến tính, one-hot) nằm trong pipeline, chỉ học trên train (modeling.py:84-91, 161).
- Khoảng 95%: bootstrap 2000 lần trên giá trị theo fold, chỉ để tham khảo (modeling.py:167-174).
- Kiểm tra rò rỉ: xáo nhãn, 5 fold × 3 lần, yêu cầu macro-F1 < 0,45 (notebook 03 mục B).
- Phụ: leave-one-batch-out và thử độc lập theo đợt (modeling.py:225-259).

### 4. Tham số mô hình

**Cố định, không tinh chỉnh** (không grid/random search, không nested CV) (modeling.py:7, 105-131; decisions.md:76: mẫu nhỏ, dò tham số dễ làm số đẹp giả).

| Mô hình | Tham số ghi trong code | Cân bằng lớp | Căn cứ |
|---|---|---|---|
| Random Forest (phân loại) | n_estimators=500, min_samples_leaf=3, random_state=42 | class_weight="balanced_subsample" | modeling.py:110-111 |
| XGBoost (phân loại) | max_depth=3, learning_rate=0.05, n_estimators=300, subsample=0.8, colsample_bytree=0.8, random_state=42 | sample_weight "balanced", tính trong `fit` từ nhãn train | modeling.py:94-99, 108-109 |
| Logistic | max_iter=2000, random_state=42 | class_weight="balanced" | modeling.py:112 |
| Dummy | most_frequent; stratified (rs 42) | không | modeling.py:113-114 |
| RF (hồi quy) | n_estimators=500, min_samples_leaf=3 | không | modeling.py:125 |
| XGBoost (hồi quy) | như phân loại | không | modeling.py:123-124 |
| Ridge | alpha=1.0 | không | modeling.py:127 |

Tham số không ghi trong code dùng mặc định thư viện. RF phân loại có `max_features="sqrt"` (models/model_rf_meta.json:95). Cách đã chọn ra các giá trị cố định này: không có trong code.

Phiên bản lúc chạy: Python 3.12.10, numpy 2.5.5, pandas 3.1.1, scikit-learn 1.9.1, xgboost 3.4.1 (`outputs/tables/T6_versions.csv`, file cục bộ). `requirements-analysis.txt` không ghim phiên bản.

### 5. Hai số RF ≈ 0,659 và XGBoost ≈ 0,628

- Bản dữ liệu: **bản chính, khóa `chat`, n = 297**, đủ 35 đặc trưng, nguồn Excel.
- Nơi tạo đầu tiên: `notebooks/03_models.ipynb` mục B (bảng `outputs/tables/T6_cv_classification_strict.csv`, lưu 23/11).
- Lưu ở: models/model_meta.json:132-135 và models/model_rf_meta.json:101-104 (0,6589 và 0,6280).
- **Có lệnh tái lập:** `python scripts/train_rf.py` (scripts/train_rf.py:21-25, 50-52, 61). Dòng in ra cần thấy: `n = 297 | macro-F1 CV 5x10: Random Forest 0.659, XGBoost 0.628`.
  - Lưu ý: lệnh này **ghi đè** `models/rf_clf.json.gz` và `models/model_rf_meta.json` (ngày trong meta đổi). Mình chưa chạy.

Số đã lưu theo từng bản (macro-F1, trung bình 50 fold). Mỗi bản một bảng, không gộp.

Bản chính (`chat`, 297):

| Mô hình | macro-F1 | balanced acc | accuracy |
|---|---|---|---|
| Dummy phổ biến nhất | 0,191 | 0,333 | 0,401 |
| Dummy theo tỉ lệ | 0,316 | 0,317 | 0,335 |
| Logistic | 0,608 | 0,618 | 0,604 |
| Random Forest | 0,659 | 0,661 | 0,659 |
| XGBoost | 0,628 | 0,631 | 0,623 |

Bản rộng (`chinh`, 361), `T6b_cv_classification_main.csv`:

| Mô hình | macro-F1 |
|---|---|
| Dummy phổ biến nhất | 0,196 |
| Dummy theo tỉ lệ | 0,326 |
| Logistic | 0,628 |
| Random Forest | 0,677 |
| XGBoost | 0,632 |

Bản rất chặt (`rat_chat`, 231), `T6b_cv_classification_very_strict.csv`:

| Mô hình | macro-F1 |
|---|---|
| Dummy phổ biến nhất | 0,194 |
| Dummy theo tỉ lệ | 0,342 |
| Logistic | 0,565 |
| Random Forest | 0,632 |
| XGBoost | 0,588 |

Số của bản rộng và rất chặt **chỉ có ở notebook 03** (không có script một lệnh). Thư mục `outputs/tables/` không được commit (.gitignore:19).

### 6. Logistic, Ridge và bài toán hồi quy

- Logistic: mô hình tuyến tính để so sánh trong bài toán phân loại 3 mức (modeling.py:105-117).
- Ridge: mô hình tuyến tính tương ứng trong bài toán hồi quy (modeling.py:120-129; notebook 03 mục G2: "cùng họ tuyến tính").
- **Có hồi quy song song:** đích là `diem_sang_tao` 0–100, đo **R² và MAE** (modeling.py:78-81, 141-142). Đây là bài toán **phụ** (decisions.md:72).
- Kết quả: `outputs/tables/T6_cv_regression_strict.csv` (297), `T6b_cv_regression_main.csv` (361), `T6b_cv_regression_very_strict.csv` (231), `T7_lobo_regression_strict.csv`, `T9_ablation_strict.csv`. Chạy từ notebook 03.

Bản chính (297):

| Mô hình | R² | MAE (điểm) |
|---|---|---|
| Dummy trung bình | -0,003 | 14,95 |
| Ridge | 0,518 | 10,20 |
| Random Forest | 0,515 | 10,05 |
| XGBoost | 0,503 | 10,36 |

### 7. Kiểm định ngoài (hướng 1 → hướng 2)

- Lệnh: `python scripts/export_h2_features.py` (đọc MongoDB) rồi `python scripts/validate_h2.py` (chỉ đọc CSV và models/).
- Người được xuất: nhãn `that` (thiếu nhãn coi như that), đã hoàn thành (`completed_at`), A4 = 1 hoặc 2 (h2_export.py:34-43). Người thiếu bất kỳ câu C1–C5 bị bỏ khi đánh giá (h2_labels.py:12-16; h2_validate.py:22).
- Chỉ số: **macro-F1, balanced accuracy, accuracy** (modeling.py:136-138). Không đo hồi quy.
- Đường cơ sở: **macro-F1 cao nhất khi đoán một mức duy nhất cho tất cả**, tính trên chính tập hướng 2 đang xét (h2_validate.py:25-27). Khác với hai Dummy dùng trong CV.
- Mô hình: **cả Random Forest và XGBoost**, bản đủ biến đã lưu, không huấn luyện lại (validate_h2.py:39-42; h2_predict.py:30-51).
- **Lọc người bị cờ: KHÔNG.** Code không đọc `participants.flags` (h2_export.py:39 chỉ lấy `grade`, `gender`, `completed_at`). Cột `in_chinh/in_chat/in_rat_chat` là luật làm sạch của hướng 1 áp lên hướng 2, **không phải** cờ chống gian lận (h2_flags.py:1-5).
- Mỗi bản có thêm dòng "bỏ mã A1 = 12" (lop_so = 17) (h2_validate.py:12, 41-44).
- Kết quả: `outputs/h2_validation.md` (không commit). Bản hiện có là **sơ bộ** (mô hình RF ngày 04/12), chưa trích vào đề án; số cuối chạy sau đóng băng 31/12.

---

## C. Nhãn và độ tin cậy

### 8. Ngưỡng 60/80

- Định nghĩa: `NGUONG_THAP = 60`, `NGUONG_CAO = 80` (columns.py:32-34).
- Điểm: (C1+…+C5 − 5) / 20 × 100, cần đủ 5 câu (cleaning.py:72).
- Mức: Thấp < 60; Trung bình từ 60 đến dưới 80; Cao ≥ 80 (cleaning.py:77-78).
- Suy ra từ công thức: 60 điểm = tổng 17/25; 80 điểm = tổng 21/25.
- **Phân tích độ nhạy với ngưỡng khác (tam phân vị…): không có trong code.**
- Lý do chọn 60/80: không có trong code; `docs/open_issues.md:27` (mục 16) ghi "chưa làm".

### 9. Cronbach's alpha

Nơi tính:
- C1–C5: `scripts/cronbach_alpha.py` (alpha, khoảng 95% bootstrap 5000 lần, omega, từng câu; reliability.py:9-59). Kết quả `outputs/cronbach_alpha.md` (có trong git). Lệnh chỉ hướng 1: `python scripts/cronbach_alpha.py --khong-mongo` (**ghi đè** file kết quả, làm mất phần hướng 2 đang có).
- C1–C5 và B4: notebook 02, bảng T3 (stats_desc.py:45-54).
- **B4 chỉ có ở notebook 02.** B4_3 và B4_6 được đảo chiều khi tính (stats_desc.py:47-49).

Bản đầy đủ (460, chưa lọc): C1–C5 alpha 0,859 [0,830; 0,882] (outputs/cronbach_alpha.md:15-20). B4: không có số cho bản này.

Bản rộng (`chinh`, 361): C1–C5 alpha 0,814 [0,772; 0,846] (cronbach_alpha.md:30-35); B4 alpha 0,564 (`outputs/tables/T3_alpha_main.csv`).

Bản chính (`chat`, 297): C1–C5 alpha 0,752 [0,699; 0,795] (cronbach_alpha.md:45-50); B4 alpha 0,572 (`T3_alpha_strict.csv`).

Bản rất chặt (`rat_chat`, 231): C1–C5 alpha 0,729 [0,657; 0,783] (cronbach_alpha.md:60-65); B4 alpha 0,682 (`T3_alpha_very_strict.csv`).

Lưu ý khi viết: bộ lọc loại người chọn một mức làm alpha giảm một phần do cách lọc; bản rất chặt lọc theo chính B4_3, B4_4 (notebook 02, mục lưu ý). Hướng 2 có số tạm (đọc 04/12) ở cronbach_alpha.md:75-88; phải chạy lại sau đóng băng. Số hướng 2 này lấy mọi bản `self_assessment` nhãn that, không lọc A4 hay hoàn thành (scripts/cronbach_alpha.py:40-48).

---

## D. Mô hình trên web

### 10. Mô hình B4

- Đầu vào: 7 cột B4_1..B4_7, điểm gốc 1–5, không đảo (model_b4.py:21-27).
- **Hai mô hình XGBoost:** phân loại 3 mức (`xgb_b4_clf.json`) và hồi quy điểm 0–100 (`xgb_b4_reg.json`) (model_b4.py:18, 48-52). Mức và xác suất lấy từ mô hình phân loại; điểm và đóng góp (`pred_contribs`) lấy từ mô hình hồi quy (predict.py:80-98).
- Tham số: **giống hệt XGBoost đủ biến** (mục 4), phân loại có cân bằng lớp (model_b4.py:30-33).
- Huấn luyện: bản `chat`, n = 297, nguồn Excel; lệnh `python scripts/train_b4.py` (train_b4.py:15-25; ghi đè file mô hình), ngày trong meta 23/11/2026.
- Chỉ số lưu ở `models/model_b4_meta.json:22-49` (CV 5×10, 50 fold):

| Chỉ số | Trung bình | Độ lệch chuẩn |
|---|---|---|
| macro-F1 | 0,633 | 0,058 |
| accuracy | 0,628 | 0,057 |
| balanced accuracy | 0,639 | 0,059 |
| R² (hồi quy) | 0,477 | 0,093 |
| MAE (hồi quy, điểm) | 10,56 | 1,00 |

- Dễ nhầm: 0,628 ở bảng này là **accuracy của mô hình B4**; 0,628 ở mục 5 là **macro-F1 của XGBoost đủ biến**.
- Nơi dùng: bản demo và trang kết quả hướng 2 (người A4 = 1, 2). Web hướng 1 không trả dự đoán (decisions.md:14, 96-97).
- Ngưỡng nhỏ/vừa/lớn của đóng góp: `models/do_lon.json`, tạo bởi `scripts/make_contrib_thresholds.py`.

### 11. Tính thời gian hoàn thành phiếu

**Không có** script hay hàm nào tính thời gian hoàn thành hoặc trung vị của hướng 2.
- Dữ liệu thô có sẵn để tính sau: `participants.started_at` (research_store.py:136) và `completed_at` (game_store.py:105-110); `report_chung.py:58` đọc hai trường này nhưng không trừ nhau. Thời gian từng phần: `duration_sec`.
- Số "pilot 10 người, trung vị 10,6 phút" ở decisions.md:310 **không có code tạo ra**, nên chưa tái lập được bằng một lệnh.
- Khi viết script sau này cần quyết: hiệu hai mốc tính cả lúc người làm nghỉ giữa chừng.

---

## Điểm mâu thuẫn giữa code và tài liệu

Nên xử lý trước ngày đóng băng 23/12:

1. **Huấn luyện lại sau đóng băng đọc nguồn nào?** `docs/plan.md:32` ghi chạy notebook 03, 04 với `NGUON='mongo'`. Nhưng `train_rf.py:50`, `train_b4.py:16`, `make_contrib_thresholds.py:21` luôn đọc **Excel**. Nếu MongoDB có form mới mà Excel không được xuất lại, XGBoost đủ biến (notebook 04) và RF/B4 sẽ học trên dữ liệu khác nhau.
2. **Notebook khóa cứng số dòng.** Notebook 02 (`assert` 297, 361, 231), 03 (`assert` (361, 297, 231)), 04 (`assert` 297) sẽ báo lỗi nếu số form thay đổi.
3. **Phân tích theo cờ.** `docs/decisions.md:467` ghi báo cáo ba mức (0 cờ, 1 cờ, từ 2 cờ) và độ nhạy; `docs/plan.md:32` ghi "kiểm định ngoài… có và không có bài bị cờ". `h2_export.py` và `h2_validate.py` không đọc cờ, chưa làm được việc này.

Nhỏ hơn:

4. **Lưu Random Forest.** `models/model_meta.json:136`, notebook 04 mục F và `decisions.md:92` ghi "không lưu Random Forest"; thực tế đã lưu (`train_rf.py`, quyết định mới ở `decisions.md:477`). `model_io.py:33` đã sửa chữ nhưng file meta chưa tạo lại.
5. **Chữ cũ của B2.** `docs/form_changes_log.md:16` ghi "Tần suất sử dụng AI của bạn như thế nào?"; tiêu đề Excel chỉ là "Tần suất sử dụng AI của bạn". Khi viết nên theo tiêu đề Excel, và kiểm lại Google Form.
6. **`docs/features.md` ghi chữ mới (v2) là "Câu hỏi gốc"** (features.md:7, 14-50), trong khi 297 người của bản huấn luyện trả lời chữ cũ. Ở mục 2.2.2 cần nói rõ.
7. **Thời gian trung vị pilot** (`decisions.md:310`) không tái lập được bằng lệnh nào, trái quy tắc trong `CLAUDE.md`.
