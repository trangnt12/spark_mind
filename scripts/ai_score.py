"""Cho AI (Claude API) chấm điểm game 1 và game 3 của một đợt chấm, ghi vào collection ai_scores. Chạy trên máy cục bộ.

  python scripts/ai_score.py                                  # liệt kê các đợt chấm rồi dừng
  python scripts/ai_score.py --batch pilot_28_11              # dry-run (mặc định): chỉ đếm và ước lượng, KHÔNG gọi API, KHÔNG ghi gì
  python scripts/ai_score.py --batch pilot_28_11 --limit 2 --apply            # chạy thật 2 mục đầu
  python scripts/ai_score.py --batch pilot_28_11 --apply --model claude-sonnet-5-5
  python scripts/ai_score.py --batch pilot_28_11 --apply --retry-errors       # chỉ chạy lại mục lỗi
  python scripts/ai_score.py --batch pilot_28_11 --apply --force              # ghi đè kết quả ok đã có

Cần ANTHROPIC_API_KEY trong .env và pip install -r requirements-analysis.txt. Không in khóa API hay chuỗi kết nối.
Chỉ ĐỌC rating_items; chỉ GHI ai_scores và audit_log. Không đụng điểm người chấm.
Chỉ gửi bài của người đã đồng ý bản consent có điều khoản AI (v2 trở lên, hoặc v1 đã xác nhận lại v2: consent_reconfirmed.version = "v2"); người còn lại bị bỏ qua và đếm ở "skipped_no_ai_consent".
Không có tham số nào để bỏ qua kiểm tra này. Xem số liệu consent: python scripts/consent_report.py
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import ai_client as ac, ai_prompt as ap, ai_run, ai_scores_store as store, config
from sparkmind.db import lay_db


def liet_ke_dot(db) -> None:
    print("Chưa chọn đợt. Các đợt chấm hiện có (dùng --batch <tên>):")
    for d in db["rating_batches"].find({}, {"name": 1, "data_label": 1, "locked": 1}).sort("name", 1):
        so = {g: db[store.COL_MUC].count_documents({"rating_batch": d["name"], "game": g}) for g in (1, 3)}
        print(f"  {d['name']:<20} nhãn={d['data_label']:<6} khóa={'có' if d.get('locked') else 'chưa'}  mục g1={so[1]}, g3={so[3]}")


def in_uoc_dot(muc: list, viec: list, models: list) -> None:
    """Ước lượng tiền cho đợt đang chạy (đúng các lần gọi sẽ chạy), có và không có cache."""
    dem = {t: sum(m["task"] == t for m, _ in viec) // max(1, len(models)) for t in ("g1", "g3")}
    uoc = ai_run.uoc_toan_bo(muc, dem)
    print("\n--- Ước lượng tiền cho ĐỢT NÀY (mỗi mô hình) ---")
    in_uoc(uoc, dem, models)


def in_uoc(uoc: dict, dem: dict, models: list) -> None:
    k, c = uoc["khong_cache"], uoc["co_cache"]
    print(f"Tổng {uoc['so_muc']} mục (g1 {dem['g1']}, g3 {dem['g3']}). Token ra ước ~{uoc['ra']} (chưa tính token suy nghĩ).")
    print(f"  Không cache: vào ~{k['vao']}")
    print(f"  Có cache:    vào thường ~{c['vao']}, đọc cache ~{c['cache_doc']}, ghi cache ~{c['cache_ghi']} (cận dưới: giả sử cache không hết hạn giữa chừng; chỉ cache được nếu phần đầu đủ dài)")
    for m in models:
        in_tien_toan_bo(m, uoc)


def in_toan_bo(db, muc: list, models: list) -> None:
    """Ước lượng chi phí cho TOÀN BỘ game_responses hợp lệ (chỉ đếm, không gọi API), có và không có cache."""
    dem = ai_run.dem_toan_bo(db)
    tong = {t: sum(v[t] for v in dem.values()) for t in ("g1", "g3")}
    print("\n--- Ước lượng cho TOÀN BỘ dữ liệu hiện có (token trung bình mỗi mục của đợt này x số mục toàn bộ) ---")
    for nhan, v in dem.items():
        print(f"  nhãn {nhan}: g1 {v['g1']} ý hợp lệ, g3 {v['g3']} ô")
    in_uoc(ai_run.uoc_toan_bo(muc, tong), tong, models)


def in_tien_toan_bo(m: str, uoc: dict) -> None:
    k, c = uoc["khong_cache"], uoc["co_cache"]
    a = ai_run.tien(m, k["vao"], uoc["ra"])
    b = ai_run.tien(m, c["vao"], uoc["ra"], c["cache_doc"], c["cache_ghi"])
    if a is None:
        print(f"  {m}: chưa có giá trong config.AI_MODELS nên chưa tính tiền; ngân sách kế hoạch {config.AI_NGAN_SACH_USD} USD. Điền giá để so với ngân sách.")
        return
    ns = config.AI_NGAN_SACH_USD
    print(f"  {m}: không cache ~{a:.2f} USD ({'VƯỢT' if a > ns else 'trong'} ngân sách {ns} USD), có cache ~{b:.2f} USD ({'VƯỢT' if b > ns else 'trong'} ngân sách)")


def in_dry_run(db, muc: list, viec: list, bo_qua: int, models: list, max_calls: int, bo_consent: int) -> None:
    uoc = ai_run.uoc_tinh(viec)
    print(f"Prompt: {ap.PROMPT_VERSION} | mô hình: {', '.join(models)} | database: {config.MONGODB_DB}")
    print(f"Mục g1: {sum(m['task'] == 'g1' for m in muc)}, mục g3: {sum(m['task'] == 'g3' for m in muc)}; bỏ qua (đã có): {bo_qua}")
    print(f"skipped_no_ai_consent: {bo_consent} (mục của người chưa đồng ý bản có điều khoản AI, sẽ KHÔNG gửi cho AI)")
    print(f"Số lần gọi API dự kiến: {uoc['so_lan_goi']} (giới hạn --max-calls {max_calls})")
    print(f"Token ước lượng thô: vào ~{uoc['token_vao']}, ra ~{uoc['token_ra']}")
    gia = [m for m in models if config.AI_MODELS[m]["gia_vao"] is None]
    if gia:
        print(f"Chưa có giá cho {', '.join(gia)} trong config.AI_MODELS: chỉ in số token, không in tiền.")
    if uoc["so_lan_goi"] > max_calls:
        print(f"CHÚ Ý: dự kiến vượt --max-calls, lần chạy thật sẽ dừng sau {max_calls} lần gọi.")
    in_uoc_dot(muc, viec, models)
    in_toan_bo(db, muc, models)
    print("\nDRY-RUN: chưa gọi API, chưa ghi gì. Thêm --apply để chạy thật.")


def in_tom_tat(tk: dict, bo_qua: int, gt, bo_consent: int) -> None:
    print(f"\nXong lần chạy {tk['run_id']}: gọi API {gt.so_lan_goi} lần, bỏ qua {bo_qua} mục, che {tk['che']} chuỗi email/số điện thoại.")
    print(f"skipped_no_ai_consent: {bo_consent}")
    for model, t in tk["theo_model"].items():
        tien = ai_run.tien(model, t["token_vao"], t["token_ra"], t["cache_doc"], t["cache_ghi"])
        gia = f", ~{tien:.4f} USD" if tien is not None else ""
        print(f"  {model}: ok {t['ok']}, lỗi {t['loi']}, token vào {t['token_vao']}, ra {t['token_ra']}, cache đọc {t['cache_doc']}, ghi {t['cache_ghi']}{gia}")
    for g in gt.ghi_chu:
        print(f"  Ghi chú tham số: {g}  (ghi vào docs)")
    if tk["dung_som"]:
        print(f"ĐÃ DỪNG vì hết --max-calls: còn {tk['dung_som']} lần chấm chưa chạy. Chạy lại lệnh cũ để làm tiếp (mục ok được bỏ qua).")


def kiem_tham_so(a, models: list) -> None:
    sai = [m for m in models if m not in config.AI_MODELS]
    if sai:
        sys.exit(f"Mô hình chưa khai báo trong config.AI_MODELS: {', '.join(sai)}")
    if a.force and a.retry_errors:
        sys.exit("Không dùng cùng lúc --force và --retry-errors.")


def lay_muc(db, a) -> tuple:
    """(mục được phép gửi, số mục bỏ vì chưa đồng ý bản có điều khoản AI). --limit áp dụng SAU khi lọc consent."""
    muc = store.muc_cua_dot(db, a.batch, ["g1", "g3"] if a.task == "both" else [a.task])
    if not muc:
        sys.exit(f"Đợt '{a.batch}' không có mục nào (sai tên đợt?).")
    muc, bo_consent = store.loc_theo_consent(db, a.batch, muc)
    return (muc[:a.limit] if a.limit else muc), bo_consent


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="AI chấm điểm game 1 và game 3 (chạy cục bộ)")
    p.add_argument("--batch", help="tên đợt chấm")
    p.add_argument("--task", choices=["g1", "g3", "both"], default="both")
    p.add_argument("--model", action="append", help="tên mô hình, lặp lại được (mặc định: claude-sonnet-5-5)")
    p.add_argument("--limit", type=int, help="chỉ chạy N mục đầu (thử nhanh)")
    p.add_argument("--apply", action="store_true", help="gọi API và ghi ai_scores (mặc định chỉ dry-run)")
    p.add_argument("--force", action="store_true", help="chạy lại và ghi đè cả mục đã ok")
    p.add_argument("--retry-errors", action="store_true", help="chỉ chạy lại các mục lỗi")
    p.add_argument("--max-calls", type=int, default=config.AI_MAX_CALLS_MAC_DINH, help="giới hạn số lần gọi API trong một lần chạy")
    a = p.parse_args(argv)
    models = a.model or list(config.AI_MODEL_MAC_DINH)
    kiem_tham_so(a, models)
    db = lay_db()
    if not a.batch:
        return liet_ke_dot(db)
    muc, bo_consent = lay_muc(db, a)
    viec, bo_qua = ai_run.chon_viec(db, muc, models, a.force, a.retry_errors)
    if not a.apply:
        return in_dry_run(db, muc, viec, bo_qua, models, a.max_calls, bo_consent)
    if not viec:
        return print(f"Không có mục nào để chạy. skipped_no_ai_consent: {bo_consent}")
    gt = ac.GiaoTiep(ac.tao_client(), a.max_calls)
    store.tao_chi_muc(db)
    tk = ai_run.chay(db, viec, gt)
    ai_run.ghi_audit(db, a.batch, tk, gt.so_lan_goi)
    in_tom_tat(tk, bo_qua, gt, bo_consent)


if __name__ == "__main__":
    main()
