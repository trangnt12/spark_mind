"""Thời gian hoàn thành của hướng 2: trung vị và khoảng tứ phân vị cho khảo sát và từng game.

Mọi số GỒM CẢ thời gian nghỉ (rời tab, để máy đó rồi quay lại). Người: nhãn that, đã hoàn thành.
- Phần B: trình duyệt đo từ lúc mở trang đến lúc nộp.
- Phần C: tong_ms (đã trừ lúc ẩn tab) CỘNG LẠI an_tab_ms để gồm thời gian nghỉ.
- Game: máy chủ đo từ lúc bắt đầu đến lúc nộp.
"""
import pandas as pd

COT = ["phan", "n", "trung_vi_giay", "q1_giay", "q3_giay", "trung_vi_phut"]


def _phan_b(dl) -> dict:
    """{pid: giây}; người bỏ qua phần B (không có câu B4) không tính."""
    return {p: h["duration_sec"] for p, h in dl.hanh_vi.items()
            if h.get("duration_sec") is not None and h.get("b4_1") is not None}


def _phan_c(dl) -> dict:
    tg = {p: (d.get("thoi_gian_cau") or {}) for p, d in dl.tu_cham.items()}
    return {p: (t["tong_ms"] + (t.get("an_tab_ms") or 0)) / 1000 for p, t in tg.items() if t.get("tong_ms")}


def _game(dl, so: int) -> dict:
    return {b["participant_id"]: b["duration_sec"] for b in dl.bai
            if b["game"] == so and b.get("duration_sec") is not None}


def cac_phan(dl) -> list:
    """[(tên phần, {pid: giây})]."""
    b, c = _phan_b(dl), _phan_c(dl)
    ca_luot = {p: (d["completed_at"] - d["started_at"]).total_seconds() for p, d in dl.nguoi.items()}
    return [("Khảo sát phần B", b), ("Khảo sát phần C", c),
            ("Khảo sát (B + C)", {p: b[p] + c[p] for p in b if p in c}),
            ("Game 1", _game(dl, 1)), ("Game 2", _game(dl, 2)), ("Game 3", _game(dl, 3)),
            ("Cả lượt (từ lúc bắt đầu đến lúc hoàn thành)", ca_luot)]


def bang(dl) -> pd.DataFrame:
    dong = []
    for ten, giay in cac_phan(dl):
        s = pd.Series([v for p, v in giay.items() if p in dl.nguoi], dtype=float)
        if not len(s):
            continue
        dong.append({"phan": ten, "n": len(s), "trung_vi_giay": float(s.median()), "q1_giay": float(s.quantile(.25)),
                     "q3_giay": float(s.quantile(.75)), "trung_vi_phut": float(s.median()) / 60})
    return pd.DataFrame(dong, columns=COT)
