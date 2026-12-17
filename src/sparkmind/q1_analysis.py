"""Q1: Spearman giữa mức RF dự đoán và điểm game; mốc tham chiếu là mức từ C1-C5 trên đúng cùng người.

Đối tượng: được AI chấm đủ VÀ thuộc bản dữ liệu (mặc định bản chính) theo đúng luật lọc của hướng 1.
Thứ hạng phần trăm của game 1 được tính lại trong ĐÚNG nhóm đang phân tích, trong cùng đồ vật.
"""
import pandas as pd

from . import config, game_score_table as bd, h2_dataset
from .h2_export import ma_an_danh
from .spearman_ci import spearman_ci

DIEM = (("g1_troi_chay_hang", "Game 1: độ trôi chảy (hạng trong đồ vật)"),
        ("g1_linh_hoat_hang", "Game 1: độ linh hoạt (hạng trong đồ vật)"),
        ("g3_diem", "Game 3: điểm gộp"))
BIEN = (("du_doan", "RF dự đoán"), ("muc_c", "Mốc C1-C5"))


def nhom_q1(dl, ban: str = config.BAN_CHINH) -> list:
    """pid của nhóm Q1 theo một bản dữ liệu, thứ tự cố định."""
    cham = h2_dataset.ai_cham_du(dl)
    ds = [p for p in dl.co_ban.index if p in cham and bool(dl.co_ban.at[p, f"in_{ban}"])]
    return sorted(ds, key=ma_an_danh)


def bang_nhom(dl, mo_hinh, ids: list, ban: str = config.BAN_CHINH, bo_nen: bool = False, bai: list | None = None):
    """Mỗi người một dòng: điểm game (hạng tính trong nhóm này), mức dự đoán và mức C."""
    bang = bd.lap_bang(ids, dl.bai if bai is None else bai, dl.diem_ai)
    du_doan = mo_hinh.du_doan(dl.dac_trung.loc[ids], ban, bo_nen)
    for cot, nguon in (("du_doan", du_doan), ("muc_c", dl.muc_c)):
        theo_ma = {ma_an_danh(p): nguon.get(p) for p in ids}
        bang[cot] = bang["ma_an_danh"].map(theo_ma)
    return bang


def tuong_quan(bang: pd.DataFrame, diem=DIEM) -> pd.DataFrame:
    """Mỗi (điểm, biến) một dòng: n, rho, khoảng tin cậy 95%."""
    return pd.DataFrame([{"diem": ten_diem, "bien": ten_bien, **spearman_ci(bang[cot_bien], bang[cot])}
                         for cot, ten_diem in diem for cot_bien, ten_bien in BIEN],
                        columns=["diem", "bien", "n", "rho", "ci_thap", "ci_cao"])


def theo_do_vat(bang: pd.DataFrame) -> pd.DataFrame:
    """Spearman riêng từng đồ vật của game 1, trên điểm thô (trong một đồ vật thì không cần hạng)."""
    diem = (("g1_troi_chay", "Game 1: độ trôi chảy"), ("g1_linh_hoat", "Game 1: độ linh hoạt"))
    ten = bd.ten_do_vat()
    ds = [tuong_quan(g, diem).assign(do_vat=ten.get(k, k)) for k, g in bang.groupby("do_vat")]
    cot = ["do_vat", "diem", "bien", "n", "rho", "ci_thap", "ci_cao"]
    return pd.concat(ds, ignore_index=True)[cot] if ds else pd.DataFrame(columns=cot)


def game2_mo_ta(bang: pd.DataFrame) -> pd.DataFrame:
    s = pd.to_numeric(bang["g2_diem"], errors="coerce").dropna()
    if not len(s):
        return pd.DataFrame(columns=["n", "trung_binh", "do_lech_chuan", "trung_vi", "q1", "q3", "min", "max"])
    return pd.DataFrame([{"n": len(s), "trung_binh": float(s.mean()), "do_lech_chuan": float(s.std()),
                          "trung_vi": float(s.median()), "q1": float(s.quantile(.25)), "q3": float(s.quantile(.75)),
                          "min": int(s.min()), "max": int(s.max())}])


def game2_tuong_quan(bang: pd.DataFrame) -> pd.DataFrame:
    return tuong_quan(bang, (("g2_diem", "Game 2: điểm soi lỗi"),))


def phieu_doi_tuong(dl) -> pd.DataFrame:
    """Số người còn lại sau từng bước chọn nhóm Q1."""
    du_dk, cham = set(dl.dac_trung.index), h2_dataset.ai_cham_du(dl)
    buoc = [("Nhãn that, đã hoàn thành", len(dl.nguoi)), ("Đang dùng AI (A4 = 1 hoặc 2)", len(du_dk)),
            ("Được AI chấm đủ mọi mục", len(du_dk & cham))]
    buoc += [(f"Thuộc bản {t} (in_{b})", len(nhom_q1(dl, b)))
             for b, t in (("chinh", "rộng"), ("chat", "chính"), ("rat_chat", "rất chặt"))]
    return pd.DataFrame(buoc, columns=["buoc", "so_nguoi"])
