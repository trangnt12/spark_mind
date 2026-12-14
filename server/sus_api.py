"""Phiếu SUS cho người dùng: trang /sus, trạng thái mở/đóng, nội dung phiếu và nhận bài.

- Công tắc settings.sus_mo tắt (mặc định) thì /api/sus/noi-dung và /api/sus/submit trả 423.
- Không thu họ tên, email, IP, mã tham gia. Giới hạn tốc độ đếm theo IP đã băm, chỉ trong bộ nhớ.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from server.content_api import bo_ghi_chu
from server.research import lay_db_nghien_cuu, lay_ip
from sparkmind import config, settings_store, sus_store
from sparkmind.security import GioiHanTocDo, bam_ip

router = APIRouter()
gioi_han_gui = GioiHanTocDo(toi_da=config.SUS_GIOI_HAN_LAN, giay=config.SUS_GIOI_HAN_GIAY)
Diem = Field(ge=1, le=5, strict=True)   # chỉ nhận số nguyên thật 1–5 (không nhận "3" hay true)


class SusBody(BaseModel):
    """Bài gửi. Khóa lạ (ví dụ email, mã tham gia) bị từ chối."""
    model_config = ConfigDict(extra="forbid")
    nhom_doi_tuong: Literal["thcs", "thpt", "sinh_vien", "khac"]
    c2_1: int = Diem
    c2_2: int = Diem
    c2_3: int = Diem
    c2_4: int = Diem
    c2_5: int = Diem
    c2_6: int = Diem
    c2_7: int = Diem
    c2_8: int = Diem
    c2_9: int = Diem
    c2_10: int = Diem
    gop_y: str = Field(default="", max_length=config.SUS_GOP_Y_TOI_DA)
    src: str = Field(default="", max_length=20)   # "ket_qua" = đi từ trang kết quả
    thu: bool = False                             # đường dẫn thử (/sus?thu=1): phiếu gán nhãn "thu"


def dang_mo(db) -> bool:
    return settings_store.lay_cai_dat(db)["sus_mo"]


def yeu_cau_mo(db=Depends(lay_db_nghien_cuu)) -> None:
    if not dang_mo(db):
        raise HTTPException(status_code=423, detail=sus_store.doc_form()["chua_mo"])


def kiem_toc_do(request: Request) -> None:
    """Một địa chỉ mạng gửi quá nhiều phiếu trong ít phút thì chặn (429). Không lưu IP."""
    try:
        khoa = bam_ip(lay_ip(request))
    except RuntimeError:
        raise HTTPException(status_code=500, detail="Server chưa cấu hình xong.")
    if not gioi_han_gui.cho_phep(khoa):
        cho = gioi_han_gui.giay_phai_cho(khoa)
        raise HTTPException(status_code=429, headers={"Retry-After": str(cho)}, detail="Gửi quá nhiều lần, vui lòng đợi một lúc.")


@router.get("/sus", include_in_schema=False)
def trang_sus():
    """Khung trang (web/sus.html), không chứa câu hỏi."""
    return FileResponse(config.ROOT / "web" / "sus.html", headers={"Cache-Control": "no-cache"})


@router.get("/api/sus/status")
def trang_thai(db=Depends(lay_db_nghien_cuu)):
    """Phiếu đang mở hay đóng, kèm chữ cho dòng liên kết ở trang kết quả và thông báo đóng."""
    form = sus_store.doc_form()
    return {"mo": dang_mo(db), "lien_ket": form["lien_ket"], "chua_mo": form["chua_mo"]}


@router.get("/api/sus/noi-dung", dependencies=[Depends(yeu_cau_mo)])
def noi_dung():
    return {**bo_ghi_chu(sus_store.doc_form()), "gop_y_toi_da": config.SUS_GOP_Y_TOI_DA}


@router.post("/api/sus/submit", dependencies=[Depends(yeu_cau_mo), Depends(kiem_toc_do)])
def gui_phieu(body: SusBody, db=Depends(lay_db_nghien_cuu)):
    sus_store.luu(db, body.model_dump())
    return {"ok": True}   # không trả điểm cho người làm
