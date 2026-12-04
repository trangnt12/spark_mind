"""Xác nhận lại văn bản đồng ý v2 cho người đã đồng ý bản v1 (logic cho scripts/reconfirm_consent.py).

Quy tắc an toàn:
- Chỉ xét người nhãn that (thiếu nhãn coi như that) có consent v1 (thiếu consent_version = v1).
- KHÔNG đổi consent_version gốc; chỉ THÊM trường consent_reconfirmed. Không sửa, không xóa gì khác.
- Người dưới 18 tuổi (lớp 6–12, hoặc không rõ lớp) mặc định KHÔNG được nâng.
- Danh sách mã (--codes-file) là những người ĐÃ CÓ xác nhận: người dưới 18 trong danh sách được nâng và ghi
  guardian = phụ huynh xác nhận trực tiếp. Chỉ đưa vào file người đã thật sự có xác nhận đó.
- Chạy lại không ghi đè người đã có consent_reconfirmed.
"""
from . import config, consent, research_store as kho
from .audit import write_audit
from .report_chung import LOC_THAT

PHIEN_BAN_XAC_NHAN = "v2"
CAU_XAC_NHAN = "XAC NHAN LAI V2"
HANH_DONG_AUDIT = "reconfirm_consent_v2"
NGUOI_THUC_HIEN = {"username": "script:reconfirm_consent", "role": "script"}


def la_duoi_18(nguoi: dict) -> bool:
    """Mã A1 từ 1 đến 7 là lớp 6–12. Thiếu hoặc giá trị lạ: coi như dưới 18 (an toàn)."""
    try:
        return int(nguoi.get("grade")) <= kho.LOP_DUOI_18
    except (TypeError, ValueError):
        return True


def chon_nguoi(db) -> list:
    """Chỉ ĐỌC: mọi người nhãn that có consent v1. Chỉ lấy các trường không định danh."""
    can = {"source": 1, "grade": 1, "code_id": 1, "consent_version": 1, "consent_reconfirmed": 1}
    return [n for n in db[kho.COL_NGUOI].find(LOC_THAT, can) if consent.phien_ban(n) == consent.V1]


def ke_hoach(db, gom_duoi_18: bool) -> dict:
    """Chỉ ĐỌC. Chia người được chọn: sẽ nâng / bỏ qua vì dưới 18 / đã xác nhận trước đó."""
    chon = chon_nguoi(db)
    da_co = [n for n in chon if n.get("consent_reconfirmed")]
    con = [n for n in chon if not n.get("consent_reconfirmed")]
    bo_qua = [] if gom_duoi_18 else [n for n in con if la_duoi_18(n)]
    nang = [n for n in con if gom_duoi_18 or not la_duoi_18(n)]
    return {"chon": chon, "nang": nang, "bo_qua_duoi_18": bo_qua, "da_co": da_co}


def doc_file_ma(duong_dan) -> list:
    """[(số dòng, mã đã chuẩn hóa)] từ file chữ: mỗi dòng một mã; bỏ dòng trống, dòng bắt đầu bằng # và mã lặp."""
    kq: dict = {}
    with open(duong_dan, encoding="utf-8-sig") as f:   # utf-8-sig: Notepad trên Windows hay thêm ký tự ẩn ở đầu file
        for so, dong in enumerate(f, 1):
            ma = "" if dong.lstrip().startswith("#") else kho.chuan_hoa_ma(dong)
            if ma:
                kq.setdefault(ma, so)
    return [(so, ma) for ma, so in kq.items()]


def ke_hoach_theo_ma(db, ma_ds: list) -> dict:
    """Chỉ ĐỌC. Như ke_hoach nhưng chỉ chọn người dùng mã trong danh sách. "dong_loi": số dòng có mã không thuộc người nhãn that, consent v1."""
    theo_code = {n.get("code_id"): n for n in chon_nguoi(db)}
    chon, dong_loi = [], []
    for so, ma in ma_ds:
        ban_ghi = db[kho.COL_MA].find_one({"code": ma}, {"_id": 1})
        nguoi = theo_code.get(ban_ghi["_id"]) if ban_ghi else None
        chon.append(nguoi) if nguoi else dong_loi.append(so)
    da_co = [n for n in chon if n.get("consent_reconfirmed")]
    nang = [n for n in chon if not n.get("consent_reconfirmed")]
    return {"chon": chon, "nang": nang, "bo_qua_duoi_18": [], "da_co": da_co, "dong_loi": dong_loi, "guardian": consent.GUARDIAN_TRUC_TIEP}


def theo_source(ds: list) -> dict:
    """{source: số người}."""
    kq: dict = {}
    for n in ds:
        s = n.get("source") or "(thiếu)"
        kq[s] = kq.get(s, 0) + 1
    return kq


def ban_ghi_xac_nhan(duoi_18: bool, ngay: str, hinh_thuc: str, guardian: str = consent.GUARDIAN_KHAI) -> dict:
    """Nội dung trường consent_reconfirmed; guardian chỉ có ở người dưới 18."""
    them = {"guardian": guardian} if duoi_18 else {}
    return {"version": PHIEN_BAN_XAC_NHAN, "date": ngay, "method": hinh_thuc, **them}


def ap_dung(db, kh: dict, ngay: str, hinh_thuc: str) -> dict:
    """GHI consent_reconfirmed cho nhóm "nang"; ghi một dòng audit_log chỉ có số lượng. Trả {nhóm tuổi: số đã ghi}."""
    so, guardian = {}, kh.get("guardian", consent.GUARDIAN_KHAI)
    for ten, duoi_18 in (("tu_18", False), ("duoi_18", True)):
        ids = [n["_id"] for n in kh["nang"] if la_duoi_18(n) == duoi_18]
        loc = {"_id": {"$in": ids}, "consent_reconfirmed": {"$exists": False}, **LOC_THAT}
        moi = {"$set": {"consent_reconfirmed": ban_ghi_xac_nhan(duoi_18, ngay, hinh_thuc, guardian)}}
        so[ten] = db[kho.COL_NGUOI].update_many(loc, moi).modified_count
    if sum(so.values()):
        write_audit(db, NGUOI_THUC_HIEN, HANH_DONG_AUDIT, kho.COL_NGUOI, None,
                    {"so_nguoi": sum(so.values()), **so, "ngay": ngay, "hinh_thuc": hinh_thuc,
                     "phien_ban": PHIEN_BAN_XAC_NHAN, "guardian_duoi_18": guardian if so["duoi_18"] else None,
                     "database": config.MONGODB_DB})
    return so
