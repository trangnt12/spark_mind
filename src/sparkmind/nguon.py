"""Chọn NGUỒN dữ liệu hướng 1 và THƯ MỤC ghi kết quả cho notebook và script.

Mặc định (không đặt gì) giữ như cũ: đọc Excel, ghi vào outputs/, models/, data/processed.
Đặt biến môi trường thì đổi (scripts/reproduce_all.py dùng cách này):
  SPARKMIND_DU_LIEU = thư mục bản đóng băng h1
  SPARKMIND_KET_QUA = thư mục riêng cho tables/, figures/, models/, data/ (không đụng mô hình đang chạy trên web)
"""
import argparse
import os
from pathlib import Path

from . import config, freeze_load
from .cleaning import clean, lay_ban, VERSIONS
from .db import lay_db
from .loaders import doc_excel, doc_goc_mongo

ENV_DU_LIEU, ENV_KET_QUA = "SPARKMIND_DU_LIEU", "SPARKMIND_KET_QUA"


def duong_dong_bang(duong=None):
    """Tham số được ưu tiên, rồi tới biến môi trường. None = không dùng bản đóng băng."""
    return duong or os.environ.get(ENV_DU_LIEU) or None


def du_lieu_h1(duong=None, nguon: str = "excel"):
    """Bảng gốc hướng 1: bản đóng băng nếu có; không thì 'excel' (mặc định) hoặc 'mongo'."""
    duong = duong_dong_bang(duong)
    if duong:
        return freeze_load.doc_h1(duong)
    return doc_excel() if nguon == "excel" else doc_goc_mongo(lay_db())


def _thu_muc(mac_dinh: Path, ten: str) -> Path:
    goc = os.environ.get(ENV_KET_QUA)
    duong = Path(goc) / ten if goc else mac_dinh
    duong.mkdir(parents=True, exist_ok=True)
    return duong


def thu_muc_bang() -> Path:
    return _thu_muc(config.ROOT / "outputs" / "tables", "tables")


def thu_muc_hinh() -> Path:
    return _thu_muc(config.ROOT / "outputs" / "figures", "figures")


def thu_muc_mo_hinh() -> Path:
    return _thu_muc(config.ROOT / "models", "models")


def thu_muc_du_lieu_sach() -> Path:
    return _thu_muc(config.PROCESSED, "data")


def so_dong_cac_ban(sach) -> dict:
    """{khóa bản: số dòng} của bảng đã làm sạch."""
    return {ban: int(len(lay_ban(sach, ban))) for ban in VERSIONS}


def so_dong_ky_vong(duong=None):
    """Số dòng 3 bản ghi trong manifest của bản đóng băng; None nếu không dùng bản đóng băng."""
    duong = duong_dong_bang(duong)
    return freeze_load.doc_manifest(duong).get("so_dong_ban") if duong else None


def kiem_tra_so_dong(sach, duong=None) -> dict:
    """In và trả số dòng 3 bản; dùng bản đóng băng thì phải khớp manifest (lệch là code làm sạch đã đổi)."""
    thuc, can = so_dong_cac_ban(sach), so_dong_ky_vong(duong)
    if can and thuc != can:
        raise AssertionError(f"Số dòng 3 bản {thuc} khác manifest {can}")
    print(f"Số dòng 3 bản: {thuc}" + (" (khớp manifest)" if can else " (không dùng bản đóng băng)"))
    return thuc


def thong_tin_dong_bang(duong=None) -> dict:
    """Ghi vào meta của mô hình: mốc cắt và SHA-256 dữ liệu đã học. Rỗng nếu không dùng bản đóng băng."""
    duong = duong_dong_bang(duong)
    if not duong:
        return {}
    m = freeze_load.doc_manifest(duong)
    return {"du_lieu_dong_bang": {"moc_cat_gio_vn": m["moc_cat_gio_vn"], "chinh_thuc": m["chinh_thuc"],
                                  "sha256": m["tep"][f"{config.COL_RAW}.jsonl"]["sha256"]}}


def tham_so_huan_luyen(mo_ta: str, argv=None) -> argparse.Namespace:
    """Tham số chung của các script huấn luyện; không truyền gì thì như cũ (Excel -> models/)."""
    p = argparse.ArgumentParser(description=mo_ta)
    p.add_argument("--du-lieu", help="thư mục bản đóng băng h1 (mặc định: file Excel gốc)")
    p.add_argument("--out", type=Path, help="thư mục mô hình (mặc định: models/)")
    return p.parse_args(argv)


def sach_hop_le(duong=None):
    """Đọc và làm sạch dữ liệu hướng 1 theo nguồn đã chọn."""
    return clean(du_lieu_h1(duong))
