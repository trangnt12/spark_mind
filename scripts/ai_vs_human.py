"""So điểm AI (ai_scores) với điểm người chấm (ratings) của một đợt. CHỈ ĐỌC MongoDB; chỉ ghi một file CSV vào outputs/ (không commit).

  python scripts/ai_vs_human.py --batch pilot_28_11                          # mọi mô hình có điểm AI của prompt hiện tại
  python scripts/ai_vs_human.py --batch pilot_28_11 --model claude-sonnet-5-5 --prompt-version v0

Phần 1: tỷ lệ đồng ý thô, kappa, bảng nhầm lẫn. Phần 2: tỷ lệ đồng ý thô, kappa trọng số bậc hai, tương quan Spearman cho từng tiêu chí.
So AI với từng người chấm và với "đồng thuận của hai người" (chỉ mục hai người cùng chọn). Cuối cùng liệt kê mục AI lệch để xem lại.
"""
import argparse
import csv
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import ai_compare as cp, ai_prompt as ap, config
from sparkmind.ai_scores_store import COL_AI
from sparkmind.db import lay_db


def _f(v) -> str:
    return "n/a" if v is None else f"{v:.3f}"


def in_g1(g1: dict) -> None:
    print("\n=== PHẦN 1 (game 1): AI so với người chấm ===")
    for n, t in g1.items():
        print(f"[{n}] số mục {t['so_muc']}  đồng ý thô {_f(t['dong_y_tho'])}  kappa {_f(t['kappa'])}")
    ten = next(iter(g1))
    for n, t in g1.items():
        if t["so_muc"]:
            print(f"\nBảng nhầm lẫn [{n}] (hàng = AI, cột = người), thứ tự {' '.join(t['nhan'])}:")
            for ma, hang in zip(t["nhan"], t["bang_nham"]):
                print(f"  {ma}: {' '.join(f'{x:>3}' for x in hang)}")
    del ten


def in_g3(g3: dict) -> None:
    print("\n=== PHẦN 2 (game 3): AI so với người chấm, từng tiêu chí ===")
    for tc, theo in g3.items():
        for n, t in theo.items():
            print(f"{tc:<11}[{n}] số mục {t['so_muc']:>3}  đồng ý thô {_f(t['dong_y_tho'])}  kappa trọng số {_f(t['kappa_trong_so'])}  Spearman {_f(t['spearman'])}")


def in_lech(lech: list, raters: list) -> None:
    print(f"\n=== Mục AI lệch khỏi người chấm: {len(lech)} ===")
    for d in lech:
        nguoi = "; ".join(f"{n}={_gon(d['nguoi'][n])}" for n in raters if n in d["nguoi"])
        print(f"{d['item_code']} | {cp._rut_gon(d['noi_dung'])}\n   người: {nguoi} | AI: {_gon(d['ai']['scores'])} | ghi chú AI: {d['ai'].get('note')}")


def _gon(diem: dict) -> str:
    return "/".join(str(v) for v in diem.values())


def ghi_csv(dong: list, raters: list, ten_dot: str, model: str, pv: str) -> str:
    bang = cp.dong_csv(dong, raters)
    duong_dan = config.ROOT / "outputs" / f"ai_vs_human_{ten_dot}_{model}_{pv}.csv"
    cot = list(dict.fromkeys(k for r in bang for k in r))
    with open(duong_dan, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(bang)
    return str(duong_dan.relative_to(config.ROOT)).replace("\\", "/")


def bao_cao_mot_model(db, ten_dot: str, model: str, pv: str, nhan_dot: str) -> None:
    raters, dong = cp.doc_dong(db, ten_dot, model, pv)
    print(f"\n######## đợt {ten_dot} | mô hình {model} | prompt {pv} | người chấm: {', '.join(raters)} | mục có điểm AI: {len(dong)}")
    if nhan_dot == "pilot":
        print(">>> CHỈ ĐỂ CHỈNH PROMPT, KHÔNG BÁO CÁO (đợt pilot) <<<")
    if not dong:
        print("Không có mục nào để so.")
        return
    kq = cp.so_sanh(dong, raters)
    in_g1(kq["g1"])
    in_g3(kq["g3"])
    in_lech(cp.muc_lech(dong), raters)
    print(f"\nĐã ghi bảng chi tiết: {ghi_csv(dong, raters, ten_dot, model, pv)} (không commit)")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="So điểm AI với điểm người chấm (chỉ đọc)")
    p.add_argument("--batch", required=True, help="tên đợt chấm")
    p.add_argument("--prompt-version", default=ap.PROMPT_VERSION)
    p.add_argument("--model", help="một mô hình (mặc định: mọi mô hình có điểm AI trong đợt)")
    a = p.parse_args(argv)
    db = lay_db()
    dot = db["rating_batches"].find_one({"name": a.batch})
    if not dot:
        sys.exit(f"Không có đợt '{a.batch}'.")
    models = [a.model] if a.model else sorted(db[COL_AI].distinct("model", {"prompt_version": a.prompt_version}))
    if not models:
        sys.exit("Chưa có điểm AI nào cho prompt_version này. Chạy scripts/ai_score.py --apply trước.")
    for m in models:
        bao_cao_mot_model(db, a.batch, m, a.prompt_version, dot["data_label"])


if __name__ == "__main__":
    main()
