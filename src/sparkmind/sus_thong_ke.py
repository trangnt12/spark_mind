"""Thống kê và xuất CSV phiếu SUS theo nhãn dữ liệu. Chỉ ĐỌC. Dùng cho trang quản trị và scripts/sus_report.py."""
import csv
import io
import statistics

from .admin_view import _chong_cong_thuc
from .sus_store import CAU, COL_SUS

NHAN_XEM = ("that", "thu")


def doc_phieu(db, nhan: str) -> list:
    """Mọi phiếu của một nhãn, mới nhất trước."""
    return list(db[COL_SUS].find({"data_label": nhan}, {"_id": 0}).sort("gui_luc", -1))


def _tom_tat(diem: list) -> dict:
    """Số phiếu, trung bình, độ lệch chuẩn (mẫu, n−1), trung vị, nhỏ nhất, lớn nhất. Chưa đủ phiếu thì None."""
    co = bool(diem)
    return {"so_phieu": len(diem),
            "trung_binh": round(statistics.fmean(diem), 2) if co else None,
            "do_lech_chuan": round(statistics.stdev(diem), 2) if len(diem) > 1 else None,
            "trung_vi": statistics.median(diem) if co else None,
            "nho_nhat": min(diem) if co else None, "lon_nhat": max(diem) if co else None}


def _bai_tra_loi(p: dict, ten_vai_tro: dict) -> dict:
    """Một phiếu để hiện trong bảng và khung chi tiết (không có ID)."""
    return {"gui_luc": p["gui_luc"].isoformat(), "nhom_doi_tuong": ten_vai_tro.get(p["nhom_doi_tuong"], p["nhom_doi_tuong"]),
            "diem_sus": p["diem_sus"], "nguon": p["nguon"], "gop_y": p.get("gop_y", ""), "tra_loi": {c: p[c] for c in CAU}}


def thong_ke(db, nhan: str, form: dict) -> dict:
    """Số liệu tổng hợp và từng phiếu (mới nhất trước), kèm chữ câu hỏi để đọc được."""
    ds = doc_phieu(db, nhan)
    cau = [{"id": c["id"], "chu": c["chu"],
            "trung_binh": round(statistics.fmean(p[c["id"]] for p in ds), 2) if ds else None}
           for c in form["phan_2"]["nhan_dinh"]]
    vai_tro = [{"chu": v["chu"], "so_phieu": sum(p["nhom_doi_tuong"] == v["ma"] for p in ds)}
               for v in form["phan_1"]["lua_chon"]]
    ten_vai_tro = {v["ma"]: v["chu"] for v in form["phan_1"]["lua_chon"]}
    return {"nhan": nhan, **_tom_tat([p["diem_sus"] for p in ds]), "cau": cau, "vai_tro": vai_tro,
            "phieu": [_bai_tra_loi(p, ten_vai_tro) for p in ds], "thang": form["phan_2"]["thang"],
            "cau_1": form["phan_1"]["cau"], "cau_3": form["phan_3"]["cau"]}


def tao_csv(db, nhan: str, form: dict) -> str:
    """CSV mỗi phiếu một dòng, cũ nhất trước. KHÔNG có cột ID hay cột nhận dạng nào."""
    ten_vai_tro = {v["ma"]: v["chu"] for v in form["phan_1"]["lua_chon"]}
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["gui_luc_utc", "nhom_doi_tuong", *CAU, "diem_sus", "gop_y", "nguon", "data_label"])
    for p in reversed(doc_phieu(db, nhan)):
        dong = [p["gui_luc"].isoformat(), ten_vai_tro.get(p["nhom_doi_tuong"], p["nhom_doi_tuong"]),
                *[p[c] for c in CAU], p["diem_sus"], p.get("gop_y"), p["nguon"], p["data_label"]]
        w.writerow([_chong_cong_thuc(v) for v in dong])
    return out.getvalue()
