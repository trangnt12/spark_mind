"""Trang quản trị mục SUS (/api/admin/sus): admin và viewer đều xem và xuất CSV. CHỈ ĐỌC, không có đường sửa hay xóa."""
from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from server.auth import loi, require_role
from sparkmind import sus_store, sus_thong_ke
from sparkmind.audit import write_audit

router = APIRouter(prefix="/api/admin/sus")
xem_duoc = require_role("admin", "viewer")


def _kiem_nhan(nhan: str) -> str:
    if nhan not in sus_thong_ke.NHAN_XEM:
        raise loi(422, "nhan_khong_hop_le")
    return nhan


@router.get("")
def xem(nhan: str = "that", ctx=Depends(xem_duoc)):
    return sus_thong_ke.thong_ke(ctx["db"], _kiem_nhan(nhan), sus_store.doc_form())


@router.get("/export.csv")
def xuat(nhan: str = "that", ctx=Depends(xem_duoc)):
    """Xuất CSV (không cột nhận dạng), có ghi nhật ký như các lần xuất khác."""
    noi_dung = sus_thong_ke.tao_csv(ctx["db"], _kiem_nhan(nhan), sus_store.doc_form())
    write_audit(ctx["db"], ctx["user"], "data_export", sus_store.COL_SUS, None, {"nhan": nhan})
    return Response("﻿" + noi_dung, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="sus_{nhan}_{date.today().isoformat()}.csv"'})
