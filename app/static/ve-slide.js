// Na Daily: vẽ ảnh slide 1080x1440, dùng chung cho trang chính và trang vẽ ngầm ve-anh.html
function anh(p) { return p ? "/" + p + "?v=" + Date.now().toString().slice(0, -4) : ""; }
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
    const dong = (s.chu || "").split("\n").flatMap(x => ngatDong(ctx, x, W - 160)); const cao = dong.length * co * 1.22 + 70;
    const y0 = s.anh_nen ? (dau ? 120 : H - cao - 150) : (H - cao) / 2;
    if (s.anh_nen && dong.length) { ctx.fillStyle = "rgba(6,96,42,.88)"; ctx.beginPath(); ctx.roundRect(50, y0, W - 100, cao, 36); ctx.fill(); }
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

