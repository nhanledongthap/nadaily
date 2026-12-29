// Na Daily: giao diện quản trị kênh (chạy trên máy Sếp)
const $ = (s, g = document) => g.querySelector(s);
const TEN_THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
const S = { bai: [], trang: [], tt: {}, tab: "lich", thuHai: dauTuan(new Date()), moSo: null, dangSua: false, tongQuan: {} };

function dauTuan(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; }
function iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
function ddmm(s) { if (!s) return ""; const [y, m, d] = s.split("-"); return `${d}/${m}`; }
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

function bao(chu) { const t = $("#thongBao"); t.textContent = chu; t.classList.remove("an"); clearTimeout(bao.h); bao.h = setTimeout(() => t.classList.add("an"), 3500); }

async function taiLai() {
  const [tq, bai] = await Promise.all([api("/api/tong-quan"), api("/api/bai")]);
  S.tongQuan = tq; S.trang = tq.trang; S.tt = tq.trang_thai; S.bai = bai;
  veHe(); veChonTrang(); ve();
  if (S.moSo && !S.dangSua) { const b = S.bai.find(x => x.so === S.moSo); if (b) veChiTiet(b); }
}

function locTrang(ds) { const t = $("#chonTrang").value; return t ? ds.filter(b => (b.trang || []).includes(t)) : ds; }
function nhanTT(tt) { return `<span class="nhan tt-${tt}">${esc(S.tt[tt] || tt)}</span>`; }
function tenTrang(id) { const t = S.trang.find(x => x.id === id); return t ? t.nen_tang : id; }

function veHe() {
  const h = S.tongQuan.hang_doi || {};
  const viec = h.dang_chay ? `🤖 Claude đang ${({ viet: "viết", sua: "sửa", len_lich: "lên lịch", lich_tuan: "lập lịch tuần" })[h.dang_chay.loai] || h.dang_chay.loai}${h.dang_chay.so ? " bài #" + h.dang_chay.so : ""}${h.con_cho ? ` (+${h.con_cho} việc chờ)` : ""}` : "🤖 Claude rảnh";
  const tg = S.tongQuan.telegram ? `✈️ Telegram @${esc(S.tongQuan.telegram)}` : "✈️ Telegram chưa bật";
  const g = S.tongQuan.gio_dang || {};
  $("#trangThaiHe").innerHTML = `<span>${viec}</span><span>${tg}</span><span>⏰ ${g.sang || "05:30"} · ${g.chieu || "14:00"}</span>`;
  $("#soChoDuyet").textContent = S.bai.filter(b => b.trang_thai === "cho_duyet").length;
}
function veChonTrang() {
  const sel = $("#chonTrang"); if (sel.options.length > 1) return;
  S.trang.forEach(t => sel.insertAdjacentHTML("beforeend", `<option value="${t.id}">${esc(t.nen_tang)} · ${esc(t.ten)} (${esc(t.tai_khoan)})</option>`));
  const da = ttDaChon();
  $("#locTTDs").innerHTML = `<label class="tt-tat"><input type="checkbox" data-tt-tat> Tất cả</label>` +
    Object.entries(S.tt).map(([k, v]) => `<label><input type="checkbox" value="${k}" ${da.includes(k) ? "checked" : ""}> ${esc(v)}</label>`).join("");
  $("#locTTDs").onchange = e => {
    const hop = [...$("#locTTDs").querySelectorAll("input[value]")];
    if (e.target.hasAttribute("data-tt-tat")) hop.forEach(h => h.checked = false);
    localStorage.setItem("locTT", JSON.stringify(hop.filter(h => h.checked).map(h => h.value)));
    veDanhSach();
  };
}

function ve() { veLich(); veDanhSach(); veChoDuyet(); }

function theNho(b) {
  const a = (b.slides || []).find(s => s.anh || s.anh_nen);
  const kh = (b.khung_hinh || [])[0];
  return `<div class="the tt-${b.trang_thai}" data-so="${b.so}">
    <div class="so"><span>#${b.so} · ${esc(b.gio || "")}${b.video ? " · 🎬" : ""}</span><span class="loai ${b.loai}">${b.loai || ""}</span></div>
    ${a ? `<img class="mini" src="${anh(a.anh || a.anh_nen, 240, phienBan(b))}" alt="" loading="lazy">` : kh ? `<img class="mini" src="${anh(kh, 240, phienBan(b))}" alt="" loading="lazy">` : ""}
    <div class="ten">${esc(b.tieu_de || b.chu_de || "(chưa có chủ đề)")}</div>
    ${nhanTT(b.trang_thai)}
  </div>`;
}

function veLich() {
  const l = $("#luoiLich"); const ngay = [...Array(7)].map((_, i) => { const d = new Date(S.thuHai); d.setDate(d.getDate() + i); return d; });
  const cuoi = ngay[6];
  $("#tieuDeTuan").textContent = `Tuần ${ddmm(iso(ngay[0]))} – ${ddmm(iso(cuoi))}/${cuoi.getFullYear()}`;
  const homNay = iso(new Date()); const ds = locTrang(S.bai);
  let h = `<div></div>` + ngay.map(d => `<div class="o-dau ${iso(d) === homNay ? "hom-nay" : ""}">${TEN_THU[d.getDay()]}<b>${ddmm(iso(d))}</b></div>`).join("");
  const g = S.tongQuan.gio_dang || {};
  [["sang", "Sáng<br>" + (g.sang || "05:30")], ["chieu", "Chiều<br>" + (g.chieu || "14:00")]].forEach(([khung, nhan]) => {
    h += `<div class="o-gio">${nhan}</div>`;
    ngay.forEach(d => {
      const o = ds.filter(b => b.ngay === iso(d) && b.khung === khung);
      h += o.length ? `<div class="o-lich">${o.map(theNho).join("")}</div>`
        : `<div class="o-lich trong" data-ngay="${iso(d)}" data-khung="${khung}">+ Thêm bài</div>`;
    });
  });
  l.innerHTML = h;
  $("#chuGiai").innerHTML = Object.keys(S.tt).map(nhanTT).join("");
}

// Lọc nhiều trạng thái (25/12): lưu lựa chọn trên máy Sếp
function ttDaChon() { try { return JSON.parse(localStorage.getItem("locTT") || "[]"); } catch (e) { return []; } }

function veDanhSach() {
  const tt = ttDaChon(); const q = $("#locChu").value.toLowerCase();
  $("#locTTNhan").textContent = tt.length ? tt.map(k => S.tt[k] || k).join(", ") : "Mọi trạng thái";
  const tat = $("#locTTDs").querySelector("[data-tt-tat]"); if (tat) tat.checked = !tt.length;
  // Bài mới ở trên, cũ ở dưới (Sếp chốt 25/12)
  const ds = locTrang(S.bai).filter(b => (!tt.length || tt.includes(b.trang_thai)) && (!q || JSON.stringify([b.chu_de, b.tieu_de, b.caption_tiktok, b.caption_facebook]).toLowerCase().includes(q)))
    .sort((a, b) => `${b.ngay || ""} ${b.gio || ""}`.localeCompare(`${a.ngay || ""} ${a.gio || ""}`) || b.so - a.so);
  $("#bangBai").innerHTML = ds.map(b => `<tr data-so="${b.so}"><td>${b.so}</td><td>${ddmm(b.ngay)} ${esc(b.gio)}</td>
    <td>${esc(b.tieu_de || b.chu_de)}</td><td><span class="loai ${b.loai}">${b.loai}</span></td>
    <td>${(b.trang || []).map(tenTrang).join(", ")}</td><td>${nhanTT(b.trang_thai)}${nutHang(b)}</td></tr>`).join("")
    || `<tr><td colspan="6">Chưa có bài nào.</td></tr>`;
}

// Nút nhanh cho bài đã duyệt / đã hẹn giờ mà chưa đăng
function nutHang(b) {
  if (!["da_duyet", "da_len_lich", "loi"].includes(b.trang_thai)) return "";
  const n = [`<button class="nut-nho" data-hd="sua" data-so-hd="${b.so}">✏️ Sửa</button>`,
    `<button class="nut-nho" data-hd="lich" data-so-hd="${b.so}">🕒 Đổi lịch</button>`];
  if (["da_len_lich", "loi"].includes(b.trang_thai)) n.push(`<button class="nut-nho do" data-hd="huy" data-so-hd="${b.so}">🗑 Huỷ lịch</button>`);
  return `<div class="hang-nho">${n.join("")}</div>`;
}

// Bài Sếp gửi thêm (20/12): khi duyệt hỏi Đăng ngay hay Lên lịch
async function duyetSep(b) {
  let goiY = ""; try { const g = await api("/api/goi-y-gio", "POST", {}); if (g.ds && g.ds[0]) goiY = `${ddmm(g.ds[0][0])} ${g.ds[0][1]}`; } catch (e) {}
  const nhap = prompt(`Duyệt bài Sếp gửi #${b.so}.\nGõ "ngay" để ĐĂNG NGAY lên TikTok + Facebook,\nhoặc gõ giờ hẹn dạng dd/mm hh:mm (vd ${goiY || "21/12 20:00"}):`, goiY);
  if (nhap === null) return null;
  if (/^\s*ngay\s*$/i.test(nhap)) return confirm(`Đăng NGAY bài #${b.so}?`) ? { cach: "ngay" } : null;
  const m = nhap.trim().match(/^(\d{1,2})\/(\d{1,2})(?:\/(\d{4}))?\s+(\d{1,2})[:h](\d{2})$/);
  if (!m) { bao("Sếp gõ \"ngay\" hoặc dd/mm hh:mm giúp em nhé."); return null; }
  const nam = m[3] ? +m[3] : new Date().getFullYear();
  return { cach: "lich", ngay: `${nam}-${String(m[2]).padStart(2, "0")}-${String(m[1]).padStart(2, "0")}`, gio: `${String(m[4]).padStart(2, "0")}:${m[5]}` };
}
async function duyetBai(so) {
  const b = S.bai.find(x => x.so === so); let than = {};
  if (b && b.nguon === "sep") { than = await duyetSep(b); if (!than) return; }
  const r = await api(`/api/bai/${so}/duyet`, "POST", than); bao(r.tin || "Xong"); return taiLai();
}
function moGuiBai() {
  S.moSo = null; S.dangSua = false; const ct = $("#chiTiet"); ct.classList.toggle("to", !localStorage.getItem("ctNho"));
  ct.innerHTML = `<div class="ct-dau"><button class="nhe" data-ct="dong">✕</button><h3>➕ Gửi bài đăng thêm</h3></div>
  <div class="ct-than"><p>Dán link bài fanpage/website/TikTok, nội dung, hoặc chọn ảnh/video. Có video thì em xem video và đăng nguyên video; link có clip mà Sếp không đính kèm thì em tự tải clip từ link. Duyệt xong Sếp chọn Đăng ngay hoặc Lên lịch.</p>
  <textarea id="noiDungSep" rows="6" placeholder="Link hoặc nội dung Sếp muốn đăng..."></textarea>
  <p><label class="nhan-o">Ảnh hoặc video (chọn nhiều ảnh được, video 1 clip): <input type="file" id="anhSep" accept="image/*,video/*" multiple></label></p>
  <p><label class="nhan-o" style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="tuQuaySep" style="width:auto"> Clip do Sếp tự quay (được đăng TikTok). Clip lấy của trang khác chỉ đăng Facebook.</label></p>
  <button class="chinh" id="nutGuiSep">📨 Gửi cho Nhã Vy viết</button></div>`;
  ct.classList.remove("an"); $("#nen").classList.remove("an");
  $("#nutGuiSep").onclick = async () => {
    const nut = $("#nutGuiSep"); const tat = [...$("#anhSep").files]; const noi_dung = $("#noiDungSep").value.trim();
    const vid = tat.find(f => (f.type || "").startsWith("video/") || /\.(mp4|mov|m4v|webm|mkv|3gp)$/i.test(f.name));
    const files = tat.filter(f => f !== vid && (f.type || "").startsWith("image/")).slice(0, 10);
    if (!noi_dung && !files.length && !vid) return bao("Sếp dán link/nội dung hoặc chọn ảnh/video nhé.");
    if (vid && vid.size > 500 * 1024 * 1024) return bao("Video lớn quá 500MB, Sếp cắt ngắn giúp em nhé.");
    nut.disabled = true; nut.textContent = "Đang gửi…";
    try { const anh = []; for (const f of files) anh.push({ ten: f.name, du_lieu: await docFile(f) });
      let r = await api("/api/bai-sep", "POST", { noi_dung, anh, cho_video: !!vid, tu_quay: $("#tuQuaySep").checked });
      if (vid) r = await guiVideo(r.bai.so, vid, pt => { nut.textContent = `Đang tải video lên… ${pt}%`; });
      bao(r.tin); await taiLai(); moChiTiet(r.bai.so);
    } catch (e) { bao("Lỗi: " + e.message); nut.disabled = false; nut.textContent = "📨 Gửi cho Nhã Vy viết"; }
  };
}

async function doiLich(b) {
  const cu = `${ddmm(b.ngay)} ${b.gio || ""}`.trim();
  const nhap = prompt(`Đổi giờ đăng bài #${b.so}.\nGõ ngày giờ mới dạng dd/mm hh:mm (vd 15/12 14:00):`, cu);
  if (nhap === null) return;
  const m = nhap.trim().match(/^(\d{1,2})\/(\d{1,2})(?:\/(\d{4}))?\s+(\d{1,2})[:h](\d{2})$/);
  if (!m) return bao("Sếp gõ đúng dạng dd/mm hh:mm giúp em nhé.");
  const homNay = new Date(); let nam = m[3] ? +m[3] : homNay.getFullYear();
  const thu = new Date(nam, +m[2] - 1, +m[1]); if (!m[3] && thu < new Date(homNay.getFullYear(), homNay.getMonth(), homNay.getDate())) nam += 1;
  const ngay = `${nam}-${String(m[2]).padStart(2, "0")}-${String(m[1]).padStart(2, "0")}`; const gio = `${String(m[4]).padStart(2, "0")}:${m[5]}`;
  if (b.trang_thai === "da_len_lich" && !confirm(`Bài đã hẹn giờ trên TikTok/Facebook. Em vào sửa giờ hẹn thành ${ddmm(ngay)} ${gio}?`)) return;
  const r = await api(`/api/bai/${b.so}/doi-lich`, "POST", { ngay, gio }); bao(r.tin); return taiLai();
}

function veChoDuyet() {
  const ds = locTrang(S.bai).filter(b => b.trang_thai === "cho_duyet");
  $("#dsChoDuyet").innerHTML = ds.map(b => `<div class="the-duyet">
    <div class="so"><b>#${b.so}</b> · ${ddmm(b.ngay)} ${esc(b.gio)} · <span class="loai ${b.loai}">${b.loai}</span> ${nhanTT(b.trang_thai)}</div>
    <b>${esc(b.tieu_de || b.chu_de)}</b>
    ${b.video ? `<video class="video-xem" src="/${esc(b.video)}" controls playsinline preload="metadata"></video>` : `<div class="anh-hang">${(b.slides || []).map(s => (s.anh || s.anh_nen) ? `<img src="${anh(s.anh || s.anh_nen, 240, phienBan(b))}" loading="lazy">` : `<div class="gia-anh">${esc(s.chu)}</div>`).join("")}</div>`}
    ${b.khong_tiktok ? `<p class="canh-bao-tt">📵 Không đăng TikTok: ${esc(b.khong_tiktok)}</p>` : ""}
    <p>${esc(b.caption_tiktok)}</p>
    <div class="hang-nut"><button class="chinh" data-viec="duyet" data-so="${b.so}">✅ Duyệt</button>
      <button data-xem="${b.so}">Xem / Sửa</button><button class="do" data-viec="tu-choi" data-so="${b.so}">Từ chối</button></div>
  </div>`).join("") || "<p>Không có bài nào chờ duyệt. 🎉</p>";
}

// ---------- Chi tiết bài ----------
function moChiTiet(so) { $("#chiTiet").classList.toggle("to", !localStorage.getItem("ctNho")); S.moSo = so; S.dangSua = false; const b = S.bai.find(x => x.so === so); if (!b) return; veChiTiet(b); $("#chiTiet").classList.remove("an"); $("#nen").classList.remove("an"); }
function dongChiTiet() { if (S.dangSua && !confirm("Bài đang sửa chưa lưu. Đóng luôn?")) return; S.moSo = null; S.dangSua = false; $("#chiTiet").classList.add("an"); $("#nen").classList.add("an"); }

function nutTheoTT(b) {
  const n = [];
  if (S.dangSua) return `<button class="chinh" data-ct="luu">💾 Lưu</button><button data-ct="huy">Huỷ</button>`;
  if (["nhap", "loi", "tu_choi"].includes(b.trang_thai)) n.push(`<button class="chinh" data-ct="viet">🤖 Nhờ Claude viết</button>`);
  if (b.trang_thai === "nhap" && ((b.slides || []).length || b.video)) n.push(`<button data-ct="gui-duyet">Gửi chờ duyệt</button>`);
  if (["cho_duyet", "loi"].includes(b.trang_thai)) n.push(`<button class="chinh" data-ct="duyet">${b.nguon === "sep" ? "✅ Duyệt (đăng ngay / lên lịch)" : "✅ Duyệt"}</button>`);
  if (["cho_duyet", "loi", "nhap"].includes(b.trang_thai) && ((b.slides || []).length || b.video)) n.push(`<button data-ct="yeu-cau-sua">✏️ Nhờ Claude sửa</button>`);
  if (["loi", "da_duyet"].includes(b.trang_thai)) n.push(`<button data-ct="len-lich">⏰ Lên lịch lại</button>`);
  if (["dang_len_lich", "dang_viet", "da_duyet"].includes(b.trang_thai)) n.push(`<button class="do" data-ct="dung">⛔ Dừng</button>`);
  if (["da_len_lich", "loi"].includes(b.trang_thai)) n.push(`<button class="do" data-ct="huy-lich">🗑 Huỷ lịch hẹn</button>`);
  if (["da_len_lich", "da_duyet", "loi"].includes(b.trang_thai)) n.push(`<button data-ct="doi-lich">🕒 Đổi lịch</button>`);
  if (["da_len_lich", "da_duyet", "loi"].includes(b.trang_thai)) n.push(`<button data-ct="da-dang">📢 Đã đăng</button>`);
  if (["da_len_lich", "da_dang"].includes(b.trang_thai)) n.push(`<button data-ct="danh-gia">📊 Đánh giá</button>`);
  if (!["dang_viet", "dang_len_lich"].includes(b.trang_thai)) n.push(`<button data-ct="sua">Sửa tay</button>`);
  if (b.trang_thai === "cho_duyet") n.push(`<button class="do" data-ct="tu-choi">Từ chối</button>`);
  if (["nhap", "tu_choi", "loi"].includes(b.trang_thai)) n.push(`<button class="nhe" data-ct="xoa">🗑 Xoá</button>`);
  return n.join("");
}

function veChiTiet(b) {
  const sua = S.dangSua; const ct = $("#chiTiet");
  const o = (ten, gt, nhieuDong) => sua ? (nhieuDong ? `<textarea data-f="${ten}">${esc(gt)}</textarea>` : `<input data-f="${ten}" value="${esc(gt)}">`) : `<div class="chu-xem">${esc(gt) || "<i>(trống)</i>"}</div>`;
  const ll = b.len_lich || {};
  ct.innerHTML = `
  <div class="ct-dau">
    <button class="nhe" data-ct="dong">✕</button>
    <button class="nhe" data-ct="phongto" title="Phóng to / thu nhỏ khung chỉnh">${ct.classList.contains("to") ? "🗗 Thu nhỏ" : "⛶ Phóng to"}</button>
    <h3>#${b.so} · ${esc(b.tieu_de || b.chu_de || "Bài mới")}</h3>
    ${nhanTT(b.trang_thai)}
  </div>
  <div class="ct-dau" style="top:57px">${nutTheoTT(b)}</div>
  <div class="ct-than">
    <div id="hopSua" class="ghi-chu-sua an"><b>Sếp muốn Claude sửa gì?</b><textarea id="yeuCauSua" placeholder="Ví dụ: đổi câu mở đầu vui hơn, thêm giá thùng mì 30 gói"></textarea>
      <div class="hang-nut"><button class="chinh" data-ct="gui-sua">Gửi yêu cầu sửa</button><button data-ct="dong-sua">Thôi</button></div></div>

    <div class="muc"><h4>Lịch đăng</h4>
      <div class="ba-cot">
        <label><span class="nhan-o">Ngày</span>${sua ? `<input type="date" data-f="ngay" value="${esc(b.ngay)}">` : `<div class="chu-xem">${ddmm(b.ngay)}/${(b.ngay || "").slice(0, 4)}</div>`}</label>
        <label><span class="nhan-o">Khung</span>${sua ? `<select data-f="khung"><option value="sang" ${b.khung === "sang" ? "selected" : ""}>Sáng</option><option value="chieu" ${b.khung === "chieu" ? "selected" : ""}>Chiều</option></select>` : `<div class="chu-xem">${b.khung === "sang" ? "Sáng" : "Chiều"}</div>`}</label>
        <label><span class="nhan-o">Giờ đăng</span>${sua ? `<input type="time" data-f="gio" value="${esc(b.gio)}">` : `<div class="chu-xem">${esc(b.gio)}</div>`}</label>
      </div>
      <div style="margin-top:8px" class="hop-chon"><span class="nhan-o">Đăng lên:</span>
        ${S.trang.map(t => `<label><input type="checkbox" data-trang="${t.id}" ${(b.trang || []).includes(t.id) ? "checked" : ""} ${sua ? "" : "disabled"}> ${esc(t.nen_tang)} · ${esc(t.ten)}</label>`).join("")}</div>
      ${Object.keys(ll).length ? `<div style="margin-top:8px" class="nhan-o">Kết quả hẹn giờ: ${Object.entries(ll).map(([k, v]) => `${tenTrang(k)}: ${esc(v)}`).join(" · ")}</div>` : ""}
    </div>

    <div class="muc"><h4>Chủ đề</h4>
      <div class="hai-cot">
        <label><span class="nhan-o">Tiêu đề bài</span>${o("tieu_de", b.tieu_de)}</label>
        <label><span class="nhan-o">Chủ đề trong lịch</span>${o("chu_de", b.chu_de)}</label>
      </div>
      <div style="margin-top:8px" class="hai-cot"><label><span class="nhan-o">Loại</span>${sua ? `<select data-f="loai"><option value="CS" ${b.loai === "CS" ? "selected" : ""}>CS · Chia sẻ</option><option value="BH" ${b.loai === "BH" ? "selected" : ""}>BH · Bán hàng</option></select>` : `<div class="chu-xem">${b.loai === "BH" ? "Bán hàng (gắn link)" : "Chia sẻ"}</div>`}</label>
      <label><span class="nhan-o">Móc câu (mỗi dòng 1 lựa chọn)</span>${o("moc_cau", (b.moc_cau || []).join("\n"), true)}</label></div>
    </div>

    ${b.khong_tiktok ? `<div class="muc canh-bao-tt">📵 Bài này không đăng TikTok: ${esc(b.khong_tiktok)}. Facebook vẫn đăng bình thường.</div>` : ""}
    ${b.video ? `<div class="muc"><h4>🎬 Video (đăng nguyên video, giữ âm thanh gốc)</h4>
      <video class="video-xem" src="/${esc(b.video)}" controls playsinline preload="metadata"></video>
      ${b.loi_thoai ? `<p class="nhan-o">Lời nói trong video (máy tự nghe): ${esc(b.loi_thoai)}</p>` : ""}</div>` : ""}
    <div class="muc"><h4>Ảnh slide (${(b.slides || []).length})</h4>
      <div class="slides">${(b.slides || []).map((s, i) => `
        <div class="slide" data-i="${i}">
          ${s.anh ? `<a href="${anh(s.anh, 0, phienBan(b))}" target="_blank"><img class="anh-xem" src="${anh(s.anh, 720, phienBan(b))}" loading="lazy"></a>` : s.anh_nen ? `<a href="${anh(s.anh_nen, 0, phienBan(b))}" target="_blank"><img class="anh-xem" src="${anh(s.anh_nen, 720, phienBan(b))}" loading="lazy"></a>` : `<div class="anh-xem gia-anh">${esc(s.chu) || "Slide " + (i + 1)}</div>`}
          <div class="cot">
            <span class="nhan-o">Slide ${i + 1} · chữ trên ảnh</span>
            ${sua ? `<input data-s="chu" value="${esc(s.chu)}">` : `<div class="chu-xem">${esc(s.chu)}</div>`}
            <span class="nhan-o">Gợi ý ảnh</span>
            ${sua ? `<input data-s="goi_y_anh" value="${esc(s.goi_y_anh)}">` : `<div class="chu-xem">${esc(s.goi_y_anh) || "-"}</div>`}
            ${sua ? `<div class="hang"><label class="nhan-o">Ảnh nền / poster: <input type="file" accept="image/*" data-tai="${i}"></label>
              <button data-ct="xoa-slide" data-i="${i}" class="nhe">Xoá slide</button></div>` : ""}
          </div>
        </div>`).join("") || "<i>Chưa có slide. Bấm “Nhờ Claude viết” hoặc “Sửa tay” để thêm.</i>"}
      </div>
      ${sua ? `<div class="hang-nut" style="margin-top:8px"><button data-ct="them-slide">+ Thêm slide</button></div>` : ""}
      ${!sua && (b.slides || []).length ? `<div class="hang-nut" style="margin-top:8px"><button data-ct="tao-anh">🎨 Tạo ảnh slide (khung xanh BHX)</button><span class="nhan-o">Ghép chữ lên ảnh nền, xuất 1080×1440 để đăng.</span></div>` : ""}
    </div>

    <div class="muc"><h4>Caption</h4>
      <div class="hai-cot">
        <label><span class="nhan-o">🎵 TikTok</span>${o("caption_tiktok", b.caption_tiktok, true)}</label>
        <label><span class="nhan-o">📘 Facebook</span>${o("caption_facebook", b.caption_facebook, true)}</label>
      </div>
      <label style="display:block;margin-top:8px"><span class="nhan-o">Hashtag (cách nhau bằng dấu cách)</span>${o("hashtags", (b.hashtags || []).join(" "))}</label>
      <label style="display:block;margin-top:8px"><span class="nhan-o">🎶 Nhạc nền TikTok (để trống: em tự chọn nhạc thương mại không lời; hoặc gõ tên bài/kiểu nhạc Sếp muốn)</span>${o("nhac_nen", b.nhac_nen || "")}</label>
      ${b.nhac_da_chon ? `<div class="chu-xem">🎶 Đã gắn: ${esc(Object.entries(b.nhac_da_chon).map(([k, v]) => k + ": " + v).join(" · "))}</div>` : ""}
    </div>

    ${b.danh_gia ? `<div class="muc"><h4>📊 Kết quả sau 24h (${esc(b.danh_gia.luc || "")})</h4>
      ${b.danh_gia.tiktok && typeof b.danh_gia.tiktok === "object" ? `<div class="chu-xem">🎵 TikTok: ${esc(b.danh_gia.tiktok.xem ?? "?")} xem · ${esc(b.danh_gia.tiktok.thich ?? "?")} thích · ${esc(b.danh_gia.tiktok.binh_luan ?? "?")} bình luận · ${esc(b.danh_gia.tiktok.chia_se ?? "?")} chia sẻ · ${esc(b.danh_gia.tiktok.luu ?? "?")} lưu</div>` : ""}
      ${b.danh_gia.facebook && typeof b.danh_gia.facebook === "object" ? `<div class="chu-xem">📘 Facebook: ${esc(b.danh_gia.facebook.cam_xuc ?? "?")} cảm xúc · ${esc(b.danh_gia.facebook.binh_luan ?? "?")} bình luận · ${esc(b.danh_gia.facebook.chia_se ?? "?")} chia sẻ</div>` : ""}
      <div class="chu-xem">⭐ <b>${esc(b.danh_gia.xep_loai || "")}</b> ${esc(b.danh_gia.so_sanh || "")}</div>
      ${[["✅ Điểm mạnh", "diem_manh"], ["🔧 Nên chỉnh", "can_chinh"], ["💡 Bài sau", "goi_y_bai_sau"]].map(([n, k]) => (b.danh_gia[k] || []).length ? `<div class="chu-xem">${n}:<br>${b.danh_gia[k].map(x => "• " + esc(x)).join("<br>")}</div>` : "").join("")}
    </div>` : ""}

    <div class="muc"><h4>Link tiếp thị liên kết</h4>
      ${sua ? `<textarea data-f="links" placeholder="Mỗi dòng: Nền tảng | link&#10;TikTok Shop | https://...">${esc((b.links || []).map(l => `${l.nen_tang} | ${l.url}`).join("\n"))}</textarea>`
      : ((b.links || []).length ? (b.links).map(l => `<div class="chu-xem">🔗 ${esc(l.nen_tang)}: <a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.url)}</a></div>`).join("") : `<div class="chu-xem"><i>Không có</i></div>`)}
    </div>

    <div class="muc"><h4>Bảng kiểm chứng</h4>
      ${(b.kiem_chung || []).length ? `<table class="bang-kc"><tr><th>Thông tin</th><th>Nguồn</th><th>Trạng thái</th></tr>${b.kiem_chung.map(k => `<tr><td>${esc(k.thong_tin)}</td><td>${esc(k.nguon)}</td><td>${esc(k.trang_thai)}</td></tr>`).join("")}</table>` : "<i>Chưa có.</i>"}
    </div>

    <div class="muc"><h4>Lịch sử</h4><ul class="lich-su">${(b.lich_su || []).slice().reverse().map(x => `<li>${esc(x.luc)} · ${esc(x.viec)}</li>`).join("")}</ul></div>
  </div>`;
}

function gomForm(b) {
  const ct = $("#chiTiet"); const moi = { ...b };
  ct.querySelectorAll("[data-f]").forEach(e => { moi[e.dataset.f] = e.value; });
  moi.moc_cau = (moi.moc_cau || "").split("\n").map(x => x.trim()).filter(Boolean);
  moi.hashtags = (moi.hashtags || "").split(/\s+/).filter(Boolean).map(h => h.startsWith("#") ? h : "#" + h);
  moi.links = (moi.links || "").split("\n").map(x => x.trim()).filter(Boolean).map(x => { const [a, ...c] = x.split("|"); return c.length ? { nen_tang: a.trim(), url: c.join("|").trim() } : { nen_tang: "Link", url: a.trim() }; });
  moi.trang = [...ct.querySelectorAll("[data-trang]")].filter(e => e.checked).map(e => e.dataset.trang);
  moi.slides = (b.slides || []).map((s, i) => { const o = ct.querySelector(`.slide[data-i="${i}"]`); const r = { ...s }; if (o) o.querySelectorAll("[data-s]").forEach(e => r[e.dataset.s] = e.value); return r; });
  return moi;
}

function guiVideo(so, f, tienDo) {
  return new Promise((ok, loi) => {
    const x = new XMLHttpRequest(); x.open("POST", `/api/bai/${so}/video`);
    x.setRequestHeader("X-Ten-File", encodeURIComponent(f.name || "video.mp4"));
    x.upload.onprogress = e => { if (e.lengthComputable) tienDo(Math.round(e.loaded * 100 / e.total)); };
    x.onload = () => { let d = {}; try { d = JSON.parse(x.responseText); } catch (e) { /* bỏ qua */ }
      x.status < 300 ? ok(d) : loi(new Error(d.loi || ("HTTP " + x.status))); };
    x.onerror = () => loi(new Error("mất kết nối khi tải video"));
    x.send(f);
  });
}

function docFile(f) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = loi; r.readAsDataURL(f); }); }

async function hanhDong(viec, el) {
  const b = S.bai.find(x => x.so === S.moSo);
  try {
    if (viec === "dong") return dongChiTiet();
    if (viec === "phongto") { const to = !$("#chiTiet").classList.contains("to"); $("#chiTiet").classList.toggle("to", to); localStorage.setItem("ctNho", to ? "" : "1"); const b0 = S.bai.find(x => x.so === S.moSo); return b0 && veChiTiet(b0); }
    if (viec === "sua") { S.dangSua = true; return veChiTiet(b); }
    if (viec === "huy") { S.dangSua = false; return veChiTiet(b); }
    if (viec === "doi-lich") return doiLich(b);
    if (viec === "duyet") return duyetBai(b.so);
    if (viec === "luu") { const moi = gomForm(b);
      if (["da_duyet", "da_len_lich"].includes(b.trang_thai)) moi.giu_duyet = confirm(b.trang_thai === "da_len_lich"
        ? "Bài đã hẹn giờ.\nOK: giữ duyệt, em vào TikTok/Facebook sửa bài đang chờ cho khớp.\nHuỷ: đưa bài về Chờ duyệt (lịch cũ trên nền tảng vẫn còn)."
        : "Bài đã duyệt.\nOK: giữ duyệt.\nHuỷ: đưa bài về Chờ duyệt.");
      const r = await api(`/api/bai/${b.so}`, "PUT", moi); S.dangSua = false; bao("Đã lưu bài #" + b.so); Object.assign(b, r); veChiTiet(b); return taiLai(); }
    if (viec === "them-slide") { const moi = gomForm(b); moi.slides.push({ chu: "", goi_y_anh: "" }); Object.assign(b, moi); return veChiTiet(b); }
    if (viec === "xoa-slide") { const moi = gomForm(b); moi.slides.splice(+el.dataset.i, 1); Object.assign(b, moi); return veChiTiet(b); }
    if (viec === "yeu-cau-sua") { $("#hopSua").classList.remove("an"); return $("#yeuCauSua").focus(); }
    if (viec === "dong-sua") return $("#hopSua").classList.add("an");
    if (viec === "gui-sua") { const y = $("#yeuCauSua").value.trim(); if (!y) return bao("Sếp ghi điều cần sửa nhé."); const r = await api(`/api/bai/${b.so}/sua`, "POST", { yeu_cau: y }); bao(r.tin); return taiLai(); }
    if (viec === "xoa") { if (!confirm(`Xoá bài #${b.so}?`)) return; await api(`/api/bai/${b.so}`, "DELETE"); S.moSo = null; dongChiTiet(); return taiLai(); }
    if (viec === "tao-anh") { el.disabled = true; el.textContent = "Đang tạo ảnh…"; const slides = await taoAnhSlide(b); await api(`/api/bai/${b.so}`, "PUT", { slides, giu_duyet: true, chua_cap_nhat: true }); bao("Đã tạo " + slides.length + " ảnh slide"); return taiLai(); }
    if (viec === "huy-lich" && !confirm(`Gỡ lịch hẹn của bài #${b.so} trên TikTok và Facebook?`)) return;
    if (viec === "da-dang") { const r = await api(`/api/bai/${b.so}/da-dang`, "POST", {}); bao("Đã ghi nhận bài đã đăng"); return taiLai(); }
    const r = await api(`/api/bai/${b.so}/${viec}`, "POST", {}); bao(r.tin || "Xong"); return taiLai();
  } catch (e) { bao("Lỗi: " + e.message); }
}

// ---------- Tổng quan kênh (Sếp duyệt 25/12) ----------
S.ky = 7;
function soGon(x) { if (x === null || x === undefined) return "–"; if (x >= 1e6) return (x / 1e6).toFixed(1).replace(".", ",") + "M"; if (x >= 1e4) return Math.round(x / 1e3) + "K"; if (x >= 1e3) return (x / 1e3).toFixed(1).replace(".", ",") + "K"; return String(Math.round(x)); }
function soDu(x) { return x === null || x === undefined ? "–" : Math.round(x).toLocaleString("vi-VN"); }
function oSo(ten, nay, truoc, phu, duDu) {
  let doi = "";
  if (nay !== null && nay !== undefined && truoc) { const pt = Math.round((nay - truoc) * 100 / truoc); doi = `<span class="tq-doi ${pt >= 0 ? "len" : "xuong"}">${pt >= 0 ? "▲" : "▼"} ${Math.abs(pt)}% so với kỳ trước</span>`; }
  return `<div class="tq-o"><div class="tq-ten">${ten}</div><div class="tq-so">${nay === null || nay === undefined ? "–" : (duDu ? soDu(nay) : soGon(nay))}</div>${doi}${phu ? `<div class="nhan-o">${phu}</div>` : ""}</div>`;
}
function bieuDo(ds, khoa, ten, donVi) {
  const co = ds.filter(x => x[khoa] !== null && x[khoa] !== undefined);
  if (!co.length) return `<div class="tq-khoi"><h4>${ten}</h4><p class="nhan-o">Chưa có số liệu. Số liệu có sau khi bài đăng đủ 24 giờ.</p></div>`;
  const max = Math.max(...co.map(x => x[khoa]), 1); const dinh = co.reduce((a, b) => b[khoa] > a[khoa] ? b : a);
  return `<div class="tq-khoi"><h4>${ten}</h4><div class="tq-cot-wrap">${ds.map(x => { const v = x[khoa];
    const cao = v === null || v === undefined ? 0 : Math.max(2, Math.round(v * 100 / max));
    return `<div class="tq-cot" data-so="${x.so}" title="#${x.so} · ${ddmm(x.ngay)} ${esc(x.gio)} · ${esc(x.tieu_de)}\n${ten}: ${soDu(v)} ${donVi}">
      <div class="tq-gia-tri">${x === dinh ? soGon(v) : ""}</div><div class="tq-thanh ${v === null || v === undefined ? "trong" : ""}" style="height:${cao}%"></div>
      <div class="tq-nhan">${ddmm(x.ngay)}<br>${esc((x.gio || "").slice(0, 5))}</div></div>`; }).join("")}</div></div>`;
}
function theBai(x, i) {
  const lk = [x.link_tiktok ? `<a href="${esc(x.link_tiktok)}" target="_blank" rel="noopener">Mở TikTok</a>` : "", x.link_facebook ? `<a href="${esc(x.link_facebook)}" target="_blank" rel="noopener">Mở Facebook</a>` : ""].filter(Boolean).join(" · ");
  return `<div class="tq-top"><div class="tq-hang">${i + 1}</div>${x.anh ? `<img src="${anh(x.anh, 240)}" loading="lazy" data-xem="${x.so}">` : `<div class="tq-anh-trong" data-xem="${x.so}">${x.video ? "🎬" : "🖼"}</div>`}
    <div class="tq-top-than"><b data-xem="${x.so}">#${x.so} · ${esc(x.tieu_de)}</b><div class="nhan-o">${ddmm(x.ngay)} ${esc(x.gio)} · ${x.loai === "CS" ? "Chia sẻ" : "Khuyến mãi"}${x.xep_loai ? " · " + esc(x.xep_loai) : ""}</div>
    <div>👁 ${soDu(x.xem)} xem TikTok · 💬 ${soDu(x.tt_tiktok)} tương tác TikTok · 👍 ${soDu(x.tt_facebook)} tương tác Facebook</div><div class="tq-link">${lk || '<span class="nhan-o">Chưa có link bài</span>'}</div></div></div>`;
}
function soSanh(cap) {
  const max = Math.max(...cap.map(n => n.xem_tb || 0), 1);
  return `<div class="tq-ss">${cap.map(n => `<div class="tq-ss-hang"><span class="tq-ss-ten">${n.ten} <span class="nhan-o">(${n.so_bai} bài)</span></span>
    <span class="tq-ss-thanh"><i style="width:${n.xem_tb ? Math.max(2, Math.round(n.xem_tb * 100 / max)) : 0}%"></i></span><span class="tq-ss-so">${soDu(n.xem_tb)} xem TB</span></div>`).join("")}</div>`;
}
async function veTongQuan() {
  const th = $("#tqThan");
  try {
    const d = await api(`/api/tong-quan-kenh?ngay=${S.ky}`);
    $("#tqCapNhat").textContent = `${ddmm(d.tu)} – ${ddmm(d.den)}` + (d.cap_nhat_luc ? ` · số liệu đọc lúc ${d.cap_nhat_luc.slice(11, 16)} ${ddmm(d.cap_nhat_luc.slice(0, 10))}` : " · chưa đọc số người theo dõi");
    const t = d.tong, f = d.theo_doi;
    const tang = x => x.tang === null || x.tang === undefined ? "" : `${x.tang >= 0 ? "+" : ""}${soDu(x.tang)} trong kỳ`;
    th.innerHTML = `<div class="tq-luoi">
        ${oSo("Theo dõi TikTok", f.tiktok.nay, null, tang(f.tiktok), true)}${oSo("Theo dõi Facebook", f.facebook.nay, null, tang(f.facebook), true)}
        ${oSo("Lượt xem TikTok", t.xem.nay, t.xem.truoc)}${oSo("Tương tác TikTok", t.tt_tiktok.nay, t.tt_tiktok.truoc)}
        ${oSo("Tương tác Facebook", t.tt_facebook.nay, t.tt_facebook.truoc)}${oSo("Bài đã đăng", t.so_bai.nay, t.so_bai.truoc)}</div>
      ${d.chua_co_so ? `<p class="nhan-o">${d.chua_co_so} bài chưa có số liệu (chưa đủ 24 giờ hoặc chưa đánh giá).</p>` : ""}
      ${bieuDo(d.bai, "xem", "Lượt xem TikTok theo bài", "lượt xem")}
      ${bieuDo(d.bai, "tt_facebook", "Tương tác Facebook theo bài", "tương tác")}
      <div class="tq-khoi"><h4>🏆 Top 5 bài nổi bật</h4>${d.top.length ? d.top.map(theBai).join("") : '<p class="nhan-o">Chưa có bài nào có số liệu trong kỳ này.</p>'}</div>
      <div class="tq-khoi"><h4>So sánh nhóm bài (lượt xem TikTok trung bình)</h4>${d.so_sanh.map(soSanh).join("")}</div>
      <div class="tq-khoi"><h4>⚠️ Bài yếu cần rút kinh nghiệm</h4>${d.yeu.length ? d.yeu.map(x => `<div class="tq-yeu"><b data-xem="${x.so}">#${x.so} · ${esc(x.tieu_de)}</b> <span class="nhan-o">${ddmm(x.ngay)} ${esc(x.gio)} · ${soDu(x.xem)} xem</span>
        ${(x.can_chinh || []).length ? `<div>🔧 ${x.can_chinh.map(esc).join("; ")}</div>` : ""}${(x.goi_y || []).length ? `<div>💡 ${x.goi_y.map(esc).join("; ")}</div>` : ""}</div>`).join("") : '<p class="nhan-o">Không có bài yếu trong kỳ này 👍</p>'}</div>`;
  } catch (e) { th.innerHTML = `<p>Không tải được: ${esc(e.message)}</p>`; }
}
document.addEventListener("click", e => { const k = e.target.closest("[data-ky]"); if (!k) return; S.ky = +k.dataset.ky; document.querySelectorAll("[data-ky]").forEach(x => x.classList.toggle("dang", x === k)); veTongQuan(); });
if ($("#nutCapNhatSoLieu")) $("#nutCapNhatSoLieu").onclick = async () => { try { const r = await api("/api/cap-nhat-so-lieu", "POST", {}); bao(r.tin); } catch (e) { bao("Lỗi: " + e.message); } };

// ---------- Sự kiện ----------
document.addEventListener("click", async e => {
  const t = e.target;
  const tab = t.closest(".tab [data-tab]");
  if (tab && tab.dataset.tab === "tq") veTongQuan();
  if (tab) { S.tab = tab.dataset.tab; document.querySelectorAll(".tab [data-tab]").forEach(x => x.classList.toggle("dang", x === tab)); document.querySelectorAll(".khung-tab").forEach(x => x.classList.toggle("an", x.id !== "tab-" + S.tab)); return; }
  const hd = t.closest("[data-hd]");
  if (hd) { const b = S.bai.find(x => x.so === +hd.dataset.soHd); if (!b) return;
    try {
      if (hd.dataset.hd === "sua") { moChiTiet(b.so); S.dangSua = true; return veChiTiet(b); }
      if (hd.dataset.hd === "lich") return await doiLich(b);
      if (hd.dataset.hd === "huy") { if (!confirm(`Gỡ bài #${b.so} đang hẹn giờ trên TikTok và Facebook?`)) return; const r = await api(`/api/bai/${b.so}/huy-lich`, "POST", {}); bao(r.tin); return taiLai(); }
    } catch (er) { bao("Lỗi: " + er.message); } return; }
  const the = t.closest("[data-so]:not([data-viec])"); if (the && !t.closest("#chiTiet")) return moChiTiet(+the.dataset.so);
  const xem = t.closest("[data-xem]"); if (xem) return moChiTiet(+xem.dataset.xem);
  const v = t.closest("[data-viec]"); if (v) { if (v.dataset.viec === "duyet") { try { await duyetBai(+v.dataset.so); } catch (er) { bao("Lỗi: " + er.message); } return; } try { const r = await api(`/api/bai/${v.dataset.so}/${v.dataset.viec}`, "POST", {}); bao(r.tin || "Xong"); taiLai(); } catch (er) { bao("Lỗi: " + er.message); } return; }
  const ct = t.closest("[data-ct]"); if (ct) return hanhDong(ct.dataset.ct, ct);
  const trong = t.closest(".o-lich.trong"); if (trong) { const chu = prompt("Chủ đề bài mới (để trống: Claude tự chọn theo lịch):", ""); if (chu === null) return; const b = await api("/api/bai", "POST", { ngay: trong.dataset.ngay, khung: trong.dataset.khung, chu_de: chu }); await taiLai(); return moChiTiet(b.so); }
  if (t.id === "nen") return dongChiTiet();
});
document.addEventListener("change", async e => {
  const f = e.target.closest("[data-tai]"); if (!f || !f.files[0]) return;
  const b = S.bai.find(x => x.so === S.moSo); const i = +f.dataset.tai; const moi = gomForm(b);
  const duoi = (f.files[0].name.split(".").pop() || "jpg").toLowerCase().replace(/[^a-z0-9]/g, "");
  const kq = await api(`/api/bai/${b.so}/anh`, "POST", { ten: `nen-${i + 1}-${Date.now()}.${duoi}`, du_lieu: await docFile(f.files[0]) });
  moi.slides[i].anh_nen = kq.duong; delete moi.slides[i].anh; Object.assign(b, moi); veChiTiet(b); bao("Đã tải ảnh nền slide " + (i + 1));
});
$("#chonTrang").onchange = ve; $("#locChu").oninput = veDanhSach;
$("#tuanTruoc").onclick = () => { S.thuHai.setDate(S.thuHai.getDate() - 7); veLich(); };
$("#tuanSau").onclick = () => { S.thuHai.setDate(S.thuHai.getDate() + 7); veLich(); };
$("#tuanNay").onclick = () => { S.thuHai = dauTuan(new Date()); veLich(); };
if ($("#nutGuiSep0")) $("#nutGuiSep0").onclick = moGuiBai;
$("#nutBaiMoi").onclick = async () => { const h = new Date(); const b = await api("/api/bai", "POST", { ngay: iso(h), khung: (h.getHours() * 60 + h.getMinutes()) < 330 ? "sang" : "chieu", chu_de: "" }); await taiLai(); moChiTiet(b.so); S.dangSua = true; veChiTiet(S.bai.find(x => x.so === b.so)); };
$("#nutLichTuan").onclick = async () => { const d = dauTuan(new Date()); d.setDate(d.getDate() + 7); if (!confirm(`Nhờ Claude lập lịch 14 bài cho tuần từ ${ddmm(iso(d))}?`)) return; const r = await api("/api/lich-tuan", "POST", { tu_ngay: iso(d) }); bao(r.tin); };
if ($("#nutChrome")) $("#nutChrome").onclick = async () => { if (!confirm("Mở Chrome riêng của ứng dụng để Sếp đăng nhập TikTok và Facebook (chỉ cần làm 1 lần). Đăng nhập xong thì đóng cửa sổ Chrome đó lại.")) return; try { await api("/api/dang-nhap-chrome", "POST", {}); } catch (e) { bao("Lỗi: " + e.message); } };
document.addEventListener("click", e => { const d = $("#locTrangThai"); if (d && d.open && !d.contains(e.target)) d.open = false; });
document.addEventListener("keydown", e => { if (e.key === "Escape" && S.moSo) dongChiTiet(); });

function moTheoLink() { const m = location.hash.match(/bai=(\d+)/); if (m && S.bai.some(x => x.so === +m[1])) moChiTiet(+m[1]); }
window.addEventListener("hashchange", moTheoLink);
taiLai().then(moTheoLink).catch(e => bao("Không tải được dữ liệu: " + e.message));
setInterval(() => { if (!S.dangSua) taiLai().catch(() => {}); }, 8000);
