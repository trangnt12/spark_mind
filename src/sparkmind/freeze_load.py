"""Đọc lại bản đóng băng và kiểm tra SHA-256 (không kết nối MongoDB)."""
import hashlib
import json
from pathlib import Path

import pandas as pd
from bson import json_util

from . import config, h2_export


def doc_manifest(thu_muc) -> dict:
    duong = Path(thu_muc) / "manifest.json"
    if not duong.exists():
        raise FileNotFoundError(f"Không thấy manifest.json trong {thu_muc}")
    return json.loads(duong.read_text(encoding="utf-8"))


def doc_bang(thu_muc, ten: str) -> list:
    """Một bảng của bản đóng băng. File bị sửa hay thiếu dòng thì báo lỗi, không đọc tiếp."""
    tep = f"{ten}.jsonl"
    du_lieu = (Path(thu_muc) / tep).read_bytes()
    if hashlib.sha256(du_lieu).hexdigest() != doc_manifest(thu_muc)["tep"][tep]["sha256"]:
        raise ValueError(f"SHA-256 của {tep} không khớp manifest: file đã bị đổi sau khi đóng băng")
    return [json_util.loads(dong) for dong in du_lieu.decode("utf-8").split("\n") if dong]


def doc_nguoi_h2(thu_muc) -> list:
    """Người hướng 2 đủ điều kiện (nhãn that, đã hoàn thành, đang dùng AI) từ bản đóng băng h2."""
    if doc_manifest(thu_muc)["nguon"] != "h2":
        raise ValueError("Cần bản đóng băng h2")
    that = lambda ten: [d for d in doc_bang(thu_muc, ten) if d.get("data_label") in (config.NHAN_MAC_DINH, None)]
    hanh_vi = {d["participant_id"]: d for d in that("behavior_answers")}
    tu_cham = {d["participant_id"]: d for d in that("self_assessment")}
    return h2_export.loc_nguoi(that("participants"), hanh_vi, tu_cham)


def doc_h1(thu_muc) -> pd.DataFrame:
    """Bảng gốc hướng 1 từ bản đóng băng, cùng dạng với loaders.doc_excel (đưa thẳng vào cleaning.clean)."""
    nguon = doc_manifest(thu_muc)["nguon"]
    if nguon != "h1":
        raise ValueError(f"Cần bản đóng băng h1, đây là bản {nguon}")
    df = pd.DataFrame(doc_bang(thu_muc, config.COL_RAW))
    df["thoi_gian"] = pd.to_datetime(df["thoi_gian"])
    return df
