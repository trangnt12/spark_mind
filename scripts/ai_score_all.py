"""AI chấm TOÀN BỘ bài nộp hướng 2 (game 1 và game 3), ghi vào ai_scores với nguon = "toan_bo". Chạy trên máy cục bộ.

  python scripts/ai_score_all.py --dry-run                        # mặc định: chỉ đếm và ước tính tiền, KHÔNG gọi API
  python scripts/ai_score_all.py --data-label thu --task g1 --limit 3 --max-calls 3 --apply     # thử trên dữ liệu thử
  python scripts/ai_score_all.py --apply                          # chạy thật toàn bộ dữ liệu thật (ngày 28/12)

Chạy lại được nhiều lần: mục đã có điểm ok cùng phiên bản prompt được bỏ qua, mục lỗi được chạy lại.
Chỉ chấm người đã hoàn thành và có cho phép AI chấm; email, số điện thoại được che trước khi gửi.
Chỉ ĐỌC participants, game_responses; chỉ GHI ai_scores và audit_log.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import ai_client as ac, ai_prompt as ap, ai_run, ai_scores_store as store, ai_score_full as tb, config
from sparkmind.db import lay_db

GOI_DU_PHONG = 50          # --max-calls mặc định = số mục + chừng này (dành cho các lần thử lại)
BAO_MOI = 50               # chạy thật: cứ chừng này mục thì in tiến độ


def tham_so(argv=None):
    p = argparse.ArgumentParser(description="AI chấm toàn bộ bài nộp hướng 2")
    che_do = p.add_mutually_exclusive_group()
    che_do.add_argument("--dry-run", action="store_true", help="chỉ đếm và ước tính (mặc định)")
    che_do.add_argument("--apply", action="store_true", help="gọi API và ghi điểm")
    p.add_argument("--data-label", choices=config.NHAN_HOP_LE, default=config.NHAN_MAC_DINH)
    p.add_argument("--task", choices=["g1", "g3", "both"], default="both")
    p.add_argument("--limit", type=int, help="chỉ chấm N mục đầu trong số CHƯA chấm")
    p.add_argument("--max-calls", type=int, help=f"giới hạn số lần gọi API (mặc định: số mục + {GOI_DU_PHONG})")
    return p.parse_args(argv)


def lay_viec(db, a, model: str) -> tuple:
    """(mọi mục, việc còn phải làm sau --limit)."""
    muc = tb.tat_ca_muc(db, a.data_label, ("g1", "g3") if a.task == "both" else (a.task,))
    viec = tb.chua_cham(db, muc, model)
    return muc, viec[:a.limit] if a.limit is not None else viec


def in_so_luong(db, a, muc: list, viec: list) -> None:
    nguoi = tb.nguoi_duoc_cham(db, a.data_label)
    bai = {t: len({m["them"]["response_id"] for m in muc if m["task"] == t}) for t in ("g1", "g3")}
    print(f"Prompt {ap.PROMPT_VERSION} | database {config.MONGODB_DB} | nhãn {a.data_label}")
    print(f"Người được chấm (đã hoàn thành + cho phép AI): {len(nguoi)}")
    print(f"Bài nộp: game 1 {bai['g1']}, game 3 {bai['g3']}")
    print(f"Số mục: game 1 {sum(m['task'] == 'g1' for m in muc)} ý, game 3 {sum(m['task'] == 'g3' for m in muc)} ô")
    print(f"Số lượt gọi API dự kiến: {len(viec)} (mục đã có điểm được bỏ qua)")
    che = sum(ap.dung_noi_dung(m["task"], m["noi_dung"])[1] for m, _ in viec)
    print(f"Số chuỗi email/số điện thoại sẽ bị che: {che}")


def in_chi_phi(db, viec: list, model: str) -> None:
    do = tb.token_thuc_do(db, model)
    uoc = tb.phi_thuc_do(viec, do)
    if uoc is None:
        tho = ai_run.uoc_tinh(viec)
        usd = ai_run.tien(model, tho["token_vao"], tho["token_ra"])
        print(f"Chưa đủ số đo thật: ước tính thô (không cache) ~{usd:.2f} USD")
        return
    usd = ai_run.tien(model, uoc["vao"], uoc["ra"], uoc["cache_doc"], uoc["cache_ghi"])
    mau = ", ".join(f"{t}: {v['so_mau']} lần" for t, v in do.items())
    print(f"Chi phí ước tính theo số token đo thật ({mau}): ~{usd:.2f} USD")
    print(f"Cận trên nếu cache không có tác dụng: ~{tb.phi_khong_cache(do, viec, model):.2f} USD "
          f"(ngân sách kế hoạch {config.AI_NGAN_SACH_USD} USD)")


def chay_that(db, a, viec: list, model: str) -> None:
    if not viec:
        return print("Không còn mục nào để chấm.")
    gt = ac.GiaoTiep(ac.tao_client(), a.max_calls if a.max_calls is not None else len(viec) + GOI_DU_PHONG)
    store.tao_chi_muc(db)
    bao = lambda i: print(f"  đã chấm {i}/{len(viec)}", flush=True) if i % BAO_MOI == 0 else None
    tk = ai_run.chay(db, viec, gt, bao)
    ai_run.ghi_audit(db, f"{tb.NGUON}:{a.data_label}", tk, gt.so_lan_goi)
    t = tk["theo_model"].get(model, {"ok": 0, "loi": 0, "token_vao": 0, "token_ra": 0, "cache_doc": 0, "cache_ghi": 0})
    usd = ai_run.tien(model, t["token_vao"], t["token_ra"], t["cache_doc"], t["cache_ghi"])
    print(f"Lần chạy {tk['run_id']}: gọi API {gt.so_lan_goi} lần, ok {t['ok']}, lỗi {t['loi']}, ~{usd:.4f} USD")
    for g in gt.ghi_chu:
        print(f"  Ghi chú tham số: {g}")
    if tk["dung_som"]:
        print(f"ĐÃ DỪNG vì hết --max-calls: còn {tk['dung_som']} mục. Chạy lại lệnh để làm tiếp.")


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = tham_so(argv)
    db, model = lay_db(), config.AI_MODEL_MAC_DINH[0]
    muc, viec = lay_viec(db, a, model)
    in_so_luong(db, a, muc, viec)
    in_chi_phi(db, viec, model)
    if not a.apply:
        return print("\nDRY-RUN: chưa gọi API, chưa ghi gì. Thêm --apply để chạy thật.")
    chay_that(db, a, viec, model)


if __name__ == "__main__":
    main()
