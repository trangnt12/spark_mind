"""Phiên bản văn bản đồng ý (consent_version) của người tham gia.

Chỉ ĐỌC: không sửa bản ghi cũ. Bản ghi thiếu trường hoặc giá trị lạ được hiểu là v1 (chưa có điều khoản AI).
"""
import re

from . import config

V1 = "v1"


def so_phien_ban(gia_tri) -> int:
    """'v2' -> 2. Thiếu, rỗng hoặc sai dạng -> 1 (bản cũ)."""
    m = re.fullmatch(r"v(\d{1,3})", gia_tri) if isinstance(gia_tri, str) else None
    return int(m.group(1)) if m else 1


def phien_ban(nguoi: dict | None) -> str:
    """Phiên bản consent của một bản ghi participants, dạng 'v1', 'v2'... (thiếu = v1)."""
    return f"v{so_phien_ban((nguoi or {}).get('consent_version'))}"


def co_dieu_khoan_ai(nguoi: dict | None) -> bool:
    """Người này đã đồng ý bản có điều khoản gửi dữ liệu cho dịch vụ AI chưa. Không có bản ghi = chưa (an toàn)."""
    return bool(nguoi) and so_phien_ban(nguoi.get("consent_version")) >= config.CONSENT_AI_TU_PHIEN_BAN
