"""Loại người gõ quá nhanh: tiêu chí tốc độ, mark_excluded (dry-run/--apply/--undo), rút mẫu, thay người, AI chấm, đóng băng."""
import sys
from datetime import datetime
from pathlib import Path

import pytest

from test_rating import db, nguoi_choi, rut  # noqa: F401  (db là fixture dùng chung)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import find_fast_typing  # noqa: E402
import mark_excluded  # noqa: E402
from sparkmind import ai_score_full, freeze_h2, rating_replace, rating_sample, typing_speed as ts  # noqa: E402


def o(so_ky_tu=100, giay=5, dan=0):
    return {"noi_dung": "a" * so_ky_tu, "thoi_gian_lam": giay, "so_lan_dan": dan}


@pytest.mark.parametrize("muc, ket_qua", [(o(), True), (o(giay=0), True), (o(giay=10), False), (o(79, 1), False),
                                          (o(80, 7), True), (o(dan=1), False), (o(giay=None), False)])
def test_mot_o_qua_nhanh(muc, ket_qua):
    assert ts.o_qua_nhanh(muc) is ket_qua


def test_quy_tac_chinh_hai_o_quy_tac_noi_mot_o():
    hai_o, mot_o = ts.chon_nguoi({"a": [o(), o()], "b": [o(), o(giay=60)], "c": [o(giay=60), o(giay=60)]})
    assert hai_o == {"a"} and mot_o == {"a", "b"}


def them(d, so, nhan="that"):
    """so người, mỗi người có mã MA0, MA1, ..."""
    ds = [nguoi_choi(d, nhan) for _ in range(so)]
    for i, pid in enumerate(ds):
        d["access_codes"].insert_one({"_id": f"c{i}", "code": f"MA{i}"})
        d["participants"].update_one({"_id": pid}, {"$set": {"code_id": f"c{i}", "completed_at": datetime(2026, 12, 10)}})
    return ds


def file_csv(tmp_path, *ma):
    f = tmp_path / "loai.csv"
    f.write_text("ma_tham_gia,ly_do\n" + "".join(f"{m},toc_do_nhap\n" for m in ma), encoding="utf-8-sig")
    return str(f)


def nguoi(d, pid):
    return d["participants"].find_one({"_id": pid})


def test_dry_run_chi_dem_khong_ghi_khong_in_ma(db, tmp_path, capsys):  # noqa: F811
    ds = them(db, 2)
    mark_excluded.main(["--file", file_csv(tmp_path, "MA0", "KHONGCO")], db)
    ra = capsys.readouterr().out
    assert "đọc được: 2" in ra and "(nhãn that): 1" in ra and "Không tìm thấy: 1" in ra and "toc_do_nhap: 2" in ra
    assert "MA0" not in ra and "KHONGCO" not in ra and "DRY-RUN" in ra
    assert "loai_khoi_mau" not in nguoi(db, ds[0]) and db["audit_log"].count_documents({}) == 0


def test_apply_roi_undo_va_nhat_ky(db, tmp_path):  # noqa: F811
    ds = them(db, 2)
    f = file_csv(tmp_path, "ma0")
    mark_excluded.main(["--file", f, "--apply"], db)
    assert (nguoi(db, ds[0])["loai_khoi_mau"], nguoi(db, ds[0])["ly_do_loai"]) == (True, "toc_do_nhap")
    assert "loai_khoi_mau" not in nguoi(db, ds[1]) and nguoi(db, ds[0])["data_label"] == "that"
    mark_excluded.main(["--file", f, "--undo"], db)          # --undo không kèm --apply: chỉ xem
    assert nguoi(db, ds[0])["loai_khoi_mau"] is True
    mark_excluded.main(["--file", f, "--undo", "--apply"], db)
    assert not {"loai_khoi_mau", "ly_do_loai"} & set(nguoi(db, ds[0]))
    nhat_ky = list(db["audit_log"].find())
    assert [n["action"] for n in nhat_ky] == ["mark_excluded", "unmark_excluded"] and "MA0" not in str(nhat_ky).upper()


def test_khong_danh_dau_nguoi_khong_phai_that(db, tmp_path):  # noqa: F811
    ds = them(db, 1, "thu")
    mark_excluded.main(["--file", file_csv(tmp_path, "MA0"), "--apply"], db)
    assert "loai_khoi_mau" not in nguoi(db, ds[0])


def test_file_thieu_cot_thi_dung(db, tmp_path):  # noqa: F811
    f = tmp_path / "sai.csv"
    f.write_text("ma\nX\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        mark_excluded.main(["--file", str(f)], db)


def danh_dau(d, *pids):
    for pid in pids:
        d["participants"].update_one({"_id": pid}, {"$set": {"loai_khoi_mau": True, "ly_do_loai": "toc_do_nhap"}})


def test_rut_mau_bo_qua_nguoi_bi_loai(db):  # noqa: F811
    ds = them(db, 6)
    danh_dau(db, ds[0], ds[1])
    kq = rut(db, nhan="that", ten_dot="mau", n_nguoi=3, seed=7)
    assert (kq["loai_khoi_mau"], kq["du_dieu_kien"]) == (2, 4)
    assert not set(db["rating_items"].distinct("participant_id")) & {ds[0], ds[1]}


def test_thay_nguoi_bo_qua_nguoi_bi_loai(db):  # noqa: F811
    them(db, 6)
    rut(db, nhan="that", ten_dot="mau", n_nguoi=3, seed=7)
    dot = db["rating_batches"].find_one({"name": "mau"})
    rut_du_lieu, ke_tiep, sau_do = dot["trong_mau"][0], dot["thu_tu_rut"][3], dot["thu_tu_rut"][4]
    db["participants"].delete_one({"_id": rut_du_lieu})
    danh_dau(db, ke_tiep)
    assert rating_replace.ke_hoach(db, "mau")["thay"] == [sau_do]


def test_ai_van_cham_nguoi_bi_loai_khong_cham_nguoi_chua_xong(db):  # noqa: F811
    ds = them(db, 3)
    danh_dau(db, ds[0])
    db["participants"].update_one({"_id": ds[1]}, {"$set": {"completed_at": None}})
    assert ai_score_full.nguoi_duoc_cham(db, "that") == {ds[0], ds[2]}
    assert ds[0] in {m["pid"] for m in ai_score_full.tat_ca_muc(db, "that")}
    assert ds[0] not in rating_sample.nguoi_vao_mau_that(db)


def test_dong_bang_h2_giu_hai_truong(db):  # noqa: F811
    ds = them(db, 1)
    danh_dau(db, ds[0])
    db["participants"].update_one({"_id": ds[0]}, {"$set": {"started_at": datetime(2026, 12, 10)}})
    db["game_responses"].update_many({}, {"$set": {"submitted_at": datetime(2026, 12, 10)}})   # dữ liệu giả ghi số, đổi thành ngày giờ
    d = freeze_h2.doc_h2(db, datetime(2026, 12, 23))[0]["participants"][0]
    assert (d["loai_khoi_mau"], d["ly_do_loai"], d["ma_tham_gia"]) == (True, "toc_do_nhap", "MA0")


def test_find_fast_typing_ghi_hai_file_khong_in_ma(db, tmp_path, capsys):  # noqa: F811
    ds = them(db, 3)
    for pid, cac_o in zip(ds, ([o(), o()], [o(), o(giay=60)], [o(giay=60), o(giay=60)])):
        db["game_responses"].update_one({"participant_id": pid, "game": 3}, {"$set": {"answer.tinh_huong": [
            {**m, "tinh_huong_id": t} for t, m in zip(("g3_t1", "g3_t2"), cac_o)]}})
    find_fast_typing.main(db, tmp_path)
    doc = lambda ten: (tmp_path / ten).read_text(encoding="utf-8-sig").split()
    assert doc(find_fast_typing.TEN_CHINH) == ["ma_tham_gia,ly_do", "MA0,toc_do_nhap"]
    assert doc(find_fast_typing.TEN_NOI) == ["ma_tham_gia,ly_do", "MA0,toc_do_nhap", "MA1,toc_do_nhap"]
    assert "MA0" not in capsys.readouterr().out
