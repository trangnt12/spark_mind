"""Chữ đồng ý v2.1: người mới vẫn là v2 kèm bản sửa chữ; chữ ngắn, chữ chi tiết và trang giới thiệu khớp nhau."""
import json
import sys
from pathlib import Path

import mongomock

from sparkmind import config, consent, research_store as kho

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "scripts"))
import consent_report  # noqa: E402


def doc(rel):
    return (GOC / rel).read_text(encoding="utf-8")


def test_nguoi_moi_van_v2_va_co_ban_sua_chu():
    d = {"grade": 9, "gender": 1, "school_name": "x", "guardian_consent": False}
    n = kho._nguoi_moi({"_id": 1, "source": "volunteer"}, d, "a@vidu.vn", "bam", "ua")
    assert n["consent_version"] == "v2" and consent.co_dieu_khoan_ai(n)
    assert n["consent_text_revision"] == "v2.1" and n["consent_text_revision_date"] == config.CONSENT_BAN_CHU_NGAY


def test_chu_dong_y_khong_con_ho_ten_viet_tay_trung_lap():
    chi_tiet, ngan, gioi_thieu = doc("content/consent_details_v2.md"), doc("content/research_ui.json"), doc("content/landing_ui.json")
    assert "viết tay" not in chi_tiet and "bao gồm họ tên" not in chi_tiet and "chứa họ tên" not in chi_tiet
    for chu in (chi_tiet, ngan, gioi_thieu):
        assert "trùng lặp" not in chu and "phát hiện và chặn" not in chu
        assert "kiểm tra thủ công khi nghi ngờ có gửi bài tự động hoặc spam" in chu and "tạm thời trong bộ nhớ của máy chủ, không lưu lại" in chu
        assert "không dùng để loại người tham gia và không dùng để xác định danh tính" in chu and "mã nghiên cứu" in chu
    for y in ("loại trình duyệt và thiết bị", "thời gian làm bài", "dấu vân tay mã hóa của địa chỉ mạng"):
        assert y in chi_tiet


def test_bao_cao_tach_nguoi_v2_theo_ban_chu():
    db = mongomock.MongoClient()["spark-mind-test"]
    db.participants.insert_many([{"consent_version": "v2"}, {"consent_version": "v2", "consent_text_revision": "v2.1"}, {}])
    assert consent_report.dem_ban_chu(db) == {"v2 (chữ ban đầu)": 1, "v2.1": 1}


def test_trang_gioi_thieu_va_chu_ngan_la_json_hop_le():
    for f in ("content/research_ui.json", "content/landing_ui.json"):
        json.loads(doc(f))


def test_form_b_khong_con_cau_kiem_tra_chu_y():
    assert "cau_kiem_tra_chu_y" not in doc("content/form_b.json") and "KT1" not in doc("src/sparkmind/report_luu_y.py")
