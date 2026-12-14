"""In số liệu SUS để trích vào báo cáo (tái lập bằng một lệnh). Chỉ ĐỌC.

Chạy:  python scripts/sus_report.py            (phiếu thật)
       python scripts/sus_report.py --nhan thu (phiếu thử)
"""
import argparse

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import sus_store, sus_thong_ke
from sparkmind.db import lay_db


def in_bao_cao(kq: dict) -> None:
    """In số tổng hợp, trung bình từng câu và số phiếu theo vai trò (không in góp ý)."""
    print(f"SUS, nhãn '{kq['nhan']}': {kq['so_phieu']} phiếu")
    for ten in ("trung_binh", "do_lech_chuan", "trung_vi", "nho_nhat", "lon_nhat"):
        print(f"  {ten}: {kq[ten]}")
    for c in kq["cau"]:
        print(f"  {c['id']}: {c['trung_binh']}")
    for v in kq["vai_tro"]:
        print(f"  {v['chu']}: {v['so_phieu']}")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Số liệu SUS")
    p.add_argument("--nhan", choices=sus_thong_ke.NHAN_XEM, default="that")
    nhan = p.parse_args(argv).nhan
    in_bao_cao(sus_thong_ke.thong_ke(lay_db(), nhan, sus_store.doc_form()))


if __name__ == "__main__":
    main()
