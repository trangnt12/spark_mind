// Hiển thị markdown AN TOÀN cho màn "Xem chi tiết" (điều khoản đồng ý). Không dùng thư viện ngoài.
// Cách an toàn: KHÔNG bao giờ gán innerHTML. Mọi chữ đi vào DOM bằng textContent, nên HTML/JS thô trong file chỉ hiện thành chữ.
// Hỗ trợ: tiêu đề (#), đoạn văn, danh sách gạch đầu dòng và đánh số, **in đậm**, *in nghiêng*, liên kết [chữ](https://...).
// Liên kết chỉ nhận http/https (javascript:, data: ... chỉ hiện thành chữ); mở tab mới với rel="noopener noreferrer".
"use strict";

/** Tạo phần tử: mdTao("p", {class: "x"}, con1, con2). Con là chuỗi (thành chữ) hoặc phần tử. */
function mdTao(ten, thuocTinh = {}, ...con) {
  const e = document.createElement(ten);
  for (const [k, v] of Object.entries(thuocTinh)) e.setAttribute(k, v);
  for (const c of con.flat()) e.append(c);
  return e;
}

const MD_DANG_DONG = /\*\*([^*]+)\*\*|\*([^*\s][^*]*)\*|\[([^\]]+)\]\(([^)\s]+)\)/g;   // **đậm** | *nghiêng* | [chữ](địa chỉ)
const MD_DIA_CHI_AN_TOAN = /^https?:\/\/[^\s"'<>]+$/i;

/** Một dòng chữ có định dạng trong dòng -> danh sách nút (chữ thường hoặc <strong>, <em>, <a>). */
function mdTrongDong(chu) {
  const kq = [];
  let cuoi = 0;
  for (const m of chu.matchAll(MD_DANG_DONG)) {
    if (m.index > cuoi) kq.push(chu.slice(cuoi, m.index));
    if (m[1] !== undefined) kq.push(mdTao("strong", {}, m[1]));
    else if (m[2] !== undefined) kq.push(mdTao("em", {}, m[2]));
    else kq.push(MD_DIA_CHI_AN_TOAN.test(m[4]) ? mdLienKet(m[3], m[4]) : m[0]);   // địa chỉ lạ: giữ nguyên thành chữ
    cuoi = m.index + m[0].length;
  }
  if (cuoi < chu.length) kq.push(chu.slice(cuoi));
  return kq;
}

function mdLienKet(chu, diaChi) {
  return mdTao("a", { href: diaChi, target: "_blank", rel: "noopener noreferrer" }, chu);
}

/** Phân loại một dòng: tiêu đề, mục danh sách (ul/ol), dòng trống hoặc chữ thường. */
function mdLoaiDong(dong) {
  let m;
  if ((m = dong.match(/^(#{1,6})\s+(.*)$/))) return { loai: "h", cap: m[1].length, chu: m[2].trim() };
  if ((m = dong.match(/^\s*[-*+]\s+(.*)$/))) return { loai: "ul", chu: m[1] };
  if ((m = dong.match(/^\s*\d+[.)]\s+(.*)$/))) return { loai: "ol", chu: m[1] };
  return dong.trim() ? { loai: "p", chu: dong.trim() } : { loai: "trong" };
}

/** Cấp tiêu đề markdown -> thẻ h2 (#), h3 (## và ###), h4 (cấp sâu hơn) (trang đã có h1 ở banner). */
function mdThe(cap) {
  return cap <= 1 ? "h2" : cap <= 3 ? "h3" : "h4";
}

/** Chuỗi markdown -> một phần tử <div class="md"> (an toàn, chỉ dựng bằng DOM). */
function mdRender(vanBan) {
  const goc = mdTao("div", { class: "md" });
  let dang = null;   // danh sách hoặc đoạn văn đang gom
  const dong = (e) => { if (e) goc.append(e); dang = null; };
  for (const d of String(vanBan).replace(/\r/g, "").split("\n")) {
    const x = mdLoaiDong(d);
    if (x.loai === "ul" || x.loai === "ol") {
      if (!dang || dang.tag !== x.loai) { dong(); dang = { tag: x.loai, e: mdTao(x.loai) }; goc.append(dang.e); }
      dang.e.append(mdTao("li", {}, mdTrongDong(x.chu)));
    } else if (x.loai === "p") {
      if (!dang || dang.tag !== "p") { dong(); dang = { tag: "p", e: mdTao("p", {}), chu: [] }; goc.append(dang.e); }
      dang.chu.push(x.chu); dang.e.replaceChildren(...mdTrongDong(dang.chu.join(" ")));
    } else if (x.loai === "h") {
      dong(mdTao(mdThe(x.cap), {}, mdTrongDong(x.chu)));
    } else dong();
  }
  return goc;
}
