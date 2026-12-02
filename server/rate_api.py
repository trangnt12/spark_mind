"""Route của người chấm (/api/rate/*): chỉ thấy BÀI trong đợt được giao và điểm của chính mình. Rater chấm được; admin xem thử trang chủ, hướng dẫn, danh sách bài (rỗng); viewer thì không.

Mọi trường trả ra qua danh sách trắng (rating_store.muc_cho_nguoi_cham): không participant_id, email, IP, cờ, nhãn dữ liệu, điểm người kia, điểm AI.
Có giới hạn tốc độ theo tài khoản (trong bộ nhớ server).
"""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from server.auth import chay_ma, loi, require_role
from server.content_api import bo_ghi_chu
from sparkmind import rater_home, rating_bai, rating_content, rating_store
from sparkmind.security import GioiHanTocDo

router = APIRouter(prefix="/api/rate")
chi_nguoi_cham = require_role("rater")
nguoi_cham_hoac_admin = require_role("rater", "admin")   # trang chủ và hướng dẫn: admin xem thử được (chỉ thấy dữ liệu của chính mình), viewer thì không
gioi_han_doc = GioiHanTocDo(toi_da=240, giay=60)
gioi_han_ghi = GioiHanTocDo(toi_da=60, giay=60)


def _gioi_han(bo_dem: GioiHanTocDo, quyen=chi_nguoi_cham):
    """Dependency phụ thuộc require_role (nên vẫn được test quét route công nhận), chặn 429 khi vượt tốc độ."""
    def kiem_tra(request: Request, ctx=Depends(quyen)) -> dict:
        khoa = str(ctx["user"]["_id"])
        if not bo_dem.cho_phep(khoa):
            raise loi(429, "rate_limited", headers={"Retry-After": str(bo_dem.giay_phai_cho(khoa))})
        return ctx
    kiem_tra._la_kiem_quyen = True
    return kiem_tra


doc, ghi = _gioi_han(gioi_han_doc), _gioi_han(gioi_han_ghi)
doc_chung, ghi_chung = _gioi_han(gioi_han_doc, nguoi_cham_hoac_admin), _gioi_han(gioi_han_ghi, nguoi_cham_hoac_admin)


class MucBody(BaseModel):
    item_code: str = Field(max_length=20)
    diem: dict = Field(max_length=10)
    ghi_chu: str = Field(default="", max_length=1000)
    group_note: str = Field(default="", max_length=2000)   # lý do khi chọn nhóm H; giới hạn thật (5–200) kiểm ở rating_content.ly_do_h
    thoi_gian_cham_giay: int = Field(default=0, ge=0, le=86400)


class BaiBody(BaseModel):
    muc: list[MucBody] = Field(max_length=60)


class DiemBody(BaseModel):
    diem: dict = Field(max_length=10)
    ghi_chu: str = Field(default="", max_length=1000)
    group_note: str = Field(default="", max_length=2000)
    thoi_gian_cham_giay: int = Field(default=0, ge=0, le=86400)


@router.get("/guide")
def huong_dan(ctx=Depends(doc)):
    """Hướng dẫn chấm (từ content/rating_guide.json)."""
    return rating_content.huong_dan()


@router.get("/home")
def trang_chu(ctx=Depends(doc_chung)):
    """Trang chủ: tiến độ từng phần và thống kê CÁ NHÂN của người gọi (không có số liệu của ai khác)."""
    return rater_home.trang_chu(ctx["db"], ctx["user"])


@router.get("/rater-guide")
def huong_dan_nguoi_cham(ctx=Depends(doc_chung)):
    """Chữ trang Hướng dẫn (content/rater_guide.json) kèm bảng nhóm và bảng mốc lấy từ rating_guide.json (một nguồn duy nhất)."""
    return {"huong_dan": bo_ghi_chu(rating_content.huong_dan_nguoi_cham()), "bang": bo_ghi_chu(rating_content.huong_dan())}


@router.post("/guide-seen")
def da_xem_huong_dan(ctx=Depends(ghi_chung)):
    """Ghi nhớ theo tài khoản: đã xem hướng dẫn."""
    return rater_home.danh_dau_da_xem(ctx["db"], ctx["user"])


@router.get("/bai")
def danh_sach_bai(ctx=Depends(doc_chung)):
    """Danh sách bài của người gọi (không có nội dung) kèm tiến độ. Admin xem thử thì danh sách rỗng."""
    if ctx["user"]["role"] != "rater":
        return rating_bai.RONG
    return rating_bai.danh_sach_bai(ctx["db"], ctx["user"]["username"])


@router.get("/bai/{bai_ma}")
def mot_bai(bai_ma: str, ctx=Depends(doc_chung)):
    """Nội dung một bài (các mục Phần 1 rồi Phần 2) và điểm của CHÍNH người gọi."""
    if ctx["user"]["role"] != "rater":
        raise loi(404, "bai_khong_co")   # admin không được giao bài nên không có gì để xem
    return chay_ma(rating_bai.lay_bai, ctx["db"], ctx["user"]["username"], bai_ma[:20])


@router.put("/bai/{bai_ma}")
def luu_bai(bai_ma: str, body: BaiBody, ctx=Depends(ghi)):
    """Lưu điểm các mục đã đổi của một bài (hoặc ghi hết, hoặc không ghi gì). Trả trạng thái bài và bài chưa xong kế tiếp."""
    return chay_ma(rating_bai.luu_bai, ctx["db"], ctx["user"]["username"], bai_ma[:20], [m.model_dump() for m in body.muc])


@router.put("/items/{item_code}/rating")
def luu(item_code: str, body: DiemBody, ctx=Depends(ghi)):
    return chay_ma(rating_store.luu_diem, ctx["db"], ctx["user"]["username"], item_code[:20], body.diem, body.ghi_chu, body.thoi_gian_cham_giay, body.group_note)
