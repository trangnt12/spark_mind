"""Phiên bản văn bản đồng ý (consent_version) của người tham gia.

Chỉ ĐỌC: không sửa bản ghi cũ. consent_version là bản lúc tham gia; xác nhận lại ghi riêng ở consent_reconfirmed. Bản ghi thiếu trường hoặc giá trị lạ được hiểu là v1 (chưa có điều khoản AI).
"""
import re

from . import config

V1 = "v1"
# Giá trị của consent_reconfirmed.guardian (chỉ ghi cho người dưới 18 tuổi)
GUARDIAN_KHAI = "khai bởi người tham gia, chưa có xác nhận trực tiếp của phụ huynh"
GUARDIAN_TRUC_TIEP = "phụ huynh xác nhận trực tiếp"   # chỉ ghi bởi reconfirm_consent.py --codes-file


def so_phien_ban(gia_tri) -> int:
    """'v2' -> 2. Thiếu, rỗng hoặc sai dạng -> 1 (bản cũ)."""
    m = re.fullmatch(r"v(\d{1,3})", gia_tri) if isinstance(gia_tri, str) else None
    return int(m.group(1)) if m else 1


def phien_ban(nguoi: dict | None) -> str:
    """Phiên bản consent của một bản ghi participants, dạng 'v1', 'v2'... (thiếu = v1)."""
    return f"v{so_phien_ban((nguoi or {}).get('consent_version'))}"


def phien_ban_xac_nhan_lai(nguoi: dict | None) -> int:
    """Số phiên bản trong consent_reconfirmed (xác nhận lại sau này). 0 = chưa xác nhận lại."""
    xn = (nguoi or {}).get("consent_reconfirmed")
    return so_phien_ban(xn.get("version")) if isinstance(xn, dict) else 0


def co_dieu_khoan_ai(nguoi: dict | None) -> bool:
    """Người này đã đồng ý bản có điều khoản gửi dữ liệu cho dịch vụ AI chưa (lúc tham gia HOẶC khi xác nhận lại).
    Không có bản ghi = chưa (an toàn)."""
    if not nguoi:
        return False
    cao_nhat = max(so_phien_ban(nguoi.get("consent_version")), phien_ban_xac_nhan_lai(nguoi))
    return cao_nhat >= config.CONSENT_AI_TU_PHIEN_BAN
