"""Kiểm tra AI chấm điểm: KHÔNG gọi API thật (client giả), dùng mongomock. Xem src/sparkmind/ai_*.py và scripts/ai_score.py."""
import sys
from pathlib import Path
from types import SimpleNamespace

import mongomock
import pytest
from pymongo.errors import DuplicateKeyError

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import ai_score  # noqa: E402
from sparkmind import ai_client as ac, ai_compare as cp, ai_prompt as ap, ai_run, ai_scores_store as store, config  # noqa: E402

PID = "P-SECRET-123"


class LoiGia(Exception):
    def __init__(self, ma, chu="loi"):
        super().__init__(chu)
        self.status_code = ma


def tra(task="g1", **diem):
    """Một phản hồi giả có gọi tool ghi_diem."""
    mac_dinh = {"nhom": "A"} if task == "g1" else {"them_y_moi": 3, "khac_goc": 2, "kha_thi": 4}
    kq = {**mac_dinh, **diem, "note": "ghi chú"}
    return SimpleNamespace(stop_reason="tool_use", model="model-tra-ve", usage=SimpleNamespace(input_tokens=10, output_tokens=5),
                           content=[SimpleNamespace(type="tool_use", name="ghi_diem", input=kq)])


class ClientGia:
    """Client giả: mỗi lần gọi lấy kết quả kế tiếp trong ds (ngoại lệ thì ném); hết thì trả điểm mặc định theo tool."""
    def __init__(self, ds=None):
        self.ds, self.goi = list(ds or []), []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        self.goi.append(kw)
        if self.ds:
            r = self.ds.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        return tra("g1" if "nhom" in kw["tools"][0]["input_schema"]["properties"] else "g3")


def tao_db(consent_version="v2"):
    """consent_version: phiên bản đồng ý của người làm bài (None = bản ghi cũ không có trường này)."""
    db = mongomock.MongoClient().spark_mind
    db.participants.insert_one({"_id": PID, "data_label": "pilot", **({"consent_version": consent_version} if consent_version else {})})
    db.rating_batches.insert_one({"name": "b", "data_label": "pilot", "raters": ["r1", "r2"], "locked": False})
    muc = [("G1-0001", 1, {"do_vat": "Gạch", "cong_dung": "Xếp bồn hoa, liên hệ a@b.vn hoặc 0912 345 678"}),
           ("G1-0002", 1, {"do_vat": "Gạch", "cong_dung": "Làm ghế"}),
           ("G3-0001", 3, {"tinh_huong": "Rác nhựa", "ai_goc": "Đặt thùng rác", "y_tuong": "Cốc riêng giảm giá"})]
    for i, (ma, g, nd_) in enumerate(muc, 1):
        db.rating_items.insert_one({"item_code": ma, "game": g, "noi_dung": nd_, "participant_id": PID, "data_label": "pilot", "rating_batch": "b",
                                    "bai_ma": "B-0001", "thu_tu": i, "prompt_id": "x"})
    return db


def viec_cua(db, tasks=("g1", "g3"), models=("claude-sonnet-5-5",), **kw):
    muc = store.muc_cua_dot(db, "b", list(tasks))
    return ai_run.chon_viec(db, muc, list(models), kw.get("force", False), kw.get("retry_errors", False))


def chay(db, client, **kw):
    viec, _ = viec_cua(db, **kw)
    return ai_run.chay(db, viec, ac.GiaoTiep(client, 100, ngu=lambda s: None))


# ---------- prompt ----------
def test_prompt_che_email_sdt_va_khong_chua_ma_nguoi():
    db = tao_db()
    muc = store.muc_cua_dot(db, "b", ["g1", "g3"])
    assert all(set(m) == {"item_code", "task", "noi_dung"} for m in muc)   # không có participant_id, nhãn, mã bài
    user, che = ap.dung_noi_dung("g1", muc[0]["noi_dung"])
    assert che == 2 and "a@b.vn" not in user and "0912" not in user and ap.CHE in user
    toan = user + ap.dung_system("g1") + ap.dung_system("g3") + ap.dung_noi_dung("g3", muc[2]["noi_dung"])[0]
    assert PID not in toan and "G1-0001" not in toan and "B-0001" not in toan


def test_system_co_huong_dan_va_quy_uoc_dung_game():
    s1, s3 = ap.dung_system("g1"), ap.dung_system("g3")
    assert "Đựng và chứa" in s1 and "Công dụng thông thường đã nêu sẵn trong đề" in s1 and "không thấp hơn 1" not in s1
    assert "không thấp hơn 1" in s3 and "them_y_moi" in s3 and "Công dụng thông thường đã nêu sẵn trong đề" not in s3
    assert ap.PROMPT_VERSION == "v1" and all("Quy tắc chung" in s and "Bảo mật và đạo đức" in s for s in (s1, s3))


def test_tool_schema_dung_ma_hop_le():
    t1, t3 = ap.dung_tool("g1"), ap.dung_tool("g3")
    assert t1["input_schema"]["properties"]["nhom"]["enum"] == list("ABCDEFGH") + ["X"]
    assert t3["input_schema"]["properties"]["kha_thi"]["enum"] == [1, 2, 3, 4, 5, "X"]
    assert t3["input_schema"]["required"] == ["them_y_moi", "khac_goc", "kha_thi", "note"] and t3["name"] == "ghi_diem"


# ---------- phân tích kết quả ----------
def test_phan_tich_hop_le_va_cat_note():
    r = tra("g3")
    r.content[0].input["note"] = "x" * 500
    kq = ac.phan_tich("g3", r)
    assert kq["scores"] == {"them_y_moi": 3, "khac_goc": 2, "kha_thi": 4} and len(kq["note"]) == 200 and kq["model_version_returned"] == "model-tra-ve"
    assert ac.phan_tich("g3", tra("g3", kha_thi="X"))["scores"]["kha_thi"] == "X"


@pytest.mark.parametrize("task,r", [("g1", tra("g1", nhom="Z")), ("g3", tra("g3", kha_thi=6)), ("g3", tra("g3", kha_thi=True)),
                                    ("g1", SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text")], usage=None)),
                                    ("g1", SimpleNamespace(stop_reason="refusal", content=[], usage=None))])
def test_phan_tich_khong_hop_le(task, r):
    with pytest.raises(ac.LoiAI):
        ac.phan_tich(task, r)


# ---------- chạy, trùng lặp, lỗi ----------
def test_chay_lai_khong_tao_trung_va_khong_chua_thong_tin_ca_nhan():
    db = tao_db()
    store.tao_chi_muc(db)
    tk = chay(db, ClientGia())
    assert tk["theo_model"]["claude-sonnet-5-5"]["ok"] == 3 and tk["che"] == 2 and db.ai_scores.count_documents({}) == 3
    viec, bo_qua = viec_cua(db)
    assert viec == [] and bo_qua == 3
    chay(db, ClientGia(), force=True)
    assert db.ai_scores.count_documents({}) == 3
    d = db.ai_scores.find_one({"item_code": "G1-0001"})
    assert d["task"] == "g1" and d["prompt_version"] == ap.PROMPT_VERSION and d["status"] == "ok" and d["run_id"]
    assert not {"participant_id", "email", "ip", "code"} & set(d) and PID not in str(d)
    with pytest.raises(DuplicateKeyError):
        db.ai_scores.insert_one({"item_code": "G1-0001", "model": "claude-sonnet-5-5", "prompt_version": ap.PROMPT_VERSION})


def test_loi_phan_tich_ghi_error_khong_sap_va_retry_errors():
    db = tao_db()
    tk = chay(db, ClientGia([tra("g1", nhom="Z")]))
    assert tk["theo_model"]["claude-sonnet-5-5"] == {"ok": 2, "loi": 1, "token_vao": 20, "token_ra": 10, "cache_doc": 0, "cache_ghi": 0}
    loi = db.ai_scores.find_one({"status": "error"})
    assert loi["scores"] is None and loi["error_message"]
    assert viec_cua(db)[0] == []                                  # mặc định bỏ qua cả mục lỗi cũ
    viec, _ = viec_cua(db, retry_errors=True)
    assert [m["item_code"] for m, _ in viec] == [loi["item_code"]]
    ai_run.chay(db, viec, ac.GiaoTiep(ClientGia(), 10, ngu=lambda s: None))
    assert db.ai_scores.count_documents({"status": "ok"}) == 3


def test_thu_lai_khi_gioi_han_toc_do_roi_thanh_cong():
    cho = []
    gt = ac.GiaoTiep(ClientGia([LoiGia(429), LoiGia(500), tra()]), 10, ngu=cho.append)
    ac.phan_tich("g1", gt.goi("claude-sonnet-5-5", "s", ap.dung_tool("g1"), "u"))
    assert gt.so_lan_goi == 3 and cho == list(config.AI_CHO_THU_LAI_GIAY[:2])


def test_het_lan_thu_lai_va_loi_4xx_thanh_loi_cua_muc():
    gt = ac.GiaoTiep(ClientGia([LoiGia(500)] * 4), 10, ngu=lambda s: None)
    with pytest.raises(ac.LoiAI):
        gt.goi("claude-sonnet-5-5", "s", ap.dung_tool("g1"), "u")
    assert gt.so_lan_goi == 1 + config.AI_THU_LAI_TOI_DA
    gt = ac.GiaoTiep(ClientGia([LoiGia(401, "khoa sai")]), 10, ngu=lambda s: None)
    with pytest.raises(ac.LoiAI):
        gt.goi("claude-sonnet-5-5", "s", ap.dung_tool("g1"), "u")
    assert gt.so_lan_goi == 1


def test_tham_so_theo_mo_hinh_va_tu_bo_tool_choice_khi_bi_tu_choi():
    cl = ClientGia([LoiGia(400, "tool_choice: type tool is not supported"), tra()])
    gt = ac.GiaoTiep(cl, 10, ngu=lambda s: None)
    gt.cau_hinh["claude-sonnet-5-5"]["ep_tool"] = True   # giả sử đang ép tool: API từ chối thì phải tự bỏ
    gt.goi("claude-sonnet-5-5", "s", ap.dung_tool("g1"), "u")
    assert cl.goi[0]["tool_choice"] == {"type": "tool", "name": "ghi_diem"} and cl.goi[1]["tool_choice"] == {"type": "auto"}
    assert "temperature" not in cl.goi[0] and gt.ghi_chu
    cl2 = ClientGia([tra()])
    ac.GiaoTiep(cl2, 10).goi("claude-sonnet-5-5", "s", ap.dung_tool("g1"), "u")
    assert cl2.goi[0]["tool_choice"] == {"type": "auto"} and cl2.goi[0]["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_chi_phi_chay_that_khong_cong_doi_token_cache():
    """Token cache trong tóm tắt phải bằng đúng tổng đã lưu ở ai_scores (mỗi lần gọi chỉ cộng một lần), và tiền tính ra đúng."""
    db = tao_db()
    phan_hoi = [tra("g1"), tra("g1"), tra("g3")]
    for r in phan_hoi:
        r.usage = SimpleNamespace(input_tokens=1000, output_tokens=100, cache_read_input_tokens=2000, cache_creation_input_tokens=400)
    t = chay(db, ClientGia(phan_hoi))["theo_model"]["claude-sonnet-5-5"]
    assert (t["token_vao"], t["token_ra"], t["cache_doc"], t["cache_ghi"]) == (3000, 300, 6000, 1200)
    assert t["cache_doc"] == sum(d["cache_read_tokens"] for d in db.ai_scores.find())
    assert t["cache_ghi"] == sum(d["cache_write_tokens"] for d in db.ai_scores.find())
    usd = ai_run.tien("claude-sonnet-5-5", t["token_vao"], t["token_ra"], t["cache_doc"], t["cache_ghi"])
    assert usd == pytest.approx((3000 * 2.0 + 300 * 10.0 + 1200 * 2.5 + 6000 * 0.10) / 1_000_000)   # = 0.0126 USD


def test_max_calls_dung_dung():
    db = tao_db()
    viec, _ = viec_cua(db)
    gt = ac.GiaoTiep(ClientGia(), 2)
    tk = ai_run.chay(db, viec, gt)
    assert gt.so_lan_goi == 2 and tk["dung_som"] == 1 and db.ai_scores.count_documents({}) == 2


def test_audit_mot_ban_ghi_co_tong_token():
    db = tao_db()
    gt = ac.GiaoTiep(ClientGia(), 10)
    tk = ai_run.chay(db, viec_cua(db)[0], gt)
    ai_run.ghi_audit(db, "b", tk, gt.so_lan_goi)
    a = db.audit_log.find_one({"action": "ai_score_run"})
    assert db.audit_log.count_documents({}) == 1 and a["detail"]["so_muc"] == 3 and a["detail"]["tong_vao"] == 30 and a["detail"]["prompt_version"] == ap.PROMPT_VERSION


# ---------- script: dry-run, khóa API ----------
def test_dry_run_khong_goi_api_khong_ghi_gi(monkeypatch, capsys):
    db = tao_db()
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.setattr(ai_run, "dem_toan_bo", lambda d: {"that": {"g1": 100, "g3": 50}})
    monkeypatch.setattr(ac, "tao_client", lambda: pytest.fail("dry-run không được tạo client"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    ai_score.main(["--batch", "b"])
    ra = capsys.readouterr().out
    assert "DRY-RUN" in ra and "g1: 2" in ra and "g3: 1" in ra and "Số lần gọi API dự kiến: 3" in ra and "TOÀN BỘ" in ra and "Không cache" in ra and "Có cache" in ra
    assert db.ai_scores.count_documents({}) == 0 and db.audit_log.count_documents({}) == 0 and "ai_scores" not in db.list_collection_names()


def test_khong_truyen_batch_thi_liet_ke_dot(monkeypatch, capsys):
    db = tao_db()
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    ai_score.main([])
    assert "b " in capsys.readouterr().out and db.ai_scores.count_documents({}) == 0


def test_thieu_khoa_api_bao_loi_ro_va_khong_ghi(monkeypatch):
    db = tao_db()
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        ai_score.main(["--batch", "b", "--apply"])
    assert db.ai_scores.count_documents({}) == 0 and db.audit_log.count_documents({}) == 0


def test_apply_chay_that_voi_client_gia(monkeypatch, capsys):
    db = tao_db()
    monkeypatch.setattr(ai_score, "lay_db", lambda: db)
    monkeypatch.setattr(ac, "tao_client", lambda: ClientGia())
    ai_score.main(["--batch", "b", "--apply", "--limit", "2", "--model", "claude-sonnet-5-5"])
    ra = capsys.readouterr().out
    assert db.ai_scores.count_documents({}) == 2 and db.audit_log.count_documents({"action": "ai_score_run"}) == 1 and "ok 2" in ra


# ---------- tách bạch với người chấm ----------
def test_module_nguoi_cham_khong_doc_ai_scores():
    tep = [*RE.glob("src/sparkmind/rating_*.py"), *RE.glob("src/sparkmind/rater_*.py"), RE / "server" / "rate_api.py",
           *RE.glob("server/admin_rating*.py"), *RE.glob("web/admin/js/page-rate*.js"), *RE.glob("web/admin/js/rate-*.js"), *RE.glob("web/admin/js/rating-*.js")]
    assert len(tep) > 10
    for f in tep:
        chu = f.read_text(encoding="utf-8")
        assert "ai_scores" not in chu and "ai_compare" not in chu, f.name


def test_server_khong_dung_thu_vien_anthropic():
    assert "anthropic" not in "\n".join(l for l in (RE / "requirements-server.txt").read_text(encoding="utf-8").splitlines() if not l.startswith("#")).lower()
    for f in [*RE.glob("server/*.py"), *RE.glob("src/sparkmind/*.py")]:
        if not f.name.startswith("ai_"):
            assert "import anthropic" not in f.read_text(encoding="utf-8"), f.name


# ---------- so sánh AI với người ----------
def test_so_sanh_ai_voi_nguoi_va_dong_thuan():
    db = tao_db()
    chay(db, ClientGia([tra("g1", nhom="A"), tra("g1", nhom="C"), tra("g3", them_y_moi=3, khac_goc=1, kha_thi=5)]))
    diem = {("G1-0001", "r1"): {"nhom": "A"}, ("G1-0001", "r2"): {"nhom": "A"}, ("G1-0002", "r1"): {"nhom": "C"}, ("G1-0002", "r2"): {"nhom": "G"},
            ("G3-0001", "r1"): {"them_y_moi": 3, "khac_goc": 4, "kha_thi": 5}, ("G3-0001", "r2"): {"them_y_moi": 3, "khac_goc": 2, "kha_thi": 5}}
    for (ma, r), d in diem.items():
        db.ratings.insert_one({"item_code": ma, "rater": r, "rating_batch": "b", "hoan_tat": True, "diem": d})
    raters, dong = cp.doc_dong(db, "b", "claude-sonnet-5-5", ap.PROMPT_VERSION)
    kq = cp.so_sanh(dong, raters)
    assert raters == ["r1", "r2"] and len(dong) == 3
    assert kq["g1"]["r1"]["dong_y_tho"] == 1.0 and kq["g1"]["r2"]["dong_y_tho"] == 0.5
    assert kq["g1"][cp.DONG_THUAN]["so_muc"] == 1                  # chỉ G1-0001 hai người cùng chọn
    assert kq["g3"]["kha_thi"][cp.DONG_THUAN]["so_muc"] == 1 and kq["g3"]["khac_goc"][cp.DONG_THUAN]["so_muc"] == 0
    assert {d["item_code"] for d in cp.muc_lech(dong)} == {"G1-0002", "G3-0001"}   # g3: AI khac_goc 1 so với r1 là 4, lệch 3 điểm
    assert len(cp.dong_csv(dong, raters)) == 3


def test_mac_dinh_chi_sonnet():
    assert config.AI_MODEL_MAC_DINH == ("claude-sonnet-5-5",) and list(config.AI_MODELS) == ["claude-sonnet-5-5"]


def test_uoc_toan_bo_co_cache_re_hon_khong_cache_va_tinh_tien(monkeypatch):
    muc = store.muc_cua_dot(tao_db(), "b", ["g1", "g3"])
    u = ai_run.uoc_toan_bo(muc, {"g1": 1000, "g3": 500})
    assert u["so_muc"] == 1500 and u["co_cache"]["vao"] < u["khong_cache"]["vao"] and u["co_cache"]["cache_doc"] > 0
    g = config.AI_MODELS["claude-sonnet-5-5"]
    assert (g["gia_vao"], g["gia_ra"], g["gia_cache_ghi"], g["gia_cache_doc"]) == (2.0, 10.0, 2.5, 0.10)
    assert ai_run.tien("claude-sonnet-5-5", 1_000_000, 1_000_000) == pytest.approx(12.0)
    assert ai_run.tien("claude-sonnet-5-5", 0, 0, cache_doc=1_000_000, cache_ghi=1_000_000) == pytest.approx(2.6)
    monkeypatch.setitem(config.AI_MODELS, "claude-sonnet-5-5", {**g, "gia_vao": None})
    assert ai_run.tien("claude-sonnet-5-5", 1000, 1000) is None            # thiếu giá thì không in tiền


def test_dem_toan_bo_chi_dem(monkeypatch):
    db = tao_db()
    monkeypatch.setattr(ai_run.rs, "_phan1_theo_nguoi", lambda d, n: {"p": [1, 2, 3]} if n == "that" else {})
    monkeypatch.setattr(ai_run.rs, "_phan2_theo_nguoi", lambda d, n: {"p": [1, 2]} if n == "that" else {})
    assert ai_run.dem_toan_bo(db)["that"] == {"g1": 3, "g3": 2} and db.ai_scores.count_documents({}) == 0
