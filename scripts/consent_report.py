"""Báo cáo CHỈ ĐỌC về phiên bản đồng ý (consent_version). Chỉ in số lượng, không in tên, email, IP, mã tham gia.

  python scripts/consent_report.py

1) Số người tham gia (participants) theo phiên bản consent và nhãn dữ liệu (thu / pilot / that). Thiếu consent_version = v1; thiếu data_label = that.
2) Số mục trong ai_scores theo phiên bản consent của người làm bài (để biết đã lỡ chấm bao nhiêu mục của người đồng ý bản cũ).
Không ghi, không sửa, không xóa gì trong database.
"""
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import ai_scores_store as store, config, consent
from sparkmind.db import lay_db


def dem_nguoi(db) -> dict:
    """{(phiên bản, nhãn): số người}. Chỉ đọc 2 trường consent_version và data_label."""
    kq: dict = {}
    for n in db[store.COL_NGUOI].find({}, {"consent_version": 1, "data_label": 1}):
        khoa = (consent.phien_ban(n), n.get("data_label") or config.NHAN_MAC_DINH)
        kq[khoa] = kq.get(khoa, 0) + 1
    return kq


def in_nguoi(kq: dict) -> None:
    nhan = list(config.NHAN_HOP_LE)
    print("Người tham gia theo phiên bản đồng ý (cột = nhãn dữ liệu):")
    print(f"  {'phiên bản':<10}" + "".join(f"{x:>8}" for x in nhan) + f"{'tổng':>8}  điều khoản AI")
    for v in sorted({k[0] for k in kq} | {consent.V1}, key=consent.so_phien_ban):
        so = [kq.get((v, x), 0) for x in nhan]
        ai = "có" if consent.so_phien_ban(v) >= config.CONSENT_AI_TU_PHIEN_BAN else "không"
        print(f"  {v:<10}" + "".join(f"{x:>8}" for x in so) + f"{sum(so):>8}  {ai}")
    la = sum(c for (v, x), c in kq.items() if x not in nhan)
    if la:
        print(f"  (có {la} người mang nhãn dữ liệu la, không nằm trong bảng trên)")


def in_ai_scores(db) -> None:
    kq = store.dem_ai_scores_theo_consent(db)
    print("\nMục trong ai_scores theo phiên bản đồng ý của người làm bài (mọi mô hình, mọi đợt):")
    for v, c in sorted(kq.items()):
        print(f"  {v:<10}{c:>8}")
    cu = sum(c for v, c in kq.items() if consent.so_phien_ban(v) < config.CONSENT_AI_TU_PHIEN_BAN)
    print(f"  => {cu} mục thuộc người đồng ý bản cũ (chưa có điều khoản AI). Báo cáo không xóa hay sửa gì.")


def main() -> None:
    db = lay_db()
    in_nguoi(dem_nguoi(db))
    in_ai_scores(db)


if __name__ == "__main__":
    sys.exit(main())
