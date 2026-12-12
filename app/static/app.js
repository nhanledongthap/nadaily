// Na Daily: giao diện quản trị kênh (chạy trên máy Sếp)
const $ = (s, g = document) => g.querySelector(s);
const TEN_THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
const S = { bai: [], trang: [], tt: {}, tab: "lich", thuHai: dauTuan(new Date()), moSo: null, dangSua: false, tongQuan: {} };

function dauTuan(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; }
function iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
function ddmm(s) { if (!s) return ""; const [y, m, d] = s.split("-"); return `${d}/${m}`; }
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function anh(p) { return p ? "/" + p + "?v=" + Date.now().toString().slice(0, -4) : ""; }

async function api(duong, cach = "GET", than) {
  const r = await fetch(duong, { method: cach, headers: { "Content-Type": "application/json" }, body: than ? JSON.stringify(than) : undefined });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.loi || r.statusText);
  return j;
}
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
  $("#trangThaiHe").innerHTML = `<span>${viec}</span><span>${tg}</span><span>⏰ ${g.sang || "06:00"} · ${g.chieu || "14:00"}</span>`;
  $("#soChoDuyet").textContent = S.bai.filter(b => b.trang_thai === "cho_duyet").length;
}
function veChonTrang() {
  const sel = $("#chonTrang"); if (sel.options.length > 1) return;
  S.trang.forEach(t => sel.insertAdjacentHTML("beforeend", `<option value="${t.id}">${esc(t.nen_tang)} · ${esc(t.ten)} (${esc(t.tai_khoan)})</option>`));
  const lt = $("#locTrangThai");
  Object.entries(S.tt).forEach(([k, v]) => lt.insertAdjacentHTML("beforeend", `<option value="${k}">${esc(v)}</option>`));
}

function ve() { veLich(); veDanhSach(); veChoDuyet(); }

function theNho(b) {
  const a = (b.slides || []).find(s => s.anh || s.anh_nen);
  return `<div class="the tt-${b.trang_thai}" data-so="${b.so}">
    <div class="so"><span>#${b.so} · ${esc(b.gio || "")}</span><span class="loai ${b.loai}">${b.loai || ""}</span></div>
    ${a ? `<img class="mini" src="${anh(a.anh || a.anh_nen)}" alt="">` : ""}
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
  [["sang", "Sáng<br>" + (g.sang || "06:00")], ["chieu", "Chiều<br>" + (g.chieu || "14:00")]].forEach(([khung, nhan]) => {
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

function veDanhSach() {
  const tt = $("#locTrangThai").value; const q = $("#locChu").value.toLowerCase();
  const ds = locTrang(S.bai).filter(b => (!tt || b.trang_thai === tt) && (!q || JSON.stringify([b.chu_de, b.tieu_de, b.caption_tiktok, b.caption_facebook]).toLowerCase().includes(q)));
  $("#bangBai").innerHTML = ds.map(b => `<tr data-so="${b.so}"><td>${b.so}</td><td>${ddmm(b.ngay)} ${esc(b.gio)}</td>
    <td>${esc(b.tieu_de || b.chu_de)}</td><td><span class="loai ${b.loai}">${b.loai}</span></td>
    <td>${(b.trang || []).map(tenTrang).join(", ")}</td><td>${nhanTT(b.trang_thai)}</td></tr>`).join("")
    || `<tr><td colspan="6">Chưa có bài nào.</td></tr>`;
}

function veChoDuyet() {
  const ds = locTrang(S.bai).filter(b => b.trang_thai === "cho_duyet");
  $("#dsChoDuyet").innerHTML = ds.map(b => `<div class="the-duyet">
    <div class="so"><b>#${b.so}</b> · ${ddmm(b.ngay)} ${esc(b.gio)} · <span class="loai ${b.loai}">${b.loai}</span> ${nhanTT(b.trang_thai)}</div>
    <b>${esc(b.tieu_de || b.chu_de)}</b>
    <div class="anh-hang">${(b.slides || []).map(s => (s.anh || s.anh_nen) ? `<img src="${anh(s.anh || s.anh_nen)}">` : `<div class="gia-anh">${esc(s.chu)}</div>`).join("")}</div>
    <p>${esc(b.caption_tiktok)}</p>
    <div class="hang-nut"><button class="chinh" data-viec="duyet" data-so="${b.so}">✅ Duyệt</button>
      <button data-xem="${b.so}">Xem / Sửa</button><button class="do" data-viec="tu-choi" data-so="${b.so}">Từ chối</button></div>
  </div>`).join("") || "<p>Không có bài nào chờ duyệt. 🎉</p>";
}

// ---------- Chi tiết bài ----------
function moChiTiet(so) { S.moSo = so; S.dangSua = false; const b = S.bai.find(x => x.so === so); if (!b) return; veChiTiet(b); $("#chiTiet").classList.remove("an"); $("#nen").classList.remove("an"); }
function dongChiTiet() { if (S.dangSua && !confirm("Bài đang sửa chưa lưu. Đóng luôn?")) return; S.moSo = null; S.dangSua = false; $("#chiTiet").classList.add("an"); $("#nen").classList.add("an"); }

function nutTheoTT(b) {
  const n = [];
  if (S.dangSua) return `<button class="chinh" data-ct="luu">💾 Lưu</button><button data-ct="huy">Huỷ</button>`;
  if (["nhap", "loi", "tu_choi"].includes(b.trang_thai)) n.push(`<button class="chinh" data-ct="viet">🤖 Nhờ Claude viết</button>`);
  if (b.trang_thai === "nhap" && (b.slides || []).length) n.push(`<button data-ct="gui-duyet">Gửi chờ duyệt</button>`);
  if (["cho_duyet", "loi"].includes(b.trang_thai)) n.push(`<button class="chinh" data-ct="duyet">✅ Duyệt</button>`);
  if (["cho_duyet", "loi", "nhap"].includes(b.trang_thai) && (b.slides || []).length) n.push(`<button data-ct="yeu-cau-sua">✏️ Nhờ Claude sửa</button>`);
  if (["loi", "da_duyet"].includes(b.trang_thai)) n.push(`<button data-ct="len-lich">⏰ Lên lịch lại</button>`);
  if (["da_len_lich", "da_duyet", "loi"].includes(b.trang_thai)) n.push(`<button data-ct="da-dang">📢 Đã đăng</button>`);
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

    <div class="muc"><h4>Ảnh slide (${(b.slides || []).length})</h4>
      <div class="slides">${(b.slides || []).map((s, i) => `
        <div class="slide" data-i="${i}">
          ${s.anh ? `<img class="anh-xem" src="${anh(s.anh)}">` : s.anh_nen ? `<img class="anh-xem" src="${anh(s.anh_nen)}">` : `<div class="anh-xem gia-anh">${esc(s.chu) || "Slide " + (i + 1)}</div>`}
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
    </div>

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

function docFile(f) { return new Promise((ok, loi) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = loi; r.readAsDataURL(f); }); }
function taiAnh(src) { return new Promise((ok, loi) => { const i = new Image(); i.onload = () => ok(i); i.onerror = loi; i.src = src; }); }

function ngatDong(ctx, chu, rong) {
  const tu = chu.split(/\s+/); const dong = []; let d = "";
  tu.forEach(t => { const thu = d ? d + " " + t : t; if (ctx.measureText(thu).width > rong && d) { dong.push(d); d = t; } else d = thu; });
  if (d) dong.push(d); return dong;
}

async function taoAnhSlide(b) {
  const W = 1080, H = 1440; const c = document.createElement("canvas"); c.width = W; c.height = H; const ctx = c.getContext("2d");
  const slides = b.slides.map(s => ({ ...s }));
  for (let i = 0; i < slides.length; i++) {
    const s = slides[i];
    ctx.fillStyle = "#0a8f3c"; ctx.fillRect(0, 0, W, H);
    if (s.anh_nen) {
      const im = await taiAnh(anh(s.anh_nen)); const tl = Math.max(W / im.width, H / im.height);
      ctx.drawImage(im, (W - im.width * tl) / 2, (H - im.height * tl) / 2, im.width * tl, im.height * tl);
    } else {
      const g = ctx.createLinearGradient(0, 0, W, H); g.addColorStop(0, "#0fae4c"); g.addColorStop(1, "#06602a"); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    }
    const dau = i === 0; const co = dau ? 92 : 70;
    ctx.font = `800 ${co}px -apple-system, "SF Pro Display", "Segoe UI", sans-serif`;
    const dong = ngatDong(ctx, s.chu || "", W - 160); const cao = dong.length * co * 1.22 + 70;
    const y0 = s.anh_nen ? (dau ? 120 : H - cao - 150) : (H - cao) / 2;
    if (s.anh_nen) { ctx.fillStyle = "rgba(6,96,42,.88)"; ctx.beginPath(); ctx.roundRect(50, y0, W - 100, cao, 36); ctx.fill(); }
    ctx.fillStyle = dau ? "#ffd23f" : "#ffffff"; ctx.textAlign = "center"; ctx.textBaseline = "top";
    dong.forEach((d, k) => ctx.fillText(d, W / 2, y0 + 35 + k * co * 1.22));
    ctx.fillStyle = "rgba(0,0,0,.35)"; ctx.fillRect(0, H - 90, W, 90);
    ctx.font = `600 34px -apple-system, "Segoe UI", sans-serif`; ctx.fillStyle = "#fff";
    ctx.fillText(`Le Nhan - BHX  ·  ${i + 1}/${slides.length}`, W / 2, H - 66);
    const kq = await api(`/api/bai/${b.so}/anh`, "POST", { ten: `slide-${i + 1}.png`, du_lieu: c.toDataURL("image/png") });
    s.anh = kq.duong;
  }
  return slides;
}

async function hanhDong(viec, el) {
  const b = S.bai.find(x => x.so === S.moSo);
  try {
    if (viec === "dong") return dongChiTiet();
    if (viec === "sua") { S.dangSua = true; return veChiTiet(b); }
    if (viec === "huy") { S.dangSua = false; return veChiTiet(b); }
    if (viec === "luu") { const moi = gomForm(b); const r = await api(`/api/bai/${b.so}`, "PUT", moi); S.dangSua = false; bao("Đã lưu bài #" + b.so); Object.assign(b, r); veChiTiet(b); return taiLai(); }
    if (viec === "them-slide") { const moi = gomForm(b); moi.slides.push({ chu: "", goi_y_anh: "" }); Object.assign(b, moi); return veChiTiet(b); }
    if (viec === "xoa-slide") { const moi = gomForm(b); moi.slides.splice(+el.dataset.i, 1); Object.assign(b, moi); return veChiTiet(b); }
    if (viec === "yeu-cau-sua") { $("#hopSua").classList.remove("an"); return $("#yeuCauSua").focus(); }
    if (viec === "dong-sua") return $("#hopSua").classList.add("an");
    if (viec === "gui-sua") { const y = $("#yeuCauSua").value.trim(); if (!y) return bao("Sếp ghi điều cần sửa nhé."); const r = await api(`/api/bai/${b.so}/sua`, "POST", { yeu_cau: y }); bao(r.tin); return taiLai(); }
    if (viec === "xoa") { if (!confirm(`Xoá bài #${b.so}?`)) return; await api(`/api/bai/${b.so}`, "DELETE"); S.moSo = null; dongChiTiet(); return taiLai(); }
    if (viec === "tao-anh") { el.disabled = true; el.textContent = "Đang tạo ảnh…"; const slides = await taoAnhSlide(b); await api(`/api/bai/${b.so}`, "PUT", { slides }); bao("Đã tạo " + slides.length + " ảnh slide"); return taiLai(); }
    if (viec === "da-dang") { const r = await api(`/api/bai/${b.so}/da-dang`, "POST", {}); bao("Đã ghi nhận bài đã đăng"); return taiLai(); }
    const r = await api(`/api/bai/${b.so}/${viec}`, "POST", {}); bao(r.tin || "Xong"); return taiLai();
  } catch (e) { bao("Lỗi: " + e.message); }
}

// ---------- Sự kiện ----------
document.addEventListener("click", async e => {
  const t = e.target;
  const tab = t.closest(".tab [data-tab]");
  if (tab) { S.tab = tab.dataset.tab; document.querySelectorAll(".tab [data-tab]").forEach(x => x.classList.toggle("dang", x === tab)); document.querySelectorAll(".khung-tab").forEach(x => x.classList.toggle("an", x.id !== "tab-" + S.tab)); return; }
  const the = t.closest("[data-so]:not([data-viec])"); if (the && !t.closest("#chiTiet")) return moChiTiet(+the.dataset.so);
  const xem = t.closest("[data-xem]"); if (xem) return moChiTiet(+xem.dataset.xem);
  const v = t.closest("[data-viec]"); if (v) { try { const r = await api(`/api/bai/${v.dataset.so}/${v.dataset.viec}`, "POST", {}); bao(r.tin || "Xong"); taiLai(); } catch (er) { bao("Lỗi: " + er.message); } return; }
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
$("#chonTrang").onchange = ve; $("#locTrangThai").onchange = veDanhSach; $("#locChu").oninput = veDanhSach;
$("#tuanTruoc").onclick = () => { S.thuHai.setDate(S.thuHai.getDate() - 7); veLich(); };
$("#tuanSau").onclick = () => { S.thuHai.setDate(S.thuHai.getDate() + 7); veLich(); };
$("#tuanNay").onclick = () => { S.thuHai = dauTuan(new Date()); veLich(); };
$("#nutBaiMoi").onclick = async () => { const h = new Date(); const b = await api("/api/bai", "POST", { ngay: iso(h), khung: h.getHours() < 6 ? "sang" : "chieu", chu_de: "" }); await taiLai(); moChiTiet(b.so); S.dangSua = true; veChiTiet(S.bai.find(x => x.so === b.so)); };
$("#nutLichTuan").onclick = async () => { const d = dauTuan(new Date()); d.setDate(d.getDate() + 7); if (!confirm(`Nhờ Claude lập lịch 14 bài cho tuần từ ${ddmm(iso(d))}?`)) return; const r = await api("/api/lich-tuan", "POST", { tu_ngay: iso(d) }); bao(r.tin); };
if ($("#nutChrome")) $("#nutChrome").onclick = async () => { if (!confirm("Mở Chrome riêng của ứng dụng để Sếp đăng nhập TikTok và Facebook (chỉ cần làm 1 lần). Đăng nhập xong thì đóng cửa sổ Chrome đó lại.")) return; try { await api("/api/dang-nhap-chrome", "POST", {}); } catch (e) { bao("Lỗi: " + e.message); } };
document.addEventListener("keydown", e => { if (e.key === "Escape" && S.moSo) dongChiTiet(); });

taiLai().catch(e => bao("Không tải được dữ liệu: " + e.message));
setInterval(() => { if (!S.dangSua) taiLai().catch(() => {}); }, 8000);
