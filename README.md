# SparkMind

Dự đoán năng lực tư duy sáng tạo (tự nhận thức) của học sinh, sinh viên Việt Nam từ hành vi dùng LLM, bằng Random Forest, XGBoost và SHAP. Một web phục vụ hai chế độ: hướng 1 (form tự chấm) và hướng 2 (form B, 3 trò chơi, AI và người chấm).

## Cấu trúc thư mục

| Thư mục | Để làm gì |
|---|---|
| `src/sparkmind/` | Code dùng chung: tên cột, làm sạch, kết nối MongoDB, đọc dữ liệu |
| `scripts/` | Lệnh chạy một lần hoặc theo lịch (nhập Excel, làm sạch, sao lưu...) |
| `notebooks/` | Notebook phân tích: 01 làm sạch, 02 mô tả, 03 mô hình, 04 SHAP |
| `web/` | Giao diện trình duyệt (HTML, CSS, JavaScript): trang chủ, `/play/`, hướng 1, quản trị `web/admin/` |
| `server/` | Web FastAPI: trang chủ, hướng 1 (khảo sát web, demo dự đoán, nhận Google Form), hướng 2 (mã tham gia, form B, 3 trò chơi, kết quả), quản trị và chấm điểm, `/health` |
| `integrations/` | Code chạy ở dịch vụ khác (Google Apps Script) |
| `content/` | Nội dung đổi được: câu hỏi, đề game, lời khuyên (không nằm trong code) |
| `data/raw/` | File Excel gốc. **Không lên GitHub** |
| `data/processed/` | CSV đã làm sạch. **Không lên GitHub** |
| `models/` | File mô hình đã huấn luyện |
| `outputs/` | Bảng và hình xuất cho báo cáo |
| `tests/` | Kiểm tra tự động (chạy `python -m pytest tests -q`) |
| `docs/` | Tài liệu: luồng dữ liệu, ghi chú quyết định |

## Chấm điểm trên web (người chấm và độ đồng thuận)

Tạo tài khoản người chấm (admin: trang Người dùng, vai trò `rater`). Rút mẫu bằng nút ở trang "Mẫu chấm" hoặc bằng script (mặc định chỉ xem, thêm `--apply` để ghi):

```bash
# Thay TEN_DOT, SO_NGUOI, SEED bằng giá trị thật (mẫu thật rút MỘT lần sáng 21/12; chấm 21–27/12, kappa 29–30/12, đóng băng 31/12; ân hạn nộp bài đến 23:59 ngày 22/12; hạn rút dữ liệu 08:00 ngày 21/12, người hoàn thành sau mốc này rút được đến trước khi chốt ngày 31/12; hạn đóng hướng 2 trong Cài đặt đã sửa thành 23:59 ngày 20/12, ngày 13/12).
# Mẫu nhãn that tự loại người đã chấm thử và người AI không được chấm (v1 chưa xác nhận lại v2), và phải chừa ít nhất 1 người dự bị.
python scripts/make_rating_sample.py --label that --batch TEN_DOT --n-people SO_NGUOI --seed SEED           # chỉ xem
python scripts/make_rating_sample.py --label that --batch TEN_DOT --n-people SO_NGUOI --seed SEED --apply   # ghi thật
```

Lần rút đầu lưu cả danh sách thứ tự theo seed vào đợt; rút thêm vào cùng đợt thì lấy tiếp trong danh sách đó (dùng lại seed).

### Khi có người rút dữ liệu

```bash
export PYTHONUTF8=1
python scripts/replace_withdrawn.py --find-code MA_THAM_GIA      # lấy ID người tham gia (chỉ đọc)
# Web quản trị > Người tham gia > dán ID vào ô tìm kiếm > mở bản ghi > Xóa (xóa cả bài làm, điểm chấm, điểm AI)
python scripts/backup_mongo.py
python scripts/replace_withdrawn.py --batch TEN_DOT              # chỉ xem
python scripts/replace_withdrawn.py --batch TEN_DOT --apply      # ghi thật, gõ THAY NGUOI RUT
python scripts/ai_score.py --batch TEN_DOT --apply               # AI chỉ chấm các mục mới
```

Người chấm vào `/admin/#/rate`. Admin xem "Tiến độ chấm", "Độ đồng thuận" (kappa), "Xem câu trả lời" và tải CSV (chỉ admin). Hướng dẫn chấm nằm ở `content/rating_guide.json`. Chi tiết: `docs/decisions.md` mục "Chấm điểm trên web".

**Chọn H (Khác) hoặc X thì bắt buộc ghi lý do** (một dòng, 5–200 ký tự): game 1 chọn H hoặc X; game 3 chọn X ở bất kỳ tiêu chí nào (một lý do cho cả mục). Giao diện tự mở ô lý do và chặn nút Lưu nếu còn mục thiếu lý do; server kiểm tra lại. Lý do lưu ở trường `group_note` của collection `ratings`, có thêm cột `group_note` ở cuối file CSV điểm. Bản chấm pilot cũ chưa có lý do vẫn đọc được (hiện "(chưa có lý do)"). Giới hạn chữ nằm ở `content/rating_guide.json` (`game1.ly_do_h`). Kiểm tra: `python -m pytest tests/test_rating_ly_do_h.py -q`.

**Admin xem câu trả lời theo mã tham gia:** trang Dữ liệu > Mã tham gia (`/admin/#/data/access_codes`) có cột "Cờ", ô lọc "Đang bị đánh cờ" (Tất cả / Có cờ bất kỳ / từng loại cờ) và cột "Xem" với biểu tượng mắt (chỉ admin thấy). Bấm mắt mở khung hiện form B, C1–C5, game 1–3, nhãn dữ liệu và cờ của người dùng mã đó. Khung không có participant_id, email, số điện thoại, IP hay tên; email/số điện thoại trong văn bản tự do bị che. Mỗi lần xem ghi một dòng `audit_log` (`code_answers_view`: ai, mã nào, lúc nào; không ghi nội dung). Cờ đọc từ `participants.flags` đã lưu, không tính lại. Kiểm tra: `python -m pytest tests/test_admin_codes_view.py -q`.

## AI chấm điểm game 1 và game 3 (chạy cục bộ, tách khỏi người chấm)

Cần `pip install -r requirements-analysis.txt` và dòng `ANTHROPIC_API_KEY=...` trong `.env` (không bao giờ đưa lên Render hay GitHub). Điểm AI ghi vào collection riêng `ai_scores`; người chấm không thấy.

```bash
python scripts/ai_score.py                                  # liệt kê các đợt chấm (thay TEN_DOT bên dưới bằng tên đợt)
python scripts/ai_score.py --batch TEN_DOT                  # dry-run (mặc định): đếm mục, ước lượng token, KHÔNG gọi API
python scripts/ai_score.py --batch TEN_DOT --limit 2 --apply     # chạy thật 2 mục đầu
python scripts/ai_score.py --batch TEN_DOT --apply               # chạy thật cả đợt, mô hình mặc định claude-sonnet-5-5 (--model để đổi, --max-calls để giới hạn)
python scripts/consent_report.py                            # chỉ đọc: số người theo consent x nhãn, bản chữ, xác nhận lại, ai_scores
python scripts/ai_vs_human.py --batch TEN_DOT --model claude-sonnet-5-5   # so AI với người chấm (chỉ đọc), ghi CSV vào outputs/
```

`ai_score.py` CHỈ gửi bài của người đã đồng ý consent v2 trở lên, hoặc v1 đã xác nhận lại v2 (không có tham số để bỏ qua); số mục bị bỏ in ở dòng `skipped_no_ai_consent`.

Chi tiết, quy ước chấm của AI (`content/ai_scoring_conventions_v0.md`) và quyết định: `docs/decisions.md` mục "AI chấm điểm (02/12/2026)".

## Trang chủ (landing), popup chọn hướng và trang /huong-1

Địa chỉ `/` là landing page (`web/landing.html`, `landing*.js`, `landing.css`). Các nút "Tham gia" mở popup chọn hướng: hướng 1 sang `/huong-1` (`web/huong1.html`, nút "Bắt đầu khảo sát" mở link ngoài ở tab mới), hướng 2 sang `/play/` (màn chào có ô nhập mã, như cũ). Mọi chữ nằm ở **một file**: `content/landing_ui.json` (kể cả thẻ title/description/og trong mục `meta`). Đổi link hướng 1 chỉ cần sửa `huong1_url`. Hướng 2 hiện "Đã đóng" khi công tắc `huong2_mo` ở trang Cài đặt tắt; `huong1_url` trống thì hướng 1 hiện "Sắp mở". Tìm chỗ còn `[TODO]`: `grep -n "TODO" content/landing_ui.json`. Test: `python -m pytest tests/test_landing.py -q` (cần node để chạy phần DOM giả). `/play/`, `/admin/`, `/play/#demo` không đổi.

## Thêm một bảng vào trang dữ liệu quản trị

Chỉ cần thêm **một mục** vào `BANG` trong `src/sparkmind/admin_registry.py` (không viết route, không sửa giao diện):

```python
"ten_collection": {
    "nhom": "huong2",                 # menu: huong1 | huong2 | cau_hinh | he_thong
    "ten": "Tên hiển thị",
    "che_do": "readonly",             # readonly = chỉ xem; crud = thêm/sửa/xóa (phải có thêm khóa "ghi")
    "co_nhan": True,                  # bảng có trường data_label (thu | pilot | that)?
    "cot": [("truong", "Nhãn cột", "text")],   # kiểu: text int float bool datetime id email hash nhan bi_mat
    "chi_tiet": {},                   # nhãn tiếng Việt thêm cho trang chi tiết
    "tim": ["truong"],                # trường tìm kiếm chữ
    "loc": [("truong", "Nhãn", "text", None)], # bộ lọc: enum | text | bool | int
    "sap_xep": ["truong"], "mac_dinh": ("truong", -1),
    "quyen": {"doc": XEM, "xuat": XEM, "ghi": KHONG, "xoa": ADMIN},
},
```

Rồi chạy `python -m pytest tests -q`: test kiểm tra registry và route (bảng readonly không được có PATCH, mọi route phải có kiểm tra quyền).
Dữ liệu nghiên cứu luôn để `readonly`; xóa chỉ cho admin và gõ lại ID.

## Khảo sát hướng 1 trên web (kênh thu thứ hai, đóng mặc định)
Địa chỉ `/huong-1/khao-sat`. Công tắc `huong1_web_mo` ở trang Cài đặt đang tắt thì người dùng thấy trang "Trang này chưa mở" (API trả 423); hướng 1 thu bằng Google Form đến hết ngày 20/12/2026; web này từ tháng 1 mới bật. Câu hỏi lấy từ `content/form_b.json` (cùng nguồn với form B), chữ riêng ở `content/survey1_ui.json`. Bài nộp vào `survey_form1` với `nguon = "web"` (đúng các cột của bản ghi Google Form, thêm trường `thoi_gian_lam_bai`), làm sạch ngay; không thu email hay tên. Thử mà không để lại dữ liệu thật: mở `/huong-1/khao-sat?thu=1` (bài gán nhãn `thu` ở `survey_clean`, dọn ở trang Dọn dữ liệu thử). `python scripts/run_cleaning.py` gắn thêm cờ `trung_mau`. Kiểm tra: `python -m pytest tests/test_huong1_web.py -q` (phần trình duyệt cần node).

## Công tắc đóng/mở (trang Cài đặt)
Vào web quản trị > Cài đặt (admin sửa, viewer chỉ xem): bật/tắt hướng 2, hướng 1 web, demo; đặt hạn tự đóng hướng 2; viết dòng thông báo ở đầu trang người dùng. Mỗi lần lưu có hộp xác nhận và được ghi vào `audit_log`. Hướng 2 đóng rồi, người đã bắt đầu vẫn nộp được thêm 48 giờ (`config.HUONG2_GIA_HAN_GIO`). Thay đổi có hiệu lực trong tối đa 10 giây. Kiểm tra: `python -m pytest tests/test_settings.py -q`.

## Gán nhãn dữ liệu thử / thật

```bash
python scripts/make_codes.py --n 5 --source volunteer --data-label thu   # mã dùng thử (mặc định là that)
python scripts/make_codes.py --n 300 --source hired_team --batch nhom_thue_1   # mã hàng loạt theo lô (CSV ở outputs/)
python scripts/compute_flags.py --dry-run   # tính lại cờ chống gian lận sau khi đổi ngưỡng (bỏ --dry-run để ghi)
python scripts/migrate_data_label.py            # chỉ xem (dry-run): số bản ghi cũ sẽ được gán nhãn
python scripts/migrate_data_label.py --apply    # ghi thật (phải gõ GAN NHAN); chạy lại nhiều lần vẫn an toàn
```

## Sao lưu và khôi phục MongoDB

```bash
python scripts/backup_mongo.py              # sao lưu hằng ngày bằng một lệnh (chỉ ĐỌC từ Atlas), giữ 14 bản mới nhất
python scripts/backup_mongo.py --keep 30    # giữ 30 bản
# Thử khôi phục vào database TẠM (không bao giờ vào spark-mind):
python scripts/restore_mongo.py backups/<ngày_giờ> --into spark-mind-restore-test            # chỉ xem số bản ghi (dry-run)
python scripts/restore_mongo.py backups/<ngày_giờ> --into spark-mind-restore-test --apply    # ghi thật, gõ KHOI PHUC
```

Sao lưu nằm ở `backups/<ngày_giờ>/` (mỗi collection một file `.jsonl.gz` + `manifest.json`); không có `admin_sessions` và `login_attempts`. Khôi phục xong script so số bản ghi với manifest và báo khớp hay không. Thử xong, xóa database tạm bằng tay trên Atlas (script không có lệnh xóa).

**An toàn:** `backups/` có email người tham gia và băm mật khẩu quản trị, đã nằm trong `.gitignore`. Chỉ lưu ở nơi an toàn (máy cá nhân có khóa, ổ mã hóa), không gửi, không chia sẻ, không commit.

## Cài đặt lần đầu (Git Bash)

```bash
pip install -r requirements.txt
cp .env.example .env        # rồi mở .env, dán chuỗi kết nối MongoDB vào
mkdir -p data/raw           # đặt file Excel gốc vào data/raw/data_raw.xlsx
```

## Các lệnh hay dùng

Trên Git Bash, nếu chữ tiếng Việt in ra bị lỗi `UnicodeEncodeError`, gõ một lần trong cửa sổ đó: `export PYTHONIOENCODING=utf-8`.

| Lệnh (`python scripts/...`) | Việc | Có ghi dữ liệu không |
|---|---|---|
| `import_excel.py --dry-run` | Đưa Excel vào MongoDB (bỏ `--dry-run` để ghi) | Có |
| `import_schools.py --file <danh_sach.xlsx>` | Nạp danh sách trường | Có |
| `fix_nguon.py` | Sửa nhãn nguồn của form nhập từ Excel (xem `--help` trước) | Có |
| `run_cleaning.py` (`--csv`, `--tu-excel`) | Làm sạch dữ liệu | Ghi `survey_clean` |
| `export_school_review.py` | Xuất bảng tên trường để xem (đã quyết: không duyệt tay) | Chỉ ghi file |
| `data_report.py` | Báo cáo số liệu, lưu `outputs/data_report.md` | Chỉ đọc |
| `cronbach_alpha.py` | Độ tin cậy thang C1–C5 | Chỉ đọc |
| `consent_report.py` | Số người theo phiên bản đồng ý | Chỉ đọc |
| `reconfirm_consent.py --expect N --date ... --method ...` (thêm `--codes-file FILE` để chỉ nâng người đã được phụ huynh xác nhận trực tiếp) | Ghi xác nhận lại v2 cho người v1 | Chỉ khi `--apply` |
| `make_codes.py`, `list_codes.py` | Tạo mã, đếm mã | `make_codes` ghi |
| `compute_flags.py --dry-run` | Tính lại cờ chất lượng | Ghi khi bỏ `--dry-run` |
| `make_rating_sample.py` | Rút mẫu chấm | Chỉ khi `--apply` |
| `delete_h2_emails.py --dry-run` (chạy thật ngày 23/12 bằng `--apply`) | Xóa email người tham gia hướng 2, tự sao lưu trước | Chỉ khi `--apply` |
| `replace_withdrawn.py --batch TEN_DOT` (hoặc `--find-code MA`) | Thay người rút dữ liệu bằng người dự bị kế tiếp | Chỉ khi `--apply` |
| `ai_score.py`, `ai_vs_human.py` | AI chấm; so AI với người (chỉ máy cá nhân) | `ai_score` ghi khi `--apply` |
| `ai_score_all.py` | AI chấm toàn bộ bài nộp hướng 2 (mặc định `--dry-run`; chỉ máy cá nhân) | Ghi `ai_scores` khi `--apply` |
| `analyze_h2.py` | Bảng Q1, kappa, độ nhạy, thời gian, điểm game từ bản đóng băng | Không đọc/ghi MongoDB |
| `export_h2_features.py`, `validate_h2.py` | Kiểm chứng ngoài mẫu hướng 2 | Chỉ đọc |
| `train_b4.py`, `train_rf.py`, `make_contrib_thresholds.py` | Huấn luyện và lưu mô hình vào `models/` | Ghi file mô hình |
| `freeze_data.py --source h1\|h2 --cutoff "..."` | Đóng băng dữ liệu theo mốc cắt (giờ VN) | Chỉ đọc, ghi file vào `outputs/freeze/` |
| `reproduce_all.py --du-lieu <bản đóng băng>` | Tái lập làm sạch, mô hình, SHAP, bảng, hình | Ghi file vào `outputs/reproduce/` |
| `measure_memory.py` | Đo RAM khi nạp mô hình | Không |
| `create_user.py` | Tạo tài khoản quản trị | Có |
| `backup_mongo.py`, `restore_mongo.py` | Sao lưu, khôi phục vào database thử | Khôi phục chỉ khi `--apply` |
| `migrate_data_label.py` | Gán nhãn cho bản ghi cũ | Chỉ khi `--apply` |
| `relabel_pilot_to_that.py`, `relabel_participants.py`, `delete_test_codes.py` | Đổi nhãn, xóa mã thử | Chỉ khi `--apply` |

Notebook: `jupyter notebook notebooks/` (01 làm sạch, 02 mô tả, 03 mô hình, 04 SHAP).

```bash
uvicorn server.main:app --reload            # chạy thử server trên máy
python -m pytest tests -q                    # kiểm tra
```

### Tái lập kết quả cho đề án

```bash
export PYTHONUTF8=1
python scripts/freeze_data.py --source h1 --cutoff "2026-12-17 17:07"      # ĐÃ CHẠY 17/12 (bản chính thức h1; thêm --thu nếu chỉ chạy thử)
python scripts/reproduce_all.py --du-lieu outputs/freeze/<thư mục vừa in> # không ghi vào models/
python scripts/reproduce_all.py                                           # không có bản đóng băng: chạy trên file Excel gốc
```

Luồng dữ liệu đầy đủ xem `docs/data_flow.md`.

## Triển khai Render

Dùng gói miễn phí (512MB RAM), nên chỉ cài thư viện server cần (`requirements-server.txt`, không có jupyter/shap/matplotlib/scikit-learn).

| Mục | Giá trị |
|---|---|
| Build Command | `pip install -r requirements-server.txt` |
| Start Command | `uvicorn server.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*" --no-access-log` |

`--no-access-log` tắt nhật ký truy cập của uvicorn (mỗi dòng có địa chỉ IP người dùng), khớp chữ đồng ý "không lưu địa chỉ gốc". Không có `render.yaml` hay `Procfile`, nên Start Command phải sửa tay trong Render (Settings > Start Command). Log cũ trên Render có thể còn chứa IP trong thời gian Render lưu log. Deploy bản tắt log: **[CHỜ]** giờ.

Biến môi trường (đặt ở tab Environment của Render, **không** commit):

| Biến | Ý nghĩa |
|---|---|
| `MONGODB_URI` | Chuỗi kết nối MongoDB Atlas |
| `MONGODB_DB` | Tên database (`spark-mind`, có gạch ngang) |
| `IP_HASH_SECRET` | Khóa bí mật để băm địa chỉ IP (bắt buộc: thiếu thì người mới không bắt đầu được). Đặt một chuỗi ngẫu nhiên dài, giữ nguyên suốt đợt thu |
| `INGEST_SECRET` | Khóa bí mật Apps Script gửi kèm (header `X-API-Key`) |
| `PYTHON_VERSION` | `3.12.10` |

Kiểm tra sau khi deploy: mở `https://<tên-app>.onrender.com/health`, kết quả đúng là `{"status":"ok"}`. Gói miễn phí ngủ sau ~15 phút không có truy cập; cron-job.org ping `/health` để giữ server thức.
