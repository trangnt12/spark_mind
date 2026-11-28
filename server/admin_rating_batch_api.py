"""Route quản trị đợt chấm (chỉ admin): sửa danh sách người chấm và xóa đợt. Quy tắc nằm ở sparkmind/rating_batch_admin.py.

Mọi thao tác đều có CSRF (qua require_role) và ghi audit_log (người làm, tên đợt, số mục, số điểm). Không ghi nội dung bài làm.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.auth import require_role
from sparkmind import rating_batch_admin as qly
from sparkmind.audit import write_audit
from sparkmind.rating_store import COL_DOT
from sparkmind.research_store import LoiNghiepVu

router = APIRouter(prefix="/api/admin/rating")
chi_admin = require_role("admin")


class NguoiChamBody(BaseModel):
    raters: list[str] = Field(default_factory=list, max_length=20)
    xac_nhan_bo: bool = False   # true = admin đã đọc cảnh báo về người đã chấm bị bỏ


class XoaDotBody(BaseModel):
    name: str = Field(max_length=40)
    confirm: str = Field(max_length=40)   # phải gõ lại đúng tên đợt


def _chay(ham, *args):
    """Như chay_ma nhưng giữ thêm chi tiết (danh sách tên) trong phản hồi lỗi."""
    try:
        return ham(*args)
    except LoiNghiepVu as e:
        raise HTTPException(status_code=e.ma_http, detail={"code": e.noi_dung, **getattr(e, "chi_tiet", {})})


@router.put("/batches/{ten}/raters")
def sua_nguoi_cham(ten: str, body: NguoiChamBody, ctx=Depends(chi_admin)):
    kq = _chay(qly.sua_nguoi_cham, ctx["db"], ten[:40], body.raters, body.xac_nhan_bo)
    write_audit(ctx["db"], ctx["user"], "rating_raters_edit", COL_DOT, kq["name"],
                {"dot": kq["name"], "cu": kq["cu"], "moi": kq["raters"], "bo_da_cham": kq["bo_da_cham"]})
    return {"name": kq["name"], "raters": kq["raters"], "bo_da_cham": kq["bo_da_cham"]}


@router.post("/delete-batch")
def xoa_dot(body: XoaDotBody, ctx=Depends(chi_admin)):
    kq = _chay(qly.xoa_dot, ctx["db"], body.name, body.confirm)
    write_audit(ctx["db"], ctx["user"], "rating_batch_delete", COL_DOT, kq["name"],
                {"dot": kq["name"], "nhan": kq["nhan"], "so_muc": kq["so_muc"], "so_diem": kq["so_diem"]})
    return kq
