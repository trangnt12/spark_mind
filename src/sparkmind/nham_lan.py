"""Ma trận nhầm lẫn từ kiểm định chéo: bảng và hình cho notebook 03.

Số đếm cộng dồn mọi fold của CV 5 lớp x 10 lần, nên mỗi người được đếm 10 lần (một lần mỗi lần lặp).
"""
import matplotlib
matplotlib.use("Agg")   # vẽ ra file, không cần cửa sổ
import matplotlib.pyplot as plt
import pandas as pd

from .modeling import MUC_THU_TU


def bang_ma_tran(ma_tran: dict) -> pd.DataFrame:
    """{mô hình: ma trận 3x3} -> bảng: mỗi dòng một (mô hình, mức thật): số đếm và % theo hàng."""
    dong = []
    for ten, m in ma_tran.items():
        for i, muc in enumerate(MUC_THU_TU):
            tong = int(m[i].sum())
            d = {"mo_hinh": ten, "muc_that": muc, "tong": tong}
            d.update({f"doan_{c}": int(m[i, k]) for k, c in enumerate(MUC_THU_TU)})
            d.update({f"ty_le_doan_{c}_%": round(100 * m[i, k] / tong, 1) if tong else 0.0
                      for k, c in enumerate(MUC_THU_TU)})
            dong.append(d)
    return pd.DataFrame(dong)


def ve_ma_tran(ma_tran: dict, cac_mo_hinh: list, tieu_de: str, duong_dan):
    """Mỗi mô hình một ô 3x3: hàng = mức thật, cột = mức đoán; màu theo % hàng, ghi % trong ô."""
    fig, axs = plt.subplots(1, len(cac_mo_hinh), figsize=(4.6 * len(cac_mo_hinh), 4.2), squeeze=False)
    for ax, ten in zip(axs[0], cac_mo_hinh):
        ty_le = ma_tran[ten] / ma_tran[ten].sum(axis=1, keepdims=True).clip(min=1)
        ax.imshow(ty_le, cmap="Blues", vmin=0, vmax=1)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, f"{100 * ty_le[i, j]:.0f}%", ha="center", va="center",
                        color="white" if ty_le[i, j] > 0.5 else "black")
        ax.set_xticks(range(3), MUC_THU_TU); ax.set_yticks(range(3), MUC_THU_TU)
        ax.set(title=ten, xlabel="Mức mô hình đoán", ylabel="Mức thật")
    fig.suptitle(tieu_de)
    fig.tight_layout(); fig.savefig(duong_dan, dpi=150); plt.close(fig)
