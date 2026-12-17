"""Đóng băng dữ liệu: đọc MongoDB (CHỈ ĐỌC), áp mốc cắt (giờ Việt Nam), ghi vào outputs/freeze/ kèm manifest.

  python scripts/freeze_data.py --source h1 --cutoff "2026-12-17 17:07"           # bản chính thức, đã chạy 17/12
  python scripts/freeze_data.py --source h2 --cutoff "2026-12-22 23:59"           # chạy thật ngày 31/12
  python scripts/freeze_data.py --source h1 --cutoff "2026-12-17 17:07" --thu     # chạy thử (thư mục có chữ TEST_)

Chạy trước mốc cắt thì bản tự được đánh dấu KHÔNG chính thức. Không ghi gì vào database, không ghi đè bản cũ.
File trong outputs/ không lên GitHub. Không chứa email, IP (hướng 2 có mã tham gia).
"""
import argparse
import json
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, freeze, freeze_load, nguon
from sparkmind.cleaning import clean, gan_co_trung_mau
from sparkmind.db import lay_db
from sparkmind.loaders import doc_excel


def thong_ke_h1(thu_muc) -> dict:
    """Số dòng 3 bản, theo nguồn, và so với file Excel cũ (nếu máy có)."""
    df = freeze_load.doc_h1(thu_muc)
    sach = gan_co_trung_mau(clean(df))
    kq = {"so_dong_ban": nguon.so_dong_cac_ban(sach), "theo_nguon": df["nguon"].value_counts().to_dict(),
          "so_form_trung_mau": int(sach["trung_mau"].sum())}
    if config.RAW_EXCEL.exists():
        cu = doc_excel()
        chung = cu["_id"].isin(df["_id"])
        kq["so_voi_excel"] = {"excel": len(cu), "excel_co_trong_ban": int(chung.sum()),
                              "them_ngoai_excel": int((~df["_id"].isin(cu["_id"])).sum()),
                              "thu_tu_khop": df["_id"][df["_id"].isin(cu["_id"])].tolist() == cu["_id"][chung].tolist()}
    return kq


def thong_ke_h2(thu_muc) -> dict:
    """Số người theo nhãn, số người đã hoàn thành, số người đủ điều kiện kiểm chứng ngoài mẫu."""
    nguoi = freeze_load.doc_bang(thu_muc, "participants")
    nhan = [d.get("data_label") or config.NHAN_MAC_DINH for d in nguoi]
    return {"theo_nhan": {n: nhan.count(n) for n in sorted(set(nhan))},
            "da_hoan_thanh": sum(1 for d in nguoi if d.get("completed_at")),
            "du_dieu_kien_kiem_chung": len(freeze_load.doc_nguoi_h2(thu_muc))}


def tham_so(argv=None):
    p = argparse.ArgumentParser(description="Đóng băng dữ liệu (chỉ đọc MongoDB)")
    p.add_argument("--source", required=True, choices=("h1", "h2"))
    p.add_argument("--cutoff", required=True, help='"YYYY-MM-DD HH:MM" giờ Việt Nam, tính cả phút đó')
    p.add_argument("--thu", action="store_true", help="chạy thử, không phải bản chính thức")
    return p.parse_args(argv)


def main(argv=None, db=None, goc=freeze.THU_MUC) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = tham_so(argv)
    thu_muc = freeze.dong_bang(db if db is not None else lay_db(), a.source, a.cutoff, goc, a.thu)
    m = freeze_load.doc_manifest(thu_muc)
    m.update(thong_ke_h1(thu_muc) if a.source == "h1" else thong_ke_h2(thu_muc))
    (thu_muc / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(m, ensure_ascii=False, indent=2))
    if not m["chinh_thuc"]:
        print("LƯU Ý: đây là bản CHẠY THỬ, không dùng cho đề án.")
    print(f"Đã lưu bản đóng băng: {thu_muc}")


if __name__ == "__main__":
    main()
