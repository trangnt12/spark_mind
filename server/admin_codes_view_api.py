"""GET /api/admin/codes/{id}/answers: xem câu trả lời của người dùng ứng với MỘT mã tham gia. CHỈ ADMIN (không viewer, không người chấm, không công khai).

Riêng tư: dữ liệu qua danh sách trắng (sparkmind/admin_code_answers.py), không participant_id, email, số điện thoại, IP, tên.
Mỗi lần xem ghi audit_log (ai, xem mã nào, lúc nào); KHÔNG ghi nội dung câu trả lời. Có giới hạn tốc độ theo tài khoản.
"""
from fastapi import APIRouter, Depends

from server.auth import chay_ma, loi, require_role
from sparkmind import admin_code_answers
from sparkmind.admin_view import che_bi_mat
from sparkmind.audit import write_audit
from sparkmind.security import GioiHanTocDo

router = APIRouter(prefix="/api/admin/codes")
chi_admin = require_role("admin")
gioi_han_xem = GioiHanTocDo(toi_da=60, giay=60)


def _admin_co_gioi_han(ctx=Depends(chi_admin)) -> dict:
    """Dependency kiểm quyền admin rồi giới hạn tốc độ theo tài khoản (đọc dữ liệu cá nhân nên không để quét hàng loạt)."""
    khoa = str(ctx["user"]["_id"])
    if not gioi_han_xem.cho_phep(khoa):
        raise loi(429, "rate_limited", headers={"Retry-After": str(gioi_han_xem.giay_phai_cho(khoa))})
    return ctx


_admin_co_gioi_han._la_kiem_quyen = True   # để bài test quét route nhận ra đây là kiểm quyền


@router.get("/{id_ma}/answers")
def cau_tra_loi_cua_ma(id_ma: str, ctx=Depends(_admin_co_gioi_han)):
    """Câu trả lời form B, C1–C5, game 1–3, nhãn dữ liệu và cờ của người dùng mã này."""
    du_lieu, ma_doc = chay_ma(admin_code_answers.xem_theo_ma, ctx["db"], id_ma[:40])
    write_audit(ctx["db"], ctx["user"], "code_answers_view", "access_codes", ma_doc["_id"], {"ma_che": che_bi_mat(ma_doc["code"], "viewer")})
    return du_lieu
