"""AI chấm TOÀN BỘ bài nộp hướng 2 (game 1 và game 3), ghi vào ai_scores với nguon = "toan_bo". Chạy trên máy cục bộ.

  python scripts/ai_score_all.py --dry-run                        # mặc định: chỉ đếm và ước tính tiền, KHÔNG gọi API
  python scripts/ai_score_all.py --data-label thu --task g1 --limit 3 --max-calls 3 --apply     # thử trên dữ liệu thử
  python scripts/ai_score_all.py --apply                          # chạy thật toàn bộ dữ liệu thật (ngày 28/12)

Chạy lại được nhiều lần: mục đã có điểm ok cùng phiên bản prompt được bỏ qua, mục lỗi được chạy lại.
Ngân sách: cộng dồn tiền thật theo usage (mọi lần chạy, ghi ở outputs/ai_score_all_cost.jsonl, KHÔNG xóa file này);
trước mỗi lượt, nếu có thể vượt --budget-usd (mặc định 4.5) thì dừng. Người trong mẫu chấm tay được chấm trước.
Chỉ chấm người đã hoàn thành và có cho phép AI chấm; email, số điện thoại được che trước khi gửi.
Chỉ ĐỌC participants, game_responses; chỉ GHI ai_scores và audit_log.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import ai_budget, ai_client as ac, ai_prompt as ap, ai_run, ai_scores_store as store, ai_score_full as tb, config
from sparkmind.db import lay_db

GOI_DU_PHONG = 50          # --max-calls mặc định = số mục + chừng này (dành cho các lần thử lại)
BAO_MOI = 50               # chạy thật: cứ chừng này mục thì in tiến độ và tiền cộng dồn
SO_CHI_PHI = config.ROOT / "outputs" / "ai_score_all_cost.jsonl"   # sổ chi phí, cộng dồn giữa các lần chạy


def tham_so(argv=None):
    p = argparse.ArgumentParser(description="AI chấm toàn bộ bài nộp hướng 2")
    che_do = p.add_mutually_exclusive_group()
    che_do.add_argument("--dry-run", action="store_true", help="chỉ đếm và ước tính (mặc định)")
    che_do.add_argument("--apply", action="store_true", help="gọi API và ghi điểm")
    p.add_argument("--data-label", choices=config.NHAN_HOP_LE, default=config.NHAN_MAC_DINH)
    p.add_argument("--task", choices=["g1", "g3", "both"], default="both")
    p.add_argument("--limit", type=int, help="chỉ chấm N mục đầu trong số CHƯA chấm")
    p.add_argument("--max-calls", type=int, help=f"giới hạn số lần gọi API (mặc định: số mục + {GOI_DU_PHONG})")
    p.add_argument("--budget-usd", type=float, default=config.AI_TRAN_USD, help="dừng trước khi vượt số tiền này")
    a = p.parse_args(argv)
    if not 0 < a.budget_usd <= config.AI_NGAN_SACH_USD:
        p.error(f"--budget-usd phải lớn hơn 0 và không quá {config.AI_NGAN_SACH_USD}")
    return a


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
    mau = tb.nguoi_trong_mau(db, a.data_label)
    print(f"Người trong mẫu chấm tay (chấm trước): {len(mau)}; số mục của họ còn phải chấm: "
          f"{sum(m['pid'] in mau for m, _ in viec)}")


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


def in_ket_qua(viec: list, tk: dict, gt, so) -> None:
    t = tk["theo_model"].values()
    print(f"Lần chạy {tk['run_id']}: gọi API {gt.so_lan_goi} lần, ok {sum(v['ok'] for v in t)}, "
          f"lỗi {sum(v['loi'] for v in t)}")
    print(f"Đã tiêu cộng dồn (mọi lần chạy): {so.thuc:.4f} USD"
          + (f" + {so.treo:.4f} USD có thể đã tính (hết giờ chờ)" if so.treo else ""))
    for g in gt.ghi_chu:
        print(f"  Ghi chú tham số: {g}")
    if not tk["dung_som"]:
        return
    con = viec[len(viec) - tk["dung_som"]:]
    ly_do = f"sắp vượt trần {so.tran_usd} USD" if gt.het_ngan_sach else "hết --max-calls"
    print(f"ĐÃ DỪNG vì {ly_do}: còn {len(con)} mục thuộc {len({m['them']['response_id'] for m, _ in con})} bài "
          "chưa chấm. Những gì đã chấm đã được lưu.")


def chay_that(db, a, viec: list, model: str) -> None:
    if not viec:
        return print("Không còn mục nào để chấm.")
    so = ai_budget.SoChiPhi(model, a.budget_usd, SO_CHI_PHI, f"{config.MONGODB_DB}:{a.data_label}")
    max_calls = a.max_calls if a.max_calls is not None else len(viec) + GOI_DU_PHONG
    gt = ac.GiaoTiep(ac.tao_client(), max_calls, chi_phi=so)
    store.tao_chi_muc(db)
    print(f"Trần tiền {a.budget_usd} USD; đã tiêu từ các lần trước: {so.tong:.4f} USD")
    bao = lambda i: print(f"  đã chấm {i}/{len(viec)}, đã tiêu {so.tong:.4f} USD", flush=True) if i % BAO_MOI == 0 else None
    tk = ai_run.chay(db, viec, gt, bao)
    ai_run.ghi_audit(db, f"{tb.NGUON}:{a.data_label}", tk, gt.so_lan_goi)
    in_ket_qua(viec, tk, gt, so)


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
