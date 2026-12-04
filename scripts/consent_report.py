"""Báo cáo CHỈ ĐỌC về phiên bản đồng ý (consent_version). Chỉ in số lượng, không in tên, email, IP, mã tham gia.

  python scripts/consent_report.py

1) Số người tham gia (participants) theo phiên bản consent và nhãn dữ liệu (thu / pilot / that). Thiếu consent_version = v1; thiếu data_label = that.
   Người v2 được tách theo bản sửa chữ (consent_text_revision). Có thêm một dòng riêng: người v1 đã xác nhận lại v2 (consent_reconfirmed).
2) Số mục trong ai_scores theo phiên bản consent của người làm bài (để biết đã lỡ chấm bao nhiêu mục của người đồng ý bản cũ).
Không ghi, không sửa, không xóa gì trong database.
"""
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import ai_scores_store as store, config, consent, consent_reconfirm as cr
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


def dem_ban_chu(db) -> dict:
    """Người v2 (mọi nhãn) theo bản sửa chữ đồng ý đã thấy. Không có trường = chữ v2 ban đầu."""
    kq: dict = {}
    for n in db[store.COL_NGUOI].find({}, {"consent_version": 1, "consent_text_revision": 1}):
        if consent.phien_ban(n) == config.CONSENT_PHIEN_BAN_HIEN_TAI:
            khoa = n.get("consent_text_revision") or "v2 (chữ ban đầu)"
            kq[khoa] = kq.get(khoa, 0) + 1
    return kq


def in_ban_chu(kq: dict) -> None:
    print("\nNgười v2 theo bản sửa chữ đồng ý:")
    for khoa, c in sorted(kq.items()):
        print(f"  {khoa:<20}{c:>5}")


def dem_xac_nhan_lai(db) -> dict:
    """Người v1 nhãn that đã xác nhận lại v2; tách người dưới 18 theo cách phụ huynh đồng ý."""
    ds = [n for n in cr.chon_nguoi(db) if consent.phien_ban_xac_nhan_lai(n) >= config.CONSENT_AI_TU_PHIEN_BAN]
    guardian = [n["consent_reconfirmed"].get("guardian") for n in ds]
    return {"tong": len(ds), "truc_tiep": guardian.count(consent.GUARDIAN_TRUC_TIEP), "loi_khai": guardian.count(consent.GUARDIAN_KHAI)}


def in_xac_nhan_lai(kq: dict) -> None:
    print(f"\nv1, xác nhận lại v2 (nhãn that): {kq['tong']} người (vẫn nằm ở dòng v1 trong bảng trên; được AI chấm).")
    print(f"  dưới 18 tuổi, phụ huynh xác nhận trực tiếp: {kq['truc_tiep']}")
    print(f"  dưới 18 tuổi, chỉ có lời khai của người tham gia: {kq['loi_khai']}")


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
    in_ban_chu(dem_ban_chu(db))
    in_xac_nhan_lai(dem_xac_nhan_lai(db))
    in_ai_scores(db)


if __name__ == "__main__":
    sys.exit(main())
