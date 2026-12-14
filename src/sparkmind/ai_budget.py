"""Chặn cứng ngân sách cho việc AI chấm toàn bộ (tối đa 5 USD, mặc định dừng ở 4.5 USD).

Tiền tính từ usage API trả về ở MỖI phản hồi (kể cả phản hồi không dùng được), theo bảng giá config.AI_MODELS.
Mỗi khoản được ghi ngay vào một sổ .jsonl trên máy, nên chạy lại sau khi bị ngắt vẫn cộng dồn đúng.
Lượt bị hết giờ chờ không có usage nhưng có thể đã bị tính tiền: ghi theo mức tối đa (cột "treo").
"""
import json
from datetime import datetime
from pathlib import Path

from . import ai_client as ac, config

TOKEN_DU_PHONG = 1000   # API tự chèn thêm chữ hướng dẫn dùng tool vào đầu vào


class SoChiPhi:
    def __init__(self, model: str, tran_usd: float, duong: Path, khoa: str):
        gia = config.AI_MODELS[model]
        if None in (gia["gia_vao"], gia["gia_ra"], gia["gia_cache_ghi"], gia["gia_cache_doc"]):
            raise RuntimeError(f"Chưa có đủ giá của {model} trong config.AI_MODELS: không thể chặn ngân sách.")
        self.gia, self.tran_usd, self.duong, self.khoa = gia, tran_usd, Path(duong), khoa
        self.thuc, self.treo = self._doc_so()

    def _doc_so(self) -> tuple:
        """(tiền thật, tiền treo) của các lần chạy trước cùng khóa. Dòng hỏng thì báo lỗi (không đoán)."""
        thuc = treo = 0.0
        if self.duong.exists():
            for chu in self.duong.read_text(encoding="utf-8").splitlines():
                d = json.loads(chu)
                if d["khoa"] == self.khoa:
                    thuc, treo = thuc + d["usd"], treo + d["treo"]
        return thuc, treo

    @property
    def tong(self) -> float:
        return self.thuc + self.treo

    def tran_mot_luot(self, kw: dict) -> float:
        """Mức tối đa một lượt có thể tốn: mỗi ký tự đầu vào coi là một token giá ghi cache, đầu ra dùng hết trần."""
        vao = len(json.dumps([kw["system"], kw["tools"], kw["messages"]], ensure_ascii=False)) + TOKEN_DU_PHONG
        gia_vao = max(self.gia["gia_vao"], self.gia["gia_cache_ghi"])
        return (vao * gia_vao + kw["max_tokens"] * self.gia["gia_ra"]) / 1_000_000

    def con_du(self, kw: dict) -> bool:
        return self.tong + self.tran_mot_luot(kw) <= self.tran_usd

    def _ghi(self, usd: float, treo: float) -> None:
        self.thuc, self.treo = self.thuc + usd, self.treo + treo
        self.duong.parent.mkdir(parents=True, exist_ok=True)
        dong = {"luc": datetime.now().isoformat(timespec="seconds"), "khoa": self.khoa, "usd": usd, "treo": treo}
        with open(self.duong, "a", encoding="utf-8") as f:
            f.write(json.dumps(dong, ensure_ascii=False) + "\n")

    def ghi_usage(self, response) -> None:
        u, g = getattr(response, "usage", None), self.gia
        so = lambda ten: getattr(u, ten, 0) or 0
        usd = (so("input_tokens") * g["gia_vao"] + so("output_tokens") * g["gia_ra"]
               + so("cache_creation_input_tokens") * g["gia_cache_ghi"]
               + so("cache_read_input_tokens") * g["gia_cache_doc"]) / 1_000_000
        self._ghi(usd, 0.0)

    def ghi_loi(self, kw: dict, e: Exception) -> None:
        """Hết giờ chờ: máy chủ có thể đã xử lý và tính tiền. Lỗi khác (429, 5xx, mất mạng) không tính."""
        if type(e).__name__ == ac.LOI_HET_GIO:
            self._ghi(0.0, self.tran_mot_luot(kw))
