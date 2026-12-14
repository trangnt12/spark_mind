"""Chạy riêng phần phân tích hướng 2 (Q1, kappa, độ nhạy, thời gian, điểm game) từ các bản đóng băng.

  python scripts/analyze_h2.py --h2 outputs/freeze/<bản h2> --du-lieu outputs/freeze/<bản h1>

reproduce_all.py --h2 cũng gọi phần này. Không đọc hay ghi MongoDB. Bảng Markdown ghi vào outputs/h2_analysis/
(hoặc --out); bản đóng băng chạy thử thì thư mục có chữ TEST_.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, freeze_load, h2_report, nguon


def la_chinh_thuc(*cac_ban) -> bool:
    """Mọi bản đóng băng được đưa vào đều chính thức."""
    return all(freeze_load.doc_manifest(b)["chinh_thuc"] for b in cac_ban if b)


def mo_ta_h1(du_lieu) -> str:
    if not du_lieu:
        return "file Excel gốc (không phải bản đóng băng)"
    m = freeze_load.doc_manifest(du_lieu)
    loai = "chính thức" if m["chinh_thuc"] else "CHẠY THỬ"
    return f"bản đóng băng mốc {m['moc_cat_gio_vn']} ({loai})"


def chay(h2: Path, du_lieu, out: Path, t12: Path | None = None) -> list:
    return h2_report.xuat(h2, nguon.sach_hop_le(du_lieu), out, mo_ta_h1(du_lieu), t12)


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Phân tích hướng 2 từ bản đóng băng")
    p.add_argument("--h2", type=Path, required=True)
    p.add_argument("--du-lieu", type=Path, help="bản đóng băng h1 (mặc định: file Excel gốc)")
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    dau = "" if la_chinh_thuc(a.h2, a.du_lieu) else "TEST_"
    out = a.out or config.ROOT / "outputs" / "h2_analysis" / f"{dau}{datetime.now():%Y%m%d_%H%M%S}"
    for f in chay(a.h2, a.du_lieu, out.resolve()):
        print(f)


if __name__ == "__main__":
    main()
