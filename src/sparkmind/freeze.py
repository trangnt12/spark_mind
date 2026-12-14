"""Tạo BẢN ĐÓNG BĂNG dữ liệu từ MongoDB (CHỈ ĐỌC): áp mốc cắt theo giờ Việt Nam và giữ thứ tự thời gian.

Mỗi bản là một thư mục gồm các file .jsonl (mỗi dòng một bản ghi) và manifest.json (số dòng, mốc cắt, SHA-256,
thời điểm chạy). Đọc lại bản đóng băng ở freeze_load.py.
"""
import hashlib
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bson import json_util

from . import config
from .freeze_h2 import doc_h2
from .columns import RAW_KEYS

THU_MUC = config.ROOT / "outputs" / "freeze"
DINH_DANG = 1                          # phiên bản định dạng bản đóng băng
LECH_VN = timedelta(hours=7)


def gio_vn_hien_tai() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None) + LECH_VN


def het_moc(chuoi: str) -> datetime:
    """"YYYY-MM-DD HH:MM" (giờ VN) -> mốc ngay SAU phút đó: bản ghi có giờ < mốc này được giữ (tính cả phút cuối)."""
    return datetime.strptime(chuoi, "%Y-%m-%d %H:%M") + timedelta(minutes=1)


def doc_h1(db, moc: datetime) -> tuple:
    """survey_form1 (giờ VN). Trả ({tên bảng: danh sách theo thời gian}, số bản ghi bị bỏ vì sau mốc)."""
    cot = [*RAW_KEYS, "nguon", "_id"]
    tat_ca = list(db[config.COL_RAW].find({}, {c: 1 for c in cot}))
    giu = [d for d in tat_ca if d.get("thoi_gian") is not None and d["thoi_gian"] < moc]
    giu.sort(key=lambda d: (d["thoi_gian"], str(d["_id"])))       # trùng giờ thì xếp theo _id cho ổn định
    docs = [{c: d.get(c) for c in cot} for d in giu]
    return {config.COL_RAW: docs}, len(tat_ca) - len(docs)


def _ghi_bang(thu_muc: Path, ten: str, docs: list) -> dict:
    """Ghi một bảng ra .jsonl (xuống dòng kiểu Unix để SHA-256 không đổi giữa các máy)."""
    chu = "".join(json_util.dumps(d, ensure_ascii=False) + "\n" for d in docs)
    du_lieu = chu.encode("utf-8")
    (thu_muc / f"{ten}.jsonl").write_bytes(du_lieu)
    return {"so_dong": len(docs), "sha256": hashlib.sha256(du_lieu).hexdigest()}


def _ma_git() -> str:
    """Mã commit đang chạy (để biết bản code nào đã tạo file). Không có git thì để trống."""
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _manifest(db, nguon: str, moc_chu: str, chay_luc: datetime, chay_thu: bool) -> dict:
    """Chỉ là "chính thức" khi không phải chạy thử VÀ đã qua mốc cắt (trước mốc thì dữ liệu chưa đủ)."""
    return {"dinh_dang": DINH_DANG, "nguon": nguon, "moc_cat_gio_vn": moc_chu,
            "chay_luc_gio_vn": chay_luc.isoformat(timespec="seconds"),
            "chinh_thuc": not chay_thu and chay_luc >= het_moc(moc_chu),
            "database": db.name, "git_commit": _ma_git()}


def dong_bang(db, nguon: str, moc_chu: str, goc: Path = THU_MUC, chay_thu: bool = False,
              chay_luc: datetime | None = None) -> Path:
    """Đóng băng hướng 1 ("h1") hoặc hướng 2 ("h2"). Trả thư mục vừa tạo; không bao giờ ghi đè bản cũ."""
    if nguon not in ("h1", "h2"):
        raise ValueError("source phải là h1 hoặc h2")
    moc, chay_luc = het_moc(moc_chu), chay_luc or gio_vn_hien_tai()
    bang, bo = doc_h1(db, moc) if nguon == "h1" else doc_h2(db, moc - LECH_VN)
    m = _manifest(db, nguon, moc_chu, chay_luc, chay_thu)
    ten = f"{'' if m['chinh_thuc'] else 'TEST_'}{nguon}_{moc_chu[:10].replace('-', '')}_{chay_luc:%Y%m%d_%H%M%S}"
    thu_muc = Path(goc) / ten
    thu_muc.mkdir(parents=True, exist_ok=False)
    m["tep"] = {f"{t}.jsonl": _ghi_bang(thu_muc, t, d) for t, d in bang.items()}
    m["so_bo_sau_moc"] = bo
    (thu_muc / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    return thu_muc
