"""Kiểm chứng hành vi hiện tại của mã hóa B1 với "Mục khác" (không đổi code, chỉ ghi lại để viết đề án đúng).

Trên web, "Mục khác:" được thay bằng chữ người dùng gõ (form1_web.chu_chon_nhieu), nên clean() chỉ thấy chữ đó.
Nếu chữ gõ trùng từ khóa (ví dụ "Claude") thì cột 0/1 của công cụ đó bằng 1 và B1_so CÓ đếm nó,
vì B1_so là tổng của 4 cột B1_chatgpt/gemini/copilot/claude.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sparkmind.cleaning import clean  # noqa: E402


def _mot_form(b1) -> pd.DataFrame:
    """Một form giả hợp lệ, chỉ đổi câu B1."""
    return clean(pd.DataFrame([{"thoi_gian": "2026-12-10 09:00", "A1": "Lớp 11", "A2": "Nữ",
                                "A4": "Có, thường xuyên", "B1": b1, "nguon": "web"}]))


def test_b1_muc_khac_go_claude():
    # Chọn Gemini, rồi "Mục khác" và gõ "Claude" -> web nối thành "Gemini, Claude"
    s = _mot_form("Gemini, Claude")
    assert s["B1_claude"].iloc[0] == 1 and s["B1_gemini"].iloc[0] == 1
    assert s["B1_chatgpt"].iloc[0] == 0 and s["B1_copilot"].iloc[0] == 0
    assert s["B1_so"].iloc[0] == 2          # B1_so CÓ tính "Claude" gõ ở Mục khác

    # Chỉ gõ "Claude" ở Mục khác (không chọn ô nào khác)
    s = _mot_form("Claude")
    assert s["B1_claude"].iloc[0] == 1 and s["B1_so"].iloc[0] == 1

    # Mục khác là công cụ không có trong danh sách: không cột nào bằng 1, B1_so = 0 (không phải NaN)
    s = _mot_form("Perplexity")
    assert s["B1_so"].iloc[0] == 0 and s["B1_claude"].iloc[0] == 0
