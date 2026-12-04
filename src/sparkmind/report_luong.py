"""Báo cáo số liệu, mục 1, 3, 6: người tham gia hướng 2, luồng mẫu, nhịp thu. CHỈ ĐỌC."""
from collections import Counter
from datetime import timedelta

from .report_chung import bang, dem, theo_phien_ban

A4_CHU = {"1": "Có, thường xuyên", "2": "Có, thỉnh thoảng", "3": "Đã từng, nay không dùng", "4": "Chưa bao giờ"}
A4_NHOM = {"Đang dùng AI (1+2)": ("1", "2"), "Đã từng dùng (3)": ("3",), "Chưa bao giờ (4)": ("4",)}


def _a4(n: dict) -> str:
    return str((n["hv"] or {}).get("a4"))


def muc_1(ds: list) -> str:
    """Bảng source x consent_version x ngày bắt đầu (giờ Việt Nam)."""
    nhom = {}
    for n in ds:
        khoa = (n["bat_dau"].date().isoformat(), n["source"], n["v"])
        nhom.setdefault(khoa, []).append(n["xong"])
    dong = [[*k, len(x), sum(x), len(x) - sum(x)] for k, x in sorted(nhom.items())]
    xong = dem(ds, lambda n: n["xong"])
    dong.append(["**Tổng**", "", "", len(ds), xong, len(ds) - xong])
    cot = ["Ngày bắt đầu (VN)", "source", "consent", "Số người", "Hoàn thành", "Chưa hoàn thành"]
    return "## 1. Người tham gia theo source x consent x ngày bắt đầu\n\n" + bang(cot, dong) + "\n" + _tong_source(ds)


def _tong_source(ds: list) -> str:
    dong = []
    for s in sorted({n["source"] for n in ds}):
        cua_s = [n for n in ds if n["source"] == s]
        dong.append([s, *theo_phien_ban(cua_s, lambda n: True), dem(cua_s, lambda n: not n["xong"])])
    return "Cộng theo source:\n\n" + bang(["source", "v1", "v2", "Tổng", "trong đó chưa hoàn thành"], dong)


def _dong_ma(ds: list, ma: list) -> list:
    """Hai dòng đầu của luồng mẫu. Mã chưa có người thì chưa có consent_version."""
    co_nguoi = {n["code_id"] for n in ds}
    ra = []
    for ten, chon in (("Mã đã tạo (đang có trong DB)", ma), ("Mã đã dùng", [m for m in ma if m.get("is_used")])):
        gan = {m["_id"] for m in chon} & co_nguoi
        v = theo_phien_ban(ds, lambda n: n["code_id"] in gan)
        ra.append([ten, v[0], v[1], len(chon) - v[2], len(chon)])
    return ra


def _buoc() -> list:
    return [("Có người tham gia (đã điền phần A)", lambda n: True),
            ("Đã nộp form B", lambda n: n["hv"] is not None),
            ("Đã nộp C1-C5", lambda n: n["tdg"] is not None),
            ("Đã nộp game 1", lambda n: 1 in n["game"]),
            ("Đã nộp game 2", lambda n: 2 in n["game"]),
            ("Đã nộp game 3", lambda n: 3 in n["game"]),
            ("Hoàn thành cả 3 game", lambda n: {1, 2, 3} <= n["game"]),
            ("(đối chiếu) có completed_at", lambda n: n["xong"])]


def _bang_a4(ds: list) -> str:
    """A4 của người đã nộp đủ 3 game."""
    xong = [n for n in ds if {1, 2, 3} <= n["game"]]
    dong = [[f"{ma} = {chu}", *theo_phien_ban(xong, lambda n, m=ma: _a4(n) == m)] for ma, chu in A4_CHU.items()]
    dong += [[f"**{ten}**", *theo_phien_ban(xong, lambda n, m=cac: _a4(n) in m)] for ten, cac in A4_NHOM.items()]
    khac = theo_phien_ban(xong, lambda n: _a4(n) not in A4_CHU)
    dong += [["Thiếu / giá trị lạ", *khac], ["**Tổng hoàn thành 3 game**", *theo_phien_ban(xong, lambda n: True)]]
    return "A4 trong số người hoàn thành cả 3 game:\n\n" + bang(["A4", "v1", "v2", "Tổng"], dong)


def muc_3(ds: list, ma: list) -> str:
    dong = _dong_ma(ds, ma)
    for ten, dk in _buoc():
        v = theo_phien_ban(ds, dk)
        dong.append([ten, v[0], v[1], 0, v[2]])
    cot = ["Bước", "v1", "v2", "Chưa gắn người", "Tổng"]
    theo_s = Counter((m.get("source"), bool(m.get("is_used"))) for m in ma)
    dong_s = [[s, theo_s[(s, True)] + theo_s[(s, False)], theo_s[(s, True)], theo_s[(s, False)]]
              for s in sorted({k[0] for k in theo_s}, key=str)]
    return ("## 3. Luồng mẫu hướng 2\n\n" + bang(cot, dong) + "\nMã theo source:\n\n"
            + bang(["source", "đã tạo", "đã dùng", "chưa dùng"], dong_s) + "\n" + _bang_a4(ds))


def muc_6(ds: list, hom_nay) -> str:
    """Số người bắt đầu và hoàn thành mỗi ngày (giờ Việt Nam), kể cả ngày không có ai."""
    ngay, cuoi = min(n["bat_dau"].date() for n in ds) if ds else hom_nay, hom_nay
    dong, cong = [], 0
    while ngay <= cuoi:
        bd = [n for n in ds if n["bat_dau"].date() == ngay]
        xong = dem(ds, lambda n: n["xong"] and n["xong_luc"].date() == ngay)
        cong += xong
        ten = f"{ngay.isoformat()} (hôm nay, chưa hết ngày)" if ngay == hom_nay else ngay.isoformat()
        dong.append([ten, len(bd), dem(bd, lambda n: n["source"] == "hired_team"),
                     dem(bd, lambda n: n["source"] == "volunteer"), xong, cong])
        ngay += timedelta(days=1)
    cot = ["Ngày (VN)", "Bắt đầu", "- hired_team", "- volunteer", "Hoàn thành trong ngày", "Hoàn thành cộng dồn"]
    return "## 6. Nhịp thu theo ngày\n\n" + bang(cot, dong)
