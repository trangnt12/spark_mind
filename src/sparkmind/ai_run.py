"""Một lần chạy AI chấm điểm: chọn việc cần làm, dry-run (không gọi API, không ghi), chạy thật, tóm tắt, audit.

Logic nằm ở đây để scripts/ai_score.py chỉ đọc tham số và in kết quả. Chỉ chạy cục bộ.
"""
import uuid
from collections import defaultdict

from . import ai_client as ac, ai_prompt as ap, ai_scores_store as store, config, rating_sample as rs
from .audit import write_audit

TOKEN_RA_UOC_TINH = 150   # ước lượng thô số token đầu ra mỗi mục (chỉ để dry-run)


def chon_viec(db, muc: list, models: list, force: bool, retry_errors: bool) -> tuple:
    """(danh sách (mục, mô hình) cần gọi, số bị bỏ qua). Mặc định bỏ qua ok và lỗi cũ; --retry-errors chỉ lấy lỗi cũ; --force lấy tất cả."""
    viec, bo_qua = [], 0
    for m in muc:
        for model in models:
            tt = store.trang_thai(db, m["item_code"], model, ap.PROMPT_VERSION)
            if force or (tt == "error" if retry_errors else tt is None):
                viec.append((m, model))
            else:
                bo_qua += 1
    return viec, bo_qua


def uoc_tinh(viec: list) -> dict:
    """Số lần gọi và số token ước lượng thô (1 token ~ 2.5 ký tự tiếng Việt). Không gọi API."""
    he_thong = {t: len(ap.dung_system(t)) for t in ("g1", "g3")}
    vao = sum((he_thong[m["task"]] + len(ap.dung_noi_dung(m["task"], m["noi_dung"])[0])) / 2.5 for m, _ in viec)
    return {"so_lan_goi": len(viec), "token_vao": int(vao), "token_ra": len(viec) * TOKEN_RA_UOC_TINH}


def tien(model: str, vao: int, ra: int, cache_doc: int = 0, cache_ghi: int = 0) -> float | None:
    """USD của một mô hình; None khi chưa điền giá. vao = token đầu vào thường (không gồm cache)."""
    c = config.AI_MODELS[model]
    gia = [c.get(k) for k in ("gia_vao", "gia_ra", "gia_cache_ghi", "gia_cache_doc")]
    if None in gia:
        return None
    return (vao * gia[0] + ra * gia[1] + cache_ghi * gia[2] + cache_doc * gia[3]) / 1_000_000


def dem_toan_bo(db) -> dict:
    """Chỉ ĐẾM số mục g1 (ý hợp lệ) và g3 (ô đủ) của mọi bài đã nộp trong game_responses, theo nhãn dữ liệu. Không gọi API, không ghi gì."""
    kq = {}
    for nhan in config.NHAN_HOP_LE:
        kq[nhan] = {"g1": sum(len(v) for v in rs._phan1_theo_nguoi(db, nhan).values()),
                    "g3": sum(len(v) for v in rs._phan2_theo_nguoi(db, nhan).values())}
    return kq


def uoc_toan_bo(muc: list, dem: dict) -> dict:
    """Ước lượng token cho TOÀN BỘ dữ liệu: token trung bình mỗi mục của đợt đang chạy x số mục toàn bộ (dem = {'g1': n, 'g3': n}).
    Không cache: mỗi lần gọi trả đủ system. Có cache: system ghi một lần rồi đọc (cận dưới: giả sử cache không hết hạn giữa chừng)."""
    kq = {"khong_cache": {"vao": 0}, "co_cache": {"vao": 0, "cache_doc": 0, "cache_ghi": 0}, "ra": 0, "so_muc": 0}
    for task in ("g1", "g3"):
        mt, n = [m for m in muc if m["task"] == task], dem.get(task, 0)
        if not mt or not n:
            continue
        he = len(ap.dung_system(task)) / 2.5
        nguoi = sum(len(ap.dung_noi_dung(task, m["noi_dung"])[0]) for m in mt) / len(mt) / 2.5
        kq["khong_cache"]["vao"] += int(n * (he + nguoi))
        kq["co_cache"]["vao"] += int(n * nguoi)
        kq["co_cache"]["cache_doc"] += int((n - 1) * he)
        kq["co_cache"]["cache_ghi"] += int(he)
        kq["ra"] += n * TOKEN_RA_UOC_TINH
        kq["so_muc"] += n
    return kq


def _tai_lieu(m: dict, model: str, run_id: str, kq: dict | None, loi: str | None) -> dict:
    """Tài liệu ai_scores. Chỉ có các trường được phép (không participant_id, email, mã tham gia, IP)."""
    goc = {"item_code": m["item_code"], "task": m["task"], "model": model, "prompt_version": ap.PROMPT_VERSION, "run_id": run_id,
           **m.get("them", {})}   # AI chấm toàn bộ: nguon, response_id, khoa
    if loi:
        return {**goc, "model_version_returned": None, "scores": None, "note": None, "status": "error", "error_message": loi,
                "input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0}
    return {**goc, **kq, "status": "ok", "error_message": None}


def _cham_mot(gt, he_thong: dict, tool: dict, m: dict, model: str, run_id: str) -> tuple:
    """Chấm một mục. Trả (tài liệu, số lần che). Lỗi của mục thành status error; HetGioiHan thì cho nổi lên."""
    user, che = ap.dung_noi_dung(m["task"], m["noi_dung"])
    try:
        kq = ac.phan_tich(m["task"], gt.goi(model, he_thong[m["task"]], tool[m["task"]], user))
    except ac.LoiAI as e:
        return _tai_lieu(m, model, run_id, None, str(e)), che
    return _tai_lieu(m, model, run_id, kq, None), che


def chay(db, viec: list, gt, bao=None) -> dict:
    """Chạy thật. Dừng êm khi hết --max-calls. Trả tóm tắt: ok/lỗi/token theo mô hình, số lần che, có dừng sớm không."""
    run_id = uuid.uuid4().hex[:12]
    he_thong = {t: ap.dung_system(t) for t in {m["task"] for m, _ in viec}}
    tool = {t: ap.dung_tool(t) for t in he_thong}
    tk = {"run_id": run_id, "theo_model": defaultdict(lambda: {"ok": 0, "loi": 0, "token_vao": 0, "token_ra": 0, "cache_doc": 0, "cache_ghi": 0}), "che": 0, "dung_som": 0}
    for i, (m, model) in enumerate(viec):
        try:
            doc, che = _cham_mot(gt, he_thong, tool, m, model, run_id)
        except ac.HetGioiHan:
            tk["dung_som"] = len(viec) - i
            break
        store.ghi(db, doc)
        t = tk["theo_model"][model]
        t["ok" if doc["status"] == "ok" else "loi"] += 1
        t["token_vao"] += doc["input_tokens"]
        t["token_ra"] += doc["output_tokens"]
        t["cache_doc"] += doc["cache_read_tokens"]   # mỗi lần gọi chỉ cộng token cache MỘT lần
        t["cache_ghi"] += doc["cache_write_tokens"]
        tk["che"] += che
        if bao:
            bao(i + 1)   # báo tiến độ (chạy lâu)
    tk["theo_model"] = dict(tk["theo_model"])
    return tk


def ghi_audit(db, ten_dot: str, tk: dict, so_lan_goi: int) -> None:
    """Một bản ghi audit_log cho lần chạy thật. Tên khóa tránh chữ 'token' vì audit tự bỏ các khóa có vẻ bí mật."""
    t = tk["theo_model"]
    write_audit(db, None, "ai_score_run", store.COL_AI, tk["run_id"],
                {"dot": ten_dot, "so_muc": sum(v["ok"] + v["loi"] for v in t.values()), "models": sorted(t), "prompt_version": ap.PROMPT_VERSION,
                 "so_lan_goi": so_lan_goi, "tong_vao": sum(v["token_vao"] for v in t.values()), "tong_ra": sum(v["token_ra"] for v in t.values()),
                 "so_lan_che": tk["che"]})
