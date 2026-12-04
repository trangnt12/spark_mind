"""Bộ chuyển hướng 2 -> 35 đặc trưng hướng 1: phải ra y hệt đường hướng 1 (chữ -> cleaning.clean). Dùng DB giả."""
import json
import sys
from datetime import datetime
from itertools import combinations
from pathlib import Path

import mongomock
import pandas as pd
import pytest
from bson import ObjectId

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import export_h2_features  # noqa: E402
from sparkmind import h2_export  # noqa: E402
from sparkmind.cleaning import clean  # noqa: E402
from sparkmind.db import df_sang_docs  # noqa: E402
from sparkmind.h2_features import dac_trung  # noqa: E402
from sparkmind.h2_labels import nhan_muc  # noqa: E402
from sparkmind.modeling import DAC_TRUNG  # noqa: E402

FORM = json.loads((RE / "content" / "form_b.json").read_text(encoding="utf-8"))
CAU = {c["id"]: c for c in FORM["phan_a_thong_tin"] + FORM["phan_b_hanh_vi"] + FORM["phan_c_tu_danh_gia"]}
# câu hỏi -> (bảng của hướng 2, tên trường)
NOI_LUU = {"A1": ("nguoi", "grade"), "A2": ("nguoi", "gender"), "A4": ("hv", "a4"), "B1": ("hv", "b1"),
           "B2": ("hv", "b2_frequency"), "B3": ("hv", "b3"), "B5": ("hv", "b5_duration"),
           "B6": ("hv", "b6_prompting"), "B7": ("hv", "b7_after_answer")}
NHIEU = ("B1", "B3", "B6")
NEN = {"A1": [5], "A2": [1], "A4": [1], "B1": [1], "B2": [2], "B3": [1], "B5": [2], "B6": [1], "B7": [2]}


def chu(cau, ma):
    return next(o["text"] for o in CAU[cau]["options"] if o["ma"] == ma)


def duong_huong1(chon: dict, b4: int = 3, chu_khac: str = "Grok") -> dict:
    """Đường hướng 1: chữ nhãn trong form -> cleaning.clean -> 35 cột. chon = {câu: [mã...]} ([] = trống)."""
    goc = {"thoi_gian": "2026-11-21 10:00:00", **{f"B4_{i}": b4 for i in range(1, 8)}, **{f"C{i}": 4 for i in range(1, 6)}}
    for cau, ds in chon.items():
        khac = {o["ma"] for o in CAU[cau]["options"] if o.get("khac")}
        goc[cau] = ", ".join(chu_khac if m in khac else chu(cau, m) for m in sorted(ds)) if ds else None
    return df_sang_docs(clean(pd.DataFrame([goc]))[DAC_TRUNG])[0]


def duong_huong2(chon: dict, b4: int = 3, chu_khac: str = "Grok") -> dict:
    """Đường hướng 2: mã dạng chuỗi như server lưu -> h2_features."""
    nguoi, hv = {}, {f"b4_{i}": b4 for i in range(1, 8)}
    for cau, ds in chon.items():
        bang, truong = NOI_LUU[cau]
        dich = nguoi if bang == "nguoi" else hv
        dich[truong] = ",".join(str(m) for m in sorted(ds)) if ds else None
        if cau in NHIEU:
            hv[f"{cau.lower()}_other"] = chu_khac if any(o.get("khac") and o["ma"] in ds for o in CAU[cau]["options"]) else None
    return dac_trung(nguoi, hv)


def so_hai_duong(chon, **kw):
    h1, h2 = duong_huong1(chon, **kw), duong_huong2(chon, **kw)
    assert list(h2) == DAC_TRUNG and len(h2) == 35
    assert h2 == h1, {c: (h1[c], h2[c]) for c in DAC_TRUNG if h1[c] != h2[c]}
    return h2


MOI_LUA_CHON = [(cau, o["ma"]) for cau in NOI_LUU for o in CAU[cau]["options"]]


@pytest.mark.parametrize("cau,ma", MOI_LUA_CHON)
def test_moi_lua_chon_giong_huong1(cau, ma):
    so_hai_duong({**NEN, cau: [ma]})


@pytest.mark.parametrize("muc", [1, 2, 3, 4, 5])
def test_b4_giu_so_goc(muc):
    kq = so_hai_duong(NEN, b4=muc)
    assert all(kq[f"B4_{i}"] == muc for i in range(1, 8))


@pytest.mark.parametrize("cau", NHIEU)
def test_chon_nhieu_moi_cap_va_chon_het(cau):
    ma = [o["ma"] for o in CAU[cau]["options"]]
    for nhom in [list(c) for c in combinations(ma, 2)] + [ma, ma[:-1]]:
        so_hai_duong({**NEN, cau: nhom})


@pytest.mark.parametrize("cau", list(NOI_LUU))
def test_cau_trong(cau):
    so_hai_duong({**NEN, cau: []})


def test_tat_ca_trong():
    assert list(dac_trung({}, {})) == DAC_TRUNG
    kq = dac_trung({}, {})
    assert kq["lop_so"] is None and kq["cap_hoc"] == "Không rõ" and kq["B1_so"] is None and kq["B7_sao_chep"] is None


def test_gia_tri_mong_doi_viet_tay():
    """Kiểm tra độc lập với cleaning: chiều và thang đúng như hướng 1."""
    for ma, lop, cap in ((1, 6, "THCS"), (4, 9, "THCS"), (5, 10, "THPT"), (7, 12, "THPT"), (8, 13, "Đại học"),
                         (11, 16, "Đại học"), (12, 17, "Đại học")):
        kq = duong_huong2({**NEN, "A1": [ma]})
        assert (kq["lop_so"], kq["cap_hoc"]) == (lop, cap)
    assert [duong_huong2({**NEN, "B2": [m]})["B2_so"] for m in (1, 2, 3, 4)] == [4, 3, 2, 1]   # đảo chiều so với mã
    assert [duong_huong2({**NEN, "B5": [m]})["B5_so"] for m in (1, 2, 3, 4)] == [1, 2, 3, 4]
    assert [(k["A2_nu"], k["A2_khac"]) for k in (duong_huong2({**NEN, "A2": [m]}) for m in (1, 2, 3))] == [(0, 0), (1, 0), (0, 1)]
    for ma, cot in ((1, "B7_sao_chep"), (2, "B7_viet_lai"), (3, "B7_doi_chieu"), (4, "B7_tiep_tuc")):
        kq = duong_huong2({**NEN, "B7": [ma]})
        assert {c: v for c, v in kq.items() if c.startswith("B7_")} == {c: float(c == cot) for c in DAC_TRUNG if c.startswith("B7_")}
    kq = duong_huong2({**NEN, "B3": [1, 5, 7, 8]})
    assert (kq["B3_bai_tap"], kq["B3_brainstorm"], kq["B3_giai_tri"], kq["B3_dich"], kq["B3_so"]) == (1, 1, 1, 0, 3)


def test_muc_khac():
    kq = so_hai_duong({**NEN, "B1": [1, 5]}, chu_khac="Grok")
    assert kq["B1_so"] == 1                                   # "Mục khác" không được đếm
    assert so_hai_duong({**NEN, "B1": [5]}, chu_khac="Grok")["B1_so"] == 0
    assert so_hai_duong({**NEN, "B1": [5]}, chu_khac="Claude Code")["B1_claude"] == 1   # chữ gõ chứa từ khóa: hướng 1 cũng tính
    khong_chu = dac_trung({}, {"b1": "5", "b1_other": None})
    assert khong_chu["B1_so"] == 0 and khong_chu["B1_chatgpt"] == 0


# Chữ form CŨ (v1, phần lớn dữ liệu huấn luyện) trong docs/form_changes_log.md ứng với mã nào của hướng 2
CHU_CU = [("A1", 8, "Năm 1 Đại học"), ("A1", 11, "Năm 4 Đại học"), ("B2", 2, "Vài lần/tuần"), ("B2", 3, "Vài lần/tháng"),
          ("B3", 1, "Giải bài tập / tìm đáp án"), ("B3", 2, "Giải thích khái niệm khó hiểu"), ("B3", 3, "Viết luận / bài văn"),
          ("B3", 5, "Brainstorm ý tưởng (dự án, thuyết trình...)"), ("B3", 7, "Trò chuyện giải trí"),
          ("B5", 2, "5–15 phút"), ("B5", 3, "15–30 phút"),
          ("B6", 1, 'Gõ ngắn gọn câu hỏi/đề bài (VD: "Giải bài toán này...", "Viết bài luận về...")'),
          ("B6", 2, 'Cung cấp ngữ cảnh/vai trò rõ ràng (VD: "Đóng vai chuyên gia...", "Tôi là học sinh...")'),
          ("B6", 3, 'Cung cấp yêu cầu về định dạng (VD: "Trả lời dưới dạng bảng", "Viết trong 300 từ")'),
          ("B6", 4, "Đưa ra ví dụ mẫu trước khi hỏi (Few-shot prompting)"),
          ("B7", 1, "Sao chép (Copy) nguyên văn để sử dụng ngay"),
          ("B7", 2, "Đọc lướt, lấy ý chính rồi tự viết lại bằng văn phong của mình"),
          ("B7", 3, "So sánh thông tin AI đưa ra với các nguồn khác (Google, sách...)"),
          ("B7", 4, "Tiếp tục gõ các lệnh phụ để bắt AI sửa đổi, mở rộng")]


@pytest.mark.parametrize("cau,ma,cu", CHU_CU)
def test_chu_form_cu_cung_ra_gia_tri(cau, ma, cu):
    goc = {"thoi_gian": "2026-09-16 10:00:00", **{f"B4_{i}": 3 for i in range(1, 8)}}
    goc.update({c: ", ".join(chu(c, m) for m in ds) for c, ds in NEN.items()})
    goc[cau] = cu
    assert df_sang_docs(clean(pd.DataFrame([goc]))[DAC_TRUNG])[0] == duong_huong2({**NEN, cau: [ma]})


def test_ma_la_bao_loi():
    for hv in ({"b1": "9"}, {"b2_frequency": "1,2"}, {"b7_after_answer": "5"}):
        with pytest.raises(ValueError):
            dac_trung({}, hv)


def test_khong_dung_c_thoi_gian_va_co():
    nguoi, hv = {"grade": "5", "gender": "2"}, {"b1": "1", "b4_1": 4}
    them = dac_trung({**nguoi, "flags": ["x"], "flag_count": 3, "email": "a@b.vn"},
                     {**hv, "c1": 5, "creativity_score": 100, "duration_sec": 9, "thoi_gian_cau": {"tong_ms": 1}})
    assert them == dac_trung(nguoi, hv)


def test_nhan_muc():
    assert [nhan_muc({f"c{i}": v for i in range(1, 6)}) for v in (3, 4, 5)] == ["Thap", "Trung_binh", "Cao"]
    assert nhan_muc({"c1": 5}) is None and nhan_muc(None) is None


def them_nguoi(db, ten, nhan="that", a4="1", xong=True):
    pid = ObjectId()
    db.participants.insert_one({"_id": pid, "data_label": nhan, "grade": "5", "gender": "2", "email": f"{ten}@bimat.vn",
                                "ip_hash": "bam_ip", "school_name": "Truong Bi Mat",
                                "completed_at": datetime(2026, 12, 3) if xong else None})
    db.behavior_answers.insert_one({"participant_id": pid, "data_label": nhan, "a4": a4, "b1": "1,2", "b2_frequency": "1",
                                    **{f"b4_{i}": 4 for i in range(1, 8)}})
    db.self_assessment.insert_one({"participant_id": pid, "data_label": nhan, **{f"c{i}": 5 for i in range(1, 6)}})


def test_xuat_chi_doc_dung_nguoi_khong_lo_thong_tin(tmp_path, capsys):
    db = mongomock.MongoClient().spark_mind
    them_nguoi(db, "dung")
    them_nguoi(db, "thu", nhan="thu")
    them_nguoi(db, "pilot", nhan="pilot")
    them_nguoi(db, "datung", a4="3")
    them_nguoi(db, "chua", a4="4")
    them_nguoi(db, "dodang", xong=False)
    chup = lambda: {c: list(db[c].find()) for c in db.list_collection_names()}
    truoc = chup()
    export_h2_features.main(db, tmp_path)
    assert chup() == truoc
    x = pd.read_csv(tmp_path / "h2_features.csv", encoding="utf-8-sig")
    y = pd.read_csv(tmp_path / "h2_labels.csv", encoding="utf-8-sig")
    assert list(x.columns) == ["ma_an_danh", *DAC_TRUNG] and list(y.columns) == ["ma_an_danh", "muc"]
    co = pd.read_csv(tmp_path / "h2_flags.csv", encoding="utf-8-sig")
    assert list(co.columns) == ["ma_an_danh", "in_chinh", "in_chat", "in_rat_chat"] and len(co) == 1
    assert co.iloc[0, 1:].tolist() == [True, False, False]   # C toàn 5, B4 toàn 4: còn ở bản rộng, bị loại khỏi hai bản kia
    assert len(x) == 1 and list(y["ma_an_danh"]) == list(x["ma_an_danh"]) and y["muc"][0] == "Cao"
    chu_xuat = (tmp_path / "h2_features.csv").read_text("utf-8-sig") + (tmp_path / "h2_labels.csv").read_text("utf-8-sig")
    for bi_mat in ("bimat", "bam_ip", "Bi Mat", str(db.participants.find_one()["_id"])):
        assert bi_mat not in chu_xuat
    assert "Số người xuất: 1" in capsys.readouterr().out


def test_xuat_khi_khong_co_ai(tmp_path):
    export_h2_features.main(mongomock.MongoClient().spark_mind, tmp_path)
    assert len(pd.read_csv(tmp_path / "h2_features.csv", encoding="utf-8-sig")) == 0
    assert h2_export.ma_an_danh("a") == h2_export.ma_an_danh("a") != h2_export.ma_an_danh("b")
