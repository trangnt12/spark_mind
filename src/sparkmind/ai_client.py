"""Gọi Claude API cho MỘT mục: ép/gợi tool ghi_diem, thử lại khi lỗi tạm thời, kiểm tra kết quả.

Chỉ chạy trên máy cục bộ. Thư viện anthropic chỉ import khi thật sự tạo client (server Render không có thư viện này).
Không in và không ghi khóa API ở bất kỳ đâu.
"""
import os
import time

from . import config, rating_content as nd

TOOL = "ghi_diem"
LOI_HET_GIO = "APITimeoutError"   # tên lớp lỗi của thư viện khi hết giờ chờ


class LoiAI(Exception):
    """Lỗi của MỘT mục (không làm sập cả lần chạy): phân tích sai, bị từ chối, hết lần thử."""


class HetGioiHan(Exception):
    """Đã đủ số lần gọi API cho phép (--max-calls): dừng cả lần chạy."""


def lay_khoa() -> str:
    """Khóa lấy từ biến môi trường (config.py đã nạp .env). Thiếu thì báo lỗi rõ. Không bao giờ in khóa."""
    khoa = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not khoa:
        raise RuntimeError("Chưa có ANTHROPIC_API_KEY. Hãy thêm dòng ANTHROPIC_API_KEY=... vào file .env (xem .env.example).")
    return khoa


def tao_client():
    """Tạo client thật. Tắt thử lại của SDK (max_retries=0) để mọi lần gọi đều do mình đếm."""
    khoa = lay_khoa()
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("Chưa cài thư viện anthropic. Chạy: pip install -r requirements-analysis.txt")
    return anthropic.Anthropic(api_key=khoa, max_retries=0)


def _la_loi_tam_thoi(e: Exception) -> bool:
    ma = getattr(e, "status_code", None)
    ten = type(e).__name__
    return ma == 429 or (isinstance(ma, int) and ma >= 500) or ten in ("APIConnectionError", "APITimeoutError")


class HetNganSach(HetGioiHan):
    """Lượt kế tiếp có thể làm vượt trần tiền: dừng cả lần chạy (ai_budget.py)."""


class GiaoTiep:
    """Bọc client: đếm số lần gọi, giới hạn --max-calls, nhớ tham số nào mô hình đã từ chối."""

    def __init__(self, client, max_calls: int, ngu=time.sleep, chi_phi=None):
        self.client, self.max_calls, self.ngu = client, max_calls, ngu
        self.chi_phi, self.het_ngan_sach = chi_phi, False   # ai_budget.SoChiPhi (không bắt buộc)
        self.so_lan_goi = 0
        self.cau_hinh = {m: dict(c) for m, c in config.AI_MODELS.items()}   # bản sao: có thể bị bỏ tham số khi API từ chối
        self.ghi_chu = []   # các tham số đã tự bỏ (in cuối lần chạy để ghi vào docs)

    def _tham_so(self, model: str, system: str, tool: dict, user: str) -> dict:
        ch = self.cau_hinh.get(model, {"temperature": None, "ep_tool": False})
        kw = {"model": model, "max_tokens": config.AI_MAX_TOKENS, "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}], "tools": [tool],
              "messages": [{"role": "user", "content": user}], "output_config": {"effort": "low"},
              "tool_choice": {"type": "tool", "name": TOOL} if ch["ep_tool"] else {"type": "auto"}}
        if ch["temperature"] is not None:
            kw["temperature"] = ch["temperature"]
        return kw

    def _bo_tham_so_bi_tu_choi(self, model: str, e: Exception) -> bool:
        """API trả 400 vì tool_choice hoặc temperature: bỏ tham số đó cho mô hình này. True nếu có bỏ (nên thử lại)."""
        if getattr(e, "status_code", None) != 400:
            return False
        ch, chu = self.cau_hinh.get(model), str(e).lower()
        if ch is None:
            return False
        if "tool_choice" in chu and ch["ep_tool"]:
            ch["ep_tool"] = False
        elif "temperature" in chu and ch["temperature"] is not None:
            ch["temperature"] = None
        else:
            return False
        self.ghi_chu.append(f"{model}: API từ chối tham số ({'tool_choice' if 'tool_choice' in chu else 'temperature'}), đã bỏ và thử lại")
        return True

    def _goi_mot_lan(self, kw: dict):
        """Một lần gọi API: kiểm tra số lần và trần tiền TRƯỚC, ghi chi phí SAU."""
        if self.so_lan_goi >= self.max_calls:
            raise HetGioiHan()
        if self.chi_phi and not self.chi_phi.con_du(kw):
            self.het_ngan_sach = True
            raise HetNganSach()
        self.so_lan_goi += 1
        try:
            response = self.client.messages.create(**kw)
        except Exception as e:
            if self.chi_phi:
                self.chi_phi.ghi_loi(kw, e)
            raise
        if self.chi_phi:
            self.chi_phi.ghi_usage(response)
        return response

    def goi(self, model: str, system: str, tool: dict, user: str):
        """Một lần chấm có thử lại. Trả response. Ném LoiAI, HetGioiHan hoặc HetNganSach."""
        loi_cuoi, lan_loi_tam = None, 0
        while True:
            try:
                return self._goi_mot_lan(self._tham_so(model, system, tool, user))
            except HetGioiHan:
                raise
            except Exception as e:   # noqa: BLE001  (phân loại theo mã trạng thái, không phụ thuộc lớp lỗi của thư viện)
                if self._bo_tham_so_bi_tu_choi(model, e):
                    continue
                if not _la_loi_tam_thoi(e) or lan_loi_tam >= config.AI_THU_LAI_TOI_DA:
                    raise LoiAI(f"{type(e).__name__}: {str(e)[:200]}")
                self.ngu(config.AI_CHO_THU_LAI_GIAY[min(lan_loi_tam, len(config.AI_CHO_THU_LAI_GIAY) - 1)])
                lan_loi_tam += 1


def _kiem_diem(task: str, v: dict) -> dict:
    """Kiểm tra đầu vào của tool theo đúng mã hợp lệ trong rating_guide.json. Sai thì ném LoiAI."""
    try:
        diem, _ = nd.kiem_tra_diem(1 if task == "g1" else 3, {k: x for k, x in v.items() if k != "note"})
    except ValueError:
        raise LoiAI("diem_khong_hop_le")
    if set(diem) != ({"nhom"} if task == "g1" else set(nd.ma_tieu_chi_game3())):
        raise LoiAI("thieu_diem")
    return diem


def phan_tich(task: str, response) -> dict:
    """Lấy điểm từ lời gọi tool. Trả {scores, note, model_version_returned, input_tokens, output_tokens}. Ném LoiAI nếu sai."""
    if getattr(response, "stop_reason", None) == "refusal":
        raise LoiAI("bi_tu_choi")
    khoi = next((b for b in response.content if getattr(b, "type", None) == "tool_use" and b.name == TOOL), None)
    if khoi is None or not isinstance(khoi.input, dict):
        raise LoiAI("khong_goi_tool")
    note = str(khoi.input.get("note", ""))[:config.AI_NOTE_TOI_DA]
    return {"scores": _kiem_diem(task, khoi.input), "note": note, "model_version_returned": getattr(response, "model", None),
            "input_tokens": getattr(response.usage, "input_tokens", 0), "output_tokens": getattr(response.usage, "output_tokens", 0),
            "cache_read_tokens": getattr(response.usage, "cache_read_input_tokens", 0) or 0,
            "cache_write_tokens": getattr(response.usage, "cache_creation_input_tokens", 0) or 0}
