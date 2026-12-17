"""Cấu hình đọc từ biến môi trường (file .env). Không ghi khóa bí mật vào code."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:  # chưa cài python-dotenv thì bỏ qua
    pass

MONGODB_URI = os.environ.get("MONGODB_URI", "")
MONGODB_DB = os.environ.get("MONGODB_DB", "spark-mind")
INGEST_SECRET = os.environ.get("INGEST_SECRET", "")  # khóa bí mật để Apps Script gửi form vào server

IP_HASH_SECRET = os.environ.get("IP_HASH_SECRET", "")  # khóa HMAC để băm IP, không bao giờ lưu IP thô
BODY_TOI_DA_BYTE = 262_144   # mọi yêu cầu ghi lớn hơn mức này (256 KB) bị từ chối 413 (bài lớn nhất thật sự chỉ vài chục KB)
BAT_TAI_LIEU_API = os.environ.get("BAT_TAI_LIEU_API", "") == "1"   # =1 mới bật /docs, /redoc, /openapi.json (chỉ khi chạy thử trên máy)

# Trang quản trị (thống kê)
NHAN_HOP_LE = ("thu", "pilot", "that")   # nhãn dữ liệu (trường data_label): thử, thử nghiệm 30/11, thật
NHAN_MAC_DINH = "that"                    # bản ghi chưa có data_label được coi là "that" (an toàn: không bao giờ bị xóa nhầm)
NHAN_CHAM_THU = "pilot"                   # nhãn của đợt chấm thử; người có bài trong đó bị loại khỏi mẫu chấm thật
NHAN_DU_LIEU_THU = ("thu", "pilot")       # các nhãn bị ẩn bởi công tắc "ẩn dữ liệu thử" và bị "xóa dữ liệu thử" xóa
# Các game bắt buộc để được coi là hoàn thành (gán participants.completed_at). Thêm game mới: thêm số vào đây.
# Nộp xong cả 3 game thì participants.completed_at được gán và GET /api/research/result mới trả kết quả (chưa xong thì 409).
GAME_BAT_BUOC = (1, 2, 3)
GAME_DA_CO = (1, 2, 3)   # game đã có màn chơi, theo thứ tự chơi (endpoint tiến độ dùng để chỉ bước kế tiếp)
# ---- Cờ chống gian lận hướng 2 (CHỈ GẮN CỜ, không xóa, không báo người chơi). Định nghĩa chính, chốt 04/12/2026 ----
# Chỉ đổi trong phân tích độ nhạy. Đổi ngưỡng ở đây rồi chạy lại: python scripts/compute_flags.py (xem docs/decisions.md, mục "Cờ chống gian lận")
CO_NGUONG_CAU_NHANH_MS = 1000        # khoảng cách tới câu trước dưới số này (mili giây) = "câu nhanh"
CO_TI_LE_CAU_NHANH = 0.6             # tỉ lệ câu nhanh từ mức này trở lên = lam_qua_nhanh
# Loại khỏi mẫu hướng 2 (mã lý do "toc_do_nhap", quyết định 17/12): gõ Game 3 nhanh bất thường, không dán
LY_DO_TOC_DO_NHAP = "toc_do_nhap"
TOC_DO_NHAP_KY_TU_TOI_THIEU = 80        # ô có ít nhất chừng này ký tự mới xét
TOC_DO_NHAP_KY_TU_GIAY = 10            # ký tự/giây LỚN HƠN mức này là quá nhanh
CO_SO_CAU_TOI_THIEU = 3              # có ít hơn số câu đo được này thì không xét tỉ lệ câu nhanh (không đủ dữ liệu)
CO_TONG_GIAY_TOI_THIEU = {"form_b": 40, "khoi_c": 15, "game1": 20, "game2": 20, "game3": 30}   # tổng thời gian một bước dưới số giây này = lam_qua_nhanh (game3: tính cho MỖI tình huống, theo thời gian dùng ô nhập)
CO_GAME3_TONG_GIAY_TOI_THIEU = 60    # game 3: cả game (server tính từ lúc bắt đầu đến lúc nộp) dưới số giây này cũng = lam_qua_nhanh
CO_KHOANG_GIAN_DOAN_MS = 180_000     # một khoảng cách (đã trừ thời gian ẩn tab) dài hơn 3 phút = bi_gian_doan
CO_AN_TAB_GIAN_DOAN_MS = 120_000     # tổng thời gian ẩn tab của một bước dài hơn 2 phút = bi_gian_doan
CO_COPY_GIU_TU_GOC = 0.8             # copy_ai_goc (game 3): tỉ lệ từ của câu gốc AI còn trong bài >= mức này ...
CO_COPY_TU_MOI_TOI_DA = 0.4          # ... VÀ tỉ lệ từ mới (không có trong câu gốc) < mức này.
CO_THAM_KHAO = ("bi_gian_doan", "game2_chon_het_hoac_khong", "nop_tre", "game1_trong")     # cờ chỉ để tham khảo: KHÔNG tính vào flag_count
THOI_GIAN_CAU_TOI_DA_MS = 86_400_000 # chặn số vô lý từ trình duyệt (1 ngày)

# Mã A4 (hướng 2) được coi là ĐANG dùng AI: 1 thường xuyên, 2 thỉnh thoảng. 3 (đã từng) và 4 (chưa bao giờ) KHÔNG tính, giống hướng 1.
A4_DANG_DUNG_AI = ("1", "2")

MUC_TIEU_HUONG1 = 1000                # số form mục tiêu của hướng 1
MUC_TIEU_HUONG2 = 300                 # số người hoàn thành mục tiêu của hướng 2
ATLAS_GIOI_HAN_MB = 512               # dung lượng gói Atlas M0

RAW_EXCEL = ROOT / "data" / "raw" / "data_raw.xlsx"
PROCESSED = ROOT / "data" / "processed"

COL_RAW = "survey_form1"     # dữ liệu gốc, không sửa
COL_CLEAN = "survey_clean"   # dữ liệu đã làm sạch kèm cờ chất lượng

# Bản dữ liệu CHÍNH của báo cáo (chốt 20/11/2026): bản chặt. Khóa cũ không đổi tên.
# Notebook và script lấy bản mặc định từ đây: lay_ban(sach, config.BAN_CHINH)
BAN_CHINH = "chat"

# Độ nhạy theo phiên bản câu chữ form (quyết định 14/12): nhóm cũ nộp đến hết 5/11, nhóm mới nộp từ 20/11
CAU_CHU_CU_TRUOC = "2026-11-06"
CAU_CHU_MOI_TU = "2026-11-20"

# Tên file xuất ra cho từng bản dữ liệu (khóa nội bộ -> tên tiếng Anh)
FILE_NAME = {"chinh": "main", "chat": "strict", "rat_chat": "very_strict"}

# ---- Chấm điểm trên web (phiên 3) ----
RATING_MUC_TOI_THIEU_KAPPA = 20      # ít hơn số mục hai người cùng chấm xong này thì báo "chưa đủ dữ liệu" (có thể đổi bằng tham số khi xem)
RATING_NGUONG_LECH_GAME3 = 2         # game 3: hai người lệch từ số điểm này trở lên ở BẤT KỲ tiêu chí nào (hoặc một bên X, một bên không) thì liệt kê để thảo luận
RATING_GIAY_TOI_DA_MOT_MUC = 3600    # chặn số vô lý từ trình duyệt: thời gian chấm một mục tối đa 1 giờ

# ---- AI chấm điểm (chạy cục bộ, scripts/ai_score.py; điểm ghi vào collection ai_scores, tách hẳn khỏi điểm người chấm) ----
# Giá USD mỗi triệu token: gia_vao / gia_ra = đầu vào / đầu ra; gia_cache_ghi = ghi cache 5 phút; gia_cache_doc = đọc cache. None = chỉ in số token, không in tiền.
# Nguồn giá của claude-sonnet-5-5: bảng giá chính thức Anthropic, kiểm tra ngày 2/12/2026. Giá đổi thì sửa ở đây và ghi lại ngày kiểm tra.
# Quyết định 2/12/2026: chỉ dùng MỘT mô hình, claude-sonnet-5-5, cho mọi việc AI chấm (cần độ chính xác cao). Muốn thêm mô hình khác: khai báo ở đây rồi dùng --model.
# temperature: None = không gửi (tài liệu API: claude-sonnet-5-5 từ chối giá trị khác mặc định). Đổi sang 0 nếu API cho phép.
# ep_tool: True = ép gọi tool bằng tool_choice. Tài liệu API: claude-sonnet-5-5 từ chối tool_choice ép (lỗi 400), nên dùng tool_choice tự động + strict.
# Nếu API trả 400 vì tool_choice hoặc temperature thì code tự bỏ tham số đó và thử lại (xem src/sparkmind/ai_client.py).
AI_MODELS = {
    "claude-sonnet-5-5": {"gia_vao": 2.0, "gia_ra": 10.0, "gia_cache_ghi": 2.5, "gia_cache_doc": 0.10, "temperature": None, "ep_tool": False},
}
AI_MODEL_MAC_DINH = ("claude-sonnet-5-5",)   # mặc định chạy đúng một mô hình
AI_NGAN_SACH_USD = 5.0                 # ngân sách kế hoạch cho toàn bộ việc AI chấm (docs/decisions.md 29/11)
AI_TRAN_USD = 4.5                        # AI chấm toàn bộ: dừng khi có thể vượt số này (không bao giờ quá AI_NGAN_SACH_USD)
AI_MAX_CALLS_MAC_DINH = 100            # số lần gọi API tối đa trong MỘT lần chạy
AI_NOTE_TOI_DA = 200                   # độ dài tối đa ghi chú của AI
AI_MAX_TOKENS = 4000                   # trần token đầu ra mỗi lần gọi (gồm cả token suy nghĩ)
AI_THU_LAI_TOI_DA = 3                  # số lần thử lại khi bị giới hạn tốc độ hoặc lỗi máy chủ
AI_CHO_THU_LAI_GIAY = (2, 5, 12)       # thời gian chờ trước mỗi lần thử lại (tăng dần)

# ---- Công tắc đóng/mở (trang Cài đặt, phiên 4a) ----
HUONG2_GIA_HAN_GIO = 48              # hướng 2 đóng rồi: người ĐÃ bắt đầu (có phiên, chưa hoàn thành) vẫn làm tiếp và nộp được trong số giờ này
CAI_DAT_NHO_DEM_GIAY = 10            # server nhớ cài đặt tối đa số giây này (nhiều tiến trình vẫn thấy công tắc đổi trong ~10 giây)
CAI_DAT_THONG_BAO_TOI_DA = 300       # độ dài tối đa dòng thông báo ở đầu trang người dùng

# ---- Hướng 1 trên web (kênh thu thứ hai, ĐÓNG mặc định; mở bằng settings.huong1_web_mo) ----
HUONG1_GIOI_HAN_LAN = 40             # một địa chỉ mạng (đã băm) gửi tối đa số bài này trong HUONG1_GIOI_HAN_GIAY giây (lớp học dùng chung wifi nên không đặt thấp). Giá trị TẠM
HUONG1_GIOI_HAN_GIAY = 600
HUONG1_BODY_TOI_DA = 20_000          # byte: bài gửi lớn hơn mức này bị từ chối (HTTP 413)
HUONG1_KHOA_NOP_LAI_GIO = 24         # trình duyệt đã nộp thì không cho nộp lại trong số giờ này (chỉ chặn ở trình duyệt, xem docs/decisions.md)

# ---- Phiếu SUS (/sus, ĐÓNG mặc định; mở bằng settings.sus_mo) ----
SUS_GIOI_HAN_LAN = 40                # một địa chỉ mạng (đã băm) gửi tối đa số phiếu này trong SUS_GIOI_HAN_GIAY giây (lớp học dùng chung wifi)
SUS_GIOI_HAN_GIAY = 600
SUS_GOP_Y_TOI_DA = 500               # độ dài tối đa ô góp ý

# ---- Đồng ý tham gia (consent) ----
# Văn bản đồng ý v2 (content/consent_details_v2.md) có điều khoản gửi bài làm cho dịch vụ AI chấm và công bố bộ dữ liệu ẩn danh.
# Bản ghi KHÔNG có consent_version (hoặc giá trị lạ) được hiểu là v1; không sửa dữ liệu cũ trong database.
CONSENT_PHIEN_BAN_HIEN_TAI = "v2"      # ghi vào participants.consent_version khi người dùng đồng ý
# Bản sửa CHỮ của v2 (không đổi phạm vi đồng ý): ghi thêm vào người mới, không đụng người cũ. Đổi chữ đồng ý thì đổi hai dòng này.
CONSENT_BAN_CHU = "v2.1"
CONSENT_BAN_CHU_NGAY = "2026-12-04"
CONSENT_AI_TU_PHIEN_BAN = 2            # từ phiên bản số này trở lên (v2, v3...) mới có điều khoản gửi dữ liệu cho AI
CONSENT_FILE_CHI_TIET = "consent_details_v2.md"   # file trong content/ hiện ở màn "Xem chi tiết"
