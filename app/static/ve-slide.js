// Na Daily: vẽ ảnh slide 1080x1440, dùng chung cho trang chính và trang vẽ ngầm ve-anh.html
// w: lấy ảnh thu nhỏ (nhanh khi mở từ xa). Ảnh để trình duyệt tự nhớ, máy chủ báo khi ảnh đổi (ETag).
function anh(p, w, v) { const q = [w ? "w=" + w : "", v ? "v=" + v : ""].filter(Boolean).join("&"); return p ? "/" + p + (q ? "?" + q : "") : ""; }
function phienBan(b) { return b && b.lich_su ? b.lich_su.length : 0; }
async function api(duong, cach = "GET", than) {
  const r = await fetch(duong, { method: cach, headers: { "Content-Type": "application/json" }, body: than ? JSON.stringify(than) : undefined });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.loi || r.statusText);
  return j;
}
function taiAnh(src) { return new Promise((ok, loi) => { const i = new Image(); i.onload = () => ok(i); i.onerror = loi; i.src = src; }); }

function ngatDong(ctx, chu, rong) {
  const tu = chu.split(/\s+/); const dong = []; let d = "";
  tu.forEach(t => { const thu = d ? d + " " + t : t; if (ctx.measureText(thu).width > rong && d) { dong.push(d); d = t; } else d = thu; });
  if (d) dong.push(d); return dong;
}

// Sếp 20/12: bỏ nền xanh mặc định. Slide không có ảnh thì vẽ theo bộ màu, đổi theo từng bài.
const BO_MAU = [
  { a: "#ff8a00", b: "#e52e71", dam: "rgba(120,20,60,.88)", nhan: "#fff3b0" },
  { a: "#2f80ed", b: "#1c3faa", dam: "rgba(20,40,110,.88)", nhan: "#ffe066" },
  { a: "#c471ed", b: "#6a3de8", dam: "rgba(60,30,120,.88)", nhan: "#ffe9a8" },
  { a: "#f7b733", b: "#fc4a1a", dam: "rgba(130,40,10,.88)", nhan: "#ffffff" },
  { a: "#11998e", b: "#0b5e8c", dam: "rgba(5,60,80,.88)", nhan: "#ffe066" },
  { a: "#ff5f6d", b: "#b31f5a", dam: "rgba(110,15,50,.88)", nhan: "#fff1a8" },
];
const MAU_NOEL = { a: "#e53935", b: "#7b1010", dam: "rgba(90,10,10,.88)", nhan: "#ffe9a8" };
function chonMau(b) {
  if (/gi[áa]ng sinh|noel|christmas/i.test(`${b.chu_de || ""} ${b.tieu_de || ""}`)) return MAU_NOEL;
  return BO_MAU[(b.so || 0) % BO_MAU.length];
}
function veNenTrangTri(ctx, W, H, m, i) {
  const g = ctx.createLinearGradient(0, 0, W, H); g.addColorStop(0, m.a); g.addColorStop(1, m.b); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.save(); ctx.globalAlpha = .13; ctx.fillStyle = "#fff";
  const vong = [[W * .88, H * .1, 260], [W * .08, H * .82, 320], [W * .75, H * .9, 140], [W * .15, H * .18, 90]];
  vong.forEach(([x, y, r], k) => { ctx.beginPath(); ctx.arc(x + (i % 2 ? -40 : 40) * (k % 2), y, r, 0, Math.PI * 2); ctx.fill(); });
  ctx.globalAlpha = .1; ctx.lineWidth = 6; ctx.strokeStyle = "#fff";
  for (let k = 0; k < 6; k++) { ctx.beginPath(); ctx.moveTo(-200 + k * 90, H * .62); ctx.lineTo(W * .45 + k * 90, H + 100); ctx.stroke(); }
  ctx.restore();
}

async function taoAnhSlide(b) {
  const W = 1080, H = 1440; const c = document.createElement("canvas"); c.width = W; c.height = H; const ctx = c.getContext("2d");
  const slides = b.slides.map(s => ({ ...s }));
  for (let i = 0; i < slides.length; i++) {
    const s = slides[i];
    const m = chonMau(b);
    ctx.fillStyle = m.b; ctx.fillRect(0, 0, W, H);
    if (s.anh_nen) {
      const im = await taiAnh(anh(s.anh_nen)); const tl = Math.max(W / im.width, H / im.height);
      ctx.drawImage(im, (W - im.width * tl) / 2, (H - im.height * tl) / 2, im.width * tl, im.height * tl);
      // Sếp 20/12: banner/poster khác khổ dọc thì không cắt chữ: nền mờ + ảnh đặt trọn ở giữa
      if (Math.abs(im.width / im.height - W / H) > 0.12) {
        ctx.save(); ctx.filter = "blur(28px) brightness(.75)"; ctx.drawImage(im, (W - im.width * tl) / 2 - 40, (H - im.height * tl) / 2 - 40, im.width * tl + 80, im.height * tl + 80); ctx.restore();
        const vua = Math.min((W - 40) / im.width, (H - 420) / im.height);
        const rw = im.width * vua, rh = im.height * vua;
        ctx.drawImage(im, (W - rw) / 2, i === 0 ? 400 + (H - 500 - rh) / 2 : 110 + (H - 420 - rh) / 2, rw, rh);
      }
    } else {
      veNenTrangTri(ctx, W, H, m, i);
    }
    const dau = i === 0; const co = dau ? 92 : 70;
    ctx.font = `800 ${co}px -apple-system, "SF Pro Display", "Segoe UI", sans-serif`;
    const dong = (s.chu || "").split("\n").flatMap(x => ngatDong(ctx, x, W - 160)); const cao = dong.length * co * 1.22 + 70;
    const y0 = s.anh_nen ? (dau ? 120 : H - cao - 150) : (H - cao) / 2;
    if (s.anh_nen && dong.length) { ctx.fillStyle = m.dam; ctx.beginPath(); ctx.roundRect(50, y0, W - 100, cao, 36); ctx.fill(); }
    if (!s.anh_nen && dong.length) { ctx.fillStyle = "rgba(255,255,255,.9)"; ctx.fillRect(W / 2 - 90, y0 - 10, 180, 10); }
    ctx.fillStyle = dau ? m.nhan : "#ffffff"; ctx.textAlign = "center"; ctx.textBaseline = "top";
    dong.forEach((d, k) => ctx.fillText(d, W / 2, y0 + 35 + k * co * 1.22));
    ctx.fillStyle = "rgba(0,0,0,.35)"; ctx.fillRect(0, H - 90, W, 90);
    ctx.font = `600 34px -apple-system, "Segoe UI", sans-serif`; ctx.fillStyle = "#fff";
    ctx.fillText(`Le Nhan - BHX  ·  ${i + 1}/${slides.length}`, W / 2, H - 66);
    const kq = await api(`/api/bai/${b.so}/anh`, "POST", { ten: `slide-${i + 1}.png`, du_lieu: c.toDataURL("image/png") });
    s.anh = kq.duong;
  }
  return slides;
}

