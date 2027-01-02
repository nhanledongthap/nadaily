"""Ứng dụng Na Daily: chạy trên máy Sếp, mở http://localhost:3000

Chạy:  python3 app/server.py
"""
import base64
import datetime
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claude_chay  # noqa: E402
import bai_sep  # noqa: E402
import kho  # noqa: E402
import telegram_bot  # noqa: E402

TINH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
TRUONG_SUA = ["tieu_de", "chu_de", "so_chu_de", "loai", "ngay", "khung", "gio", "trang", "moc_cau", "slides",
              "caption_tiktok", "caption_facebook", "hashtags", "links", "kiem_chung", "ghi_chu", "nhac_nen"]
TEN_FILE = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")


_khoa_anh_nho = threading.Lock()


def anh_nho(duong, w, khoa):
    """Tạo (và nhớ) ảnh thu nhỏ rộng w px, JPEG. Dùng sips (có sẵn trên Mac), không có thì ffmpeg. Lỗi trả None."""
    import hashlib
    import video
    thu_muc = os.path.join(kho.DU_LIEU, "anh-nho")
    os.makedirs(thu_muc, exist_ok=True)
    ra = os.path.join(thu_muc, hashlib.sha1((duong + khoa).encode("utf-8")).hexdigest()[:20] + ".jpg")
    if os.path.exists(ra):
        return ra
    with _khoa_anh_nho:
        if os.path.exists(ra):
            return ra
        tam = ra + ".tam.jpg"
        try:
            sips = video.tim_lenh("sips") or ("/usr/bin/sips" if os.path.exists("/usr/bin/sips") else None)
            if sips:
                subprocess.run([sips, "-s", "format", "jpeg", "-s", "formatOptions", "75", "--resampleWidth", str(w),
                                duong, "--out", tam], capture_output=True, timeout=60)
            if not os.path.exists(tam):
                ffmpeg = video.tim_lenh("ffmpeg")
                if ffmpeg:
                    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", duong, "-vf", "scale='min(%d,iw)':-2" % w,
                                    "-q:v", "4", tam], capture_output=True, timeout=60)
            if os.path.exists(tam) and os.path.getsize(tam) > 0:
                os.replace(tam, ra)
                return ra
        except Exception as e:  # noqa: BLE001
            kho.ghi_nhat_ky("loi.log", "ảnh thu nhỏ %s: %s" % (duong, e))
        return None


def tb_telegram(chu, nut=None):
    if telegram_bot.BOT:
        telegram_bot.BOT.thong_bao(chu, nut)


TEN_TRANG = {"tiktok": "TikTok", "facebook": "Facebook"}


def ket_qua_trang(bai):
    """len_lich {trang: mã} -> câu dễ hiểu cho Sếp (2/1: 'tiktok: bo_qua' khó hiểu)."""
    dong = []
    for t, v in (bai.get("len_lich") or {}).items():
        v = str(v)
        ten = TEN_TRANG.get(t.lower(), t)
        if v == "ok":
            y = "đã hẹn giờ"
        elif v.startswith("da_dang"):
            y = "đã đăng"
        elif v == "bo_qua":
            try:
                import an_toan_tiktok
                ld = an_toan_tiktok.ly_do_khong_tiktok(bai) if t.lower() == "tiktok" else None
            except Exception:  # noqa: BLE001
                ld = None
            y = "chưa đăng" + (" vì " + ld if ld else " (bỏ qua theo quy tắc an toàn)")
        elif v == "tam_dung":
            y = "tạm dừng, chưa đăng"
        elif v == "da_go_tam_dung":
            y = "đã gỡ hẹn giờ (đang tạm dừng)"
        elif v == "can_sep_dang":
            y = "Sếp cần đăng tay"
        elif v.startswith("loi"):
            y = "lỗi" + v[3:]
        else:
            y = v
        dong.append("• %s: %s" % (ten, y))
    return "\n".join(dong)


def khi_xong_viec(loai, so, ok, ghi_chu, tham_so):
    if not telegram_bot.BOT:
        return
    if loai in ("viet", "sua"):
        bai = kho.doc_bai(so)
        if ok and bai:
            for chat_id in telegram_bot.BOT.ch.get("nhom_cho_phep", []):
                telegram_bot.BOT.gui(chat_id, "📝 Bài #%d đã viết xong, Sếp duyệt giúp em:" % so)
                telegram_bot.BOT.gui_bai(chat_id, bai)
        else:
            tb_telegram("⚠️ Bài #%s chưa viết được: %s" % (so, ghi_chu[:500]))
    elif loai == "len_lich":
        bai = kho.doc_bai(so) or {}
        kq = ket_qua_trang(bai)
        tb_telegram(("⏰ Bài #%s đã hẹn giờ %s %s.\n%s" if ok else "⚠️ Bài #%s lên lịch chưa được (%s %s). %s")
                    % (so, bai.get("ngay"), bai.get("gio"), kq or ghi_chu[:400]))
    elif loai == "dang_ngay":
        bai = kho.doc_bai(so) or {}
        kq = ket_qua_trang(bai)
        link = " ".join((bai.get("link_dang") or {}).values()) if isinstance(bai.get("link_dang"), dict) else ""
        tb_telegram(("🚀 Bài #%s:\n%s\n%s" if ok else "⚠️ Bài #%s đăng ngay chưa được.\n%s\n%s")
                    % (so, kq or ghi_chu[:400], link))
    elif loai == "cap_nhat":
        bai = kho.doc_bai(so) or {}
        kq = ket_qua_trang(bai)
        tb_telegram(("✏️ Bài #%s đã cập nhật trên nền tảng, hẹn %s %s.\n%s" if ok else "⚠️ Bài #%s cập nhật chưa được (%s %s). %s")
                    % (so, bai.get("ngay"), bai.get("gio"), kq or ghi_chu[:400]))
    elif loai == "danh_gia":
        bai = kho.doc_bai(so) or {}
        tb_telegram(tin_danh_gia(bai) if ok else "⚠️ Bài #%s chưa đánh giá được: %s" % (so, ghi_chu[:500]))
    elif loai == "huy_lich":
        bai = kho.doc_bai(so) or {}
        kq = ket_qua_trang(bai)
        tb_telegram(("🗑 Bài #%s đã huỷ lịch, quay về Chờ duyệt.\n%s" if ok else "⚠️ Bài #%s huỷ lịch chưa xong. %s")
                    % (so, kq or ghi_chu[:400]))
    elif loai == "so_lieu_kenh":
        if not ok:
            kho.ghi_nhat_ky("loi.log", "số liệu kênh: %s" % ghi_chu[:300])
    elif loai == "lich_tuan":
        tb_telegram(("📅 " if ok else "⚠️ ") + ghi_chu[:1500])


def giao_danh_gia():
    """Bài đăng đủ 24 giờ, tới mốc 13h kế tiếp (trong vòng 7 ngày) mà chưa đánh giá: giao Nhã Vy đánh giá, gửi Telegram."""
    if not kho.cau_hinh().get("danh_gia_tu_dong", True):
        return
    now = datetime.datetime.now()
    for bai in kho.ds_bai():
        if bai.get("trang_thai") not in ("da_len_lich", "da_dang") or bai.get("danh_gia") or bai.get("danh_gia_giao"):
            continue
        try:
            luc_dang = datetime.datetime.strptime("%s %s" % (bai.get("ngay"), bai.get("gio")), "%Y-%m-%d %H:%M")
        except ValueError:
            continue
        # Sếp chốt 20/12: đánh giá lúc 13h mỗi ngày, mốc 13h đầu tiên sau khi bài đủ 24 giờ.
        du_24h = luc_dang + datetime.timedelta(hours=24)
        hh, mm = (kho.cau_hinh().get("gio_danh_gia") or "13:00").split(":")
        moc = du_24h.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
        if moc < du_24h:
            moc += datetime.timedelta(days=1)
        if moc <= now <= luc_dang + datetime.timedelta(days=7):
            bai["danh_gia_giao"] = kho.bay_gio()
            kho.luu_bai(bai, "Giao Nhã Vy đánh giá kết quả sau 24 giờ")
            claude_chay.them_viec("danh_gia", bai["so"])


def _luc(bai):
    try:
        return datetime.datetime.strptime("%s %s" % (bai.get("ngay"), bai.get("gio")), "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return None


def tu_dong_lich():
    """Sếp chốt 20/12: bài theo lịch viết trước 2 ngày, Sếp duyệt qua Telegram. (Thêm 25/12 vì trước đó phải giao tay.)
    1) Thiếu ô bài cho tuần tới thì tự lập lịch tuần (1 lần mỗi tuần).
    2) Ô bài theo lịch (sáng/chiều) còn Nháp, giờ đăng trong 2 ngày tới: giao Nhã Vy viết.
    3) Bài Chờ duyệt mà còn dưới 12 giờ tới giờ đăng: nhắc Sếp duyệt 1 lần; quá giờ thì báo 1 lần."""
    ch = kho.cau_hinh()
    if not ch.get("tu_dong_viet", True):
        return
    now = datetime.datetime.now()
    so_ngay = int(ch.get("viet_truoc_ngay", 2))
    ds = kho.ds_bai()
    # 1) lập lịch tuần khi ngày now+so_ngay chưa có ô bài theo lịch
    ngay_xa = (now + datetime.timedelta(days=so_ngay)).date()
    co_o = any(b.get("ngay") == ngay_xa.isoformat() and b.get("khung") in ("sang", "chieu") for b in ds)
    if not co_o:
        thu_hai = (ngay_xa - datetime.timedelta(days=ngay_xa.weekday())).isoformat()
        duong = os.path.join(kho.DU_LIEU, "lich-tu-dong.json")
        try:
            with open(duong, encoding="utf-8") as f:
                da_giao = json.load(f)
        except (OSError, ValueError):
            da_giao = []
        if thu_hai not in da_giao:
            da_giao.append(thu_hai)
            with open(duong, "w", encoding="utf-8") as f:
                json.dump(da_giao[-20:], f)
            claude_chay.them_viec("lich_tuan", tu_ngay=thu_hai)
            kho.ghi_nhat_ky("viec.log", "Tự lập lịch tuần %s (thiếu ô bài ngày %s)" % (thu_hai, ngay_xa))
    # 2) viết trước
    for bai in ds:
        luc = _luc(bai)
        if not luc or bai.get("khung") not in ("sang", "chieu") or bai.get("trang_thai") != "nhap":
            continue
        if now + datetime.timedelta(hours=1) <= luc <= now + datetime.timedelta(days=so_ngay):
            claude_chay.them_viec("viet", bai["so"])
    # 3) nhắc duyệt
    for bai in ds:
        luc = _luc(bai)
        if not luc or bai.get("trang_thai") != "cho_duyet" or bai.get("nguon") == "sep":
            continue
        if luc <= now and not bai.get("da_bao_qua_gio"):
            tb_telegram("⌛ Bài #%d (%s %s) đã qua giờ đăng mà chưa duyệt nên chưa lên kênh. Sếp bấm Đổi lịch để đăng giờ khác, "
                        "hoặc Từ chối nếu bỏ bài này." % (bai["so"], bai.get("ngay"), bai.get("gio")),
                        telegram_bot.BotNaDaily.nut_bai(bai))
            bai["da_bao_qua_gio"] = True
            kho.luu_bai(bai, "Báo Sếp: quá giờ đăng mà chưa duyệt")
        elif now < luc <= now + datetime.timedelta(hours=12) and not bai.get("da_nhac_duyet"):
            tb_telegram("⏳ Bài #%d đăng lúc %s %s đang chờ Sếp duyệt. Sếp duyệt giúp em trước giờ đăng nhé:"
                        % (bai["so"], bai.get("ngay"), bai.get("gio")), telegram_bot.BotNaDaily.nut_bai(bai))
            bai["da_nhac_duyet"] = True
            kho.luu_bai(bai, "Nhắc Sếp duyệt (còn dưới 12 giờ tới giờ đăng)")


def giao_so_lieu_kenh():
    """Mỗi ngày sau giờ đánh giá (13h) đọc lại số người theo dõi + số liệu bài 7 ngày cho trang Tổng quan."""
    import tong_quan
    ch = kho.cau_hinh()
    if not ch.get("danh_gia_tu_dong", True):
        return
    now = datetime.datetime.now()
    hh, mm = (ch.get("gio_danh_gia") or "13:00").split(":")
    if now < now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0) + datetime.timedelta(minutes=5):
        return
    kenh = tong_quan.doc_kenh()
    hom_nay = now.strftime("%Y-%m-%d")
    if kenh.get("giao_ngay") == hom_nay:
        return
    kenh["giao_ngay"] = hom_nay
    tong_quan.ghi_kenh(kenh)
    claude_chay.them_viec("so_lieu_kenh")


def tin_danh_gia(bai):
    d = bai.get("danh_gia") or {}
    def so(x):
        return "?" if x is None else (("%.1fK" % (x / 1000.0)) if isinstance(x, (int, float)) and x >= 1000 else str(x))
    dong = ["📊 Đánh giá bài #%d sau 24h: %s" % (bai["so"], bai.get("tieu_de") or bai.get("chu_de") or "")]
    t = d.get("tiktok")
    if isinstance(t, dict):
        dong.append("🎵 TikTok: %s xem · %s thích · %s bình luận · %s chia sẻ · %s lưu" % (
            so(t.get("xem")), so(t.get("thich")), so(t.get("binh_luan")), so(t.get("chia_se")), so(t.get("luu"))))
    f = d.get("facebook")
    if isinstance(f, dict):
        dong.append("📘 Facebook: %s cảm xúc · %s bình luận · %s chia sẻ" % (
            so(f.get("cam_xuc")), so(f.get("binh_luan")), so(f.get("chia_se"))))
    if d.get("xep_loai"):
        dong.append("\n⭐ %s. %s" % (d["xep_loai"], d.get("so_sanh", "")))
    for nhan, khoa in (("✅ Điểm mạnh", "diem_manh"), ("🔧 Nên chỉnh", "can_chinh"), ("💡 Bài sau", "goi_y_bai_sau")):
        if d.get(khoa):
            dong.append("\n%s:\n" % nhan + "\n".join("• " + x for x in d[khoa]))
    return "\n".join(dong)


def vong_nhac_gio():
    """Tới giờ đăng thì nhắc Sếp kiểm tra, nhất là bài Facebook cần Sếp tự bấm."""
    while True:
        try:
            bay_gio = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            for bai in kho.ds_bai():
                if bai.get("da_nhac") or bai.get("trang_thai") not in ("da_len_lich", "da_duyet"):
                    continue
                if "%s %s" % (bai.get("ngay"), bai.get("gio")) <= bay_gio:
                    ll = bai.get("len_lich") or {}
                    chu = "🔔 Tới giờ đăng bài #%d: %s." % (bai["so"], bai.get("tieu_de") or bai.get("chu_de"))
                    if any(v not in ("ok", "tam_dung", "bo_qua", "da_go_tam_dung") for v in ll.values()) or not ll:
                        chu += " Có trang chưa hẹn giờ được, Sếp mở ứng dụng để đăng tay nhé.\n%s" % (
                            ket_qua_trang(bai) or "Chưa lên lịch")
                    else:
                        chu += " Nền tảng sẽ tự đăng, Sếp kiểm tra giúp em rồi bấm Đã đăng."
                    tb_telegram(chu, telegram_bot.BotNaDaily.nut_bai(bai))
                    bai["da_nhac"] = True
                    kho.luu_bai(bai, "Đã nhắc giờ đăng")
            giao_danh_gia()
            tu_dong_lich()
            giao_so_lieu_kenh()
        except Exception as e:  # noqa: BLE001
            kho.ghi_nhat_ky("loi.log", "nhắc giờ: %s" % e)
        time.sleep(30)


class XuLy(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _tra(self, ma, du_lieu=None, loai="application/json; charset=utf-8", than=None):
        if than is None:
            than = json.dumps(du_lieu, ensure_ascii=False).encode("utf-8")
        self.send_response(ma)
        self.send_header("Content-Type", loai)
        self.send_header("Content-Length", str(len(than)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(than)

    def _doc_than(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def _file(self, duong):
        if not os.path.isfile(duong):
            return self._tra(404, {"loi": "không thấy"})
        with open(duong, "rb") as f:
            self._tra(200, loai=mimetypes.guess_type(duong)[0] or "application/octet-stream", than=f.read())

    def _anh(self, duong, w, co_phien_ban):
        """Ảnh slide: có ?w= thì trả ảnh thu nhỏ JPEG (nhanh khi Sếp mở từ xa qua iPhone).
        Trình duyệt được nhớ ảnh; ETag theo thời gian sửa file nên ảnh đổi là tải lại."""
        if not os.path.isfile(duong):
            return self._tra(404, {"loi": "không thấy"})
        st = os.stat(duong)
        w = int(w) if str(w).isdigit() else 0
        w = min(max(w, 120), 1440) if w else 0
        etag = '"%x-%x-%d"' % (int(st.st_mtime * 1000), st.st_size, w)
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.end_headers()
            return
        ra = duong
        if w:
            nho = anh_nho(duong, w, etag)
            if nho:
                ra = nho
        with open(ra, "rb") as f:
            than = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg" if ra != duong else (mimetypes.guess_type(duong)[0] or "image/png"))
        self.send_header("Content-Length", str(len(than)))
        self.send_header("ETag", etag)
        self.send_header("Cache-Control", "private, max-age=86400" if co_phien_ban else "no-cache")
        self.end_headers()
        self.wfile.write(than)

    def _file_doan(self, duong):
        """Gửi file lớn (video) theo từng đoạn, hỗ trợ Range để Safari/iPhone phát được."""
        if not os.path.isfile(duong):
            return self._tra(404, {"loi": "không thấy"})
        tong = os.path.getsize(duong)
        dau, cuoi = 0, tong - 1
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                dau = int(m.group(1))
                if m.group(2):
                    cuoi = min(int(m.group(2)), tong - 1)
            else:
                dau = max(0, tong - int(m.group(2)))
            if dau > cuoi:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % tong)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (dau, cuoi, tong))
        else:
            self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(duong)[0] or "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(cuoi - dau + 1))
        self.end_headers()
        with open(duong, "rb") as f:
            f.seek(dau)
            con = cuoi - dau + 1
            while con > 0:
                khoi = f.read(min(1024 * 1024, con))
                if not khoi:
                    break
                try:
                    self.wfile.write(khoi)
                except (BrokenPipeError, ConnectionResetError):
                    return
                con -= len(khoi)

    @staticmethod
    def _ten_hop_le(ten):
        # Máy này, hoặc link riêng Tailscale của Sếp (*.ts.net, chỉ thiết bị của Sếp vào được)
        ten = (ten or "").lower()
        return ten in ("localhost", "127.0.0.1") or ten.endswith(".ts.net")

    def _chi_cho_may_nay(self):
        # Chỉ nhận yêu cầu từ máy Sếp (hoặc iPhone/iPad của Sếp qua Tailscale), chặn trang web lạ gọi vào.
        host = (self.headers.get("Host") or "").split(":")[0]
        goc = self.headers.get("Origin")
        if not self._ten_hop_le(host):
            return False
        if goc and not self._ten_hop_le(urlparse(goc).hostname):
            return False
        return True

    def do_GET(self):
        if not self._chi_cho_may_nay():
            return self._tra(403, {"loi": "chỉ dùng trên máy này"})
        p = unquote(urlparse(self.path).path)
        if p in ("/", "/index.html"):
            return self._file(os.path.join(TINH, "index.html"))
        if p.startswith("/static/"):
            ten = os.path.basename(p)
            return self._file(os.path.join(TINH, ten))
        if p.startswith("/du-lieu/anh/") or (p.startswith("/du-lieu/video/") and p.lower().endswith(".jpg")):
            import video
            duong = os.path.realpath(os.path.join(kho.GOC, p.lstrip("/")))
            if not (duong.startswith(os.path.realpath(kho.THU_MUC_ANH) + os.sep)
                    or duong.startswith(os.path.realpath(video.THU_MUC_VIDEO) + os.sep)):
                return self._tra(403, {"loi": "cấm"})
            q = parse_qs(urlparse(self.path).query)
            return self._anh(duong, (q.get("w") or [""])[0], bool(q.get("v")))
        if p.startswith("/du-lieu/video/"):
            import video
            duong = os.path.realpath(os.path.join(kho.GOC, p.lstrip("/")))
            if not duong.startswith(os.path.realpath(video.THU_MUC_VIDEO) + os.sep):
                return self._tra(403, {"loi": "cấm"})
            return self._file_doan(duong)
        if p == "/api/tong-quan":
            ch = kho.cau_hinh()
            return self._tra(200, {
                "trang": kho.ds_trang(), "trang_thai": kho.TRANG_THAI,
                "hang_doi": claude_chay.trang_thai_hang_doi(),
                "telegram": telegram_bot.BOT.ten if telegram_bot.BOT else None,
                "gio_dang": ch.get("gio_dang"), "tu_dong_len_lich": ch.get("tu_dong_len_lich", True),
            })
        if p == "/api/tong-quan-kenh":
            import tong_quan
            q = parse_qs(urlparse(self.path).query)
            return self._tra(200, tong_quan.tinh((q.get("ngay") or ["7"])[0]))
        if p == "/api/bai":
            import an_toan_tiktok
            ds = kho.ds_bai()
            hom_nay = datetime.date.today().isoformat()
            for b in ds:
                if (b.get("ngay") or "") >= hom_nay and b.get("trang_thai") not in ("da_dang", "tu_choi") \
                        and "tiktok" in (b.get("trang") or []):
                    try:
                        b["khong_tiktok"] = an_toan_tiktok.ly_do_khong_tiktok(b)
                    except Exception:  # noqa: BLE001
                        pass
            return self._tra(200, ds)
        m = re.match(r"^/api/bai/(\d+)$", p)
        if m:
            bai = kho.doc_bai(int(m.group(1)))
            return self._tra(200 if bai else 404, bai or {"loi": "không có bài"})
        self._tra(404, {"loi": "không thấy"})

    def do_DELETE(self):
        if not self._chi_cho_may_nay():
            return self._tra(403, {"loi": "chỉ dùng trên máy này"})
        m = re.match(r"^/api/bai/(\d+)$", urlparse(self.path).path)
        if not m:
            return self._tra(404, {"loi": "không thấy"})
        bai = kho.doc_bai(int(m.group(1)))
        if not bai or bai.get("trang_thai") not in ("nhap", "tu_choi", "loi"):
            return self._tra(400, {"loi": "Chỉ xoá được bài Nháp, Từ chối hoặc Lỗi."})
        os.remove(kho.duong_dan_bai(bai["so"]))
        self._tra(200, {"ok": True})

    def do_PUT(self):
        if not self._chi_cho_may_nay():
            return self._tra(403, {"loi": "chỉ dùng trên máy này"})
        m = re.match(r"^/api/bai/(\d+)$", urlparse(self.path).path)
        if not m:
            return self._tra(404, {"loi": "không thấy"})
        bai = kho.doc_bai(int(m.group(1)))
        if not bai:
            return self._tra(404, {"loi": "không có bài"})
        moi = self._doc_than()
        cu_lich = {"ngay": bai.get("ngay"), "gio": bai.get("gio")}
        cu_slides = bai.get("slides") or []
        if isinstance(moi.get("slides"), list):
            # Chữ hoặc nền slide đổi mà ảnh vẫn là ảnh cũ: bỏ ảnh cũ để tạo lại
            for i, sl in enumerate(moi["slides"]):
                c = cu_slides[i] if i < len(cu_slides) else {}
                if sl.get("anh") and sl.get("anh") == c.get("anh") and (
                        sl.get("chu") != c.get("chu") or sl.get("anh_nen") != c.get("anh_nen")):
                    sl.pop("anh", None)
        for k in TRUONG_SUA:
            if k in moi:
                bai[k] = moi[k]
        viec = "Sếp sửa trên ứng dụng"
        if moi.get("giu_duyet") and bai.get("trang_thai") in ("da_duyet", "da_len_lich"):
            # Sếp sửa bài đã duyệt và chọn cập nhật luôn: giữ duyệt, bài đã hẹn giờ thì em sửa trên nền tảng
            da_hen = bai.get("trang_thai") == "da_len_lich"
            kho.luu_bai(bai, viec + " (giữ duyệt%s)" % (", cập nhật lên TikTok/Facebook" if da_hen else ""))
            if da_hen and not moi.get("chua_cap_nhat"):
                claude_chay.them_viec_can_anh("cap_nhat", bai["so"], cu=cu_lich)
            return self._tra(200, kho.doc_bai(bai["so"]))
        if bai.get("trang_thai") in ("da_duyet", "da_len_lich", "loi"):
            bai["trang_thai"] = "cho_duyet"
            bai["da_nhac"] = False
            viec += " (cần duyệt lại"
            viec += ", lưu ý bài đã hẹn giờ trên nền tảng)" if bai.get("len_lich") else ")"
        self._tra(200, kho.luu_bai(bai, viec))

    def do_POST(self):
        if not self._chi_cho_may_nay():
            return self._tra(403, {"loi": "chỉ dùng trên máy này"})
        p = urlparse(self.path).path
        m_video = re.match(r"^/api/bai/(\d+)/video$", p)
        if m_video:
            # Web gửi file video (thân là nguyên file, không phải JSON)
            import video
            so = int(m_video.group(1))
            bai = kho.doc_bai(so)
            if bai is None or bai.get("nguon") != "sep":
                return self._tra(404, {"loi": "không có bài Sếp gửi #%d" % so})
            ten = unquote(self.headers.get("X-Ten-File") or "video.mp4")
            duoi = ten.rsplit(".", 1)[-1] if "." in ten else "mp4"
            try:
                video.luu_video_tu_dong(so, self.rfile, int(self.headers.get("Content-Length") or 0), duoi)
            except ValueError as e:
                return self._tra(400, {"loi": str(e)})
            bai_sep.bat_dau_viet(so)
            return self._tra(200, {"bai": kho.doc_bai(so), "tin": "Em nhận video rồi, đang xem video và viết bài #%d, xong gửi Sếp duyệt." % so})
        than = self._doc_than()
        if p == "/api/bai":
            bai = kho.tao_bai(than.get("ngay"), than.get("khung", "sang"), than.get("chu_de", ""), than.get("loai", "CS"))
            return self._tra(200, bai)
        if p == "/api/bai-sep":
            # Sếp gửi bài thêm từ web: nội dung/link + ảnh (base64)
            ds = []
            for a in (than.get("anh") or [])[:10]:
                du_lieu = a.get("du_lieu", "")
                if "," in du_lieu:
                    du_lieu = du_lieu.split(",", 1)[1]
                duoi = (a.get("ten", "").rsplit(".", 1)[-1] if "." in a.get("ten", "") else "jpg")[:5]
                ds.append((base64.b64decode(du_lieu), duoi))
            cho_video = bool(than.get("cho_video"))
            if not (than.get("noi_dung") or "").strip() and not ds and not cho_video:
                return self._tra(400, {"loi": "Sếp nhập nội dung/link hoặc chọn ảnh/video"})
            bai = bai_sep.tao_bai(than.get("noi_dung", ""), ds, cho_video=cho_video, tu_quay=bool(than.get("tu_quay")))
            return self._tra(200, {"bai": bai, "tin": "Em đang viết bài #%d từ nội dung Sếp gửi, xong sẽ gửi Sếp duyệt." % bai["so"]})
        if p == "/api/cap-nhat-so-lieu":
            claude_chay.them_viec("so_lieu_kenh")
            return self._tra(200, {"tin": "Em đang đọc số liệu mới trên TikTok và Facebook, vài phút sau Sếp tải lại trang."})
        if p == "/api/goi-y-gio":
            return self._tra(200, {"ds": bai_sep.goi_y_gio(6)})
        if p == "/api/lich-tuan":
            claude_chay.them_viec("lich_tuan", tu_ngay=than["tu_ngay"])
            return self._tra(200, {"ok": True, "tin": "Đang lập lịch tuần, vài phút sau tải lại trang."})
        if p == "/api/dang-nhap-chrome":
            chrome = kho.cau_hinh().get("chrome_duong_dan")
            ho_so = os.path.join(kho.DU_LIEU, "chrome-profile")
            subprocess.Popen([chrome, "--user-data-dir=" + ho_so, "https://www.tiktok.com/login",
                              "https://www.facebook.com/"])
            return self._tra(200, {"ok": True})
        m = re.match(r"^/api/bai/(\d+)/([a-z-]+)$", p)
        if not m:
            return self._tra(404, {"loi": "không thấy"})
        so, viec = int(m.group(1)), m.group(2)
        bai = kho.doc_bai(so)
        if not bai:
            return self._tra(404, {"loi": "không có bài"})
        if viec == "duyet":
            if bai.get("nguon") == "sep" and than.get("cach") in ("ngay", "lich"):
                return self._tra(200, {"tin": bai_sep.duyet(so, than["cach"], than.get("ngay"), than.get("gio")), "bai": kho.doc_bai(so)})
            if bai.get("nguon") == "sep":
                return self._tra(400, {"loi": "Bài Sếp gửi: chọn Đăng ngay hoặc Lên lịch"})
            return self._tra(200, {"tin": telegram_bot.duyet_bai(so), "bai": kho.doc_bai(so)})
        if viec == "gui-duyet":
            return self._tra(200, {"bai": kho.doi_trang_thai(so, "cho_duyet", "Gửi chờ duyệt")})
        if viec == "tu-choi":
            return self._tra(200, {"bai": kho.doi_trang_thai(so, "tu_choi", "Sếp từ chối")})
        if viec == "da-dang":
            return self._tra(200, {"bai": kho.doi_trang_thai(so, "da_dang", "Sếp báo đã đăng", link_dang=than.get("link_dang", bai.get("link_dang", {})))})
        if viec == "viet":
            claude_chay.them_viec("viet", so)
            return self._tra(200, {"tin": "Em đang viết bài, xong sẽ chuyển sang Chờ duyệt."})
        if viec == "sua":
            claude_chay.them_viec("sua", so, yeu_cau=than.get("yeu_cau", ""))
            return self._tra(200, {"tin": "Em đang sửa bài theo ý Sếp."})
        if viec == "doi-lich":
            ngay, gio = str(than.get("ngay", "")), str(than.get("gio", ""))
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", ngay) or not re.match(r"^\d{2}:\d{2}$", gio):
                return self._tra(400, {"loi": "ngày/giờ không hợp lệ"})
            return self._tra(200, {"tin": claude_chay.doi_lich(so, ngay, gio)})
        if viec == "danh-gia":
            claude_chay.them_viec("danh_gia", so)
            return self._tra(200, {"tin": "Em đang xem kết quả bài, xong gửi Telegram cho Sếp."})
        if viec == "dung":
            return self._tra(200, {"tin": claude_chay.dung(so)})
        if viec == "huy-lich":
            claude_chay.dung(so)
            claude_chay.them_viec("huy_lich", so)
            return self._tra(200, {"tin": "Em đang gỡ lịch hẹn của bài trên TikTok/Facebook."})
        if viec == "len-lich":
            claude_chay.them_viec("len_lich", so)
            return self._tra(200, {"tin": "Em đang đưa bài lên lịch hẹn giờ."})
        if viec == "anh":
            ten = than.get("ten", "")
            if not TEN_FILE.match(ten):
                return self._tra(400, {"loi": "tên file không hợp lệ"})
            thu_muc = os.path.join(kho.THU_MUC_ANH, str(so))
            os.makedirs(thu_muc, exist_ok=True)
            du_lieu = than.get("du_lieu", "")
            if "," in du_lieu:
                du_lieu = du_lieu.split(",", 1)[1]
            with open(os.path.join(thu_muc, ten), "wb") as f:
                f.write(base64.b64decode(du_lieu))
            return self._tra(200, {"duong": "du-lieu/anh/%d/%s" % (so, ten)})
        self._tra(404, {"loi": "không thấy"})


def main():
    ch = kho.cau_hinh()
    claude_chay.dang_ky_nghe(khi_xong_viec)
    claude_chay.khoi_dong()
    try:
        ten_bot = telegram_bot.khoi_dong()
    except Exception as e:  # noqa: BLE001
        ten_bot = None
        print("⚠️  Không kết nối được Telegram: %s" % e)
    threading.Thread(target=vong_nhac_gio, daemon=True, name="nhac").start()
    cong = int(os.environ.get("NA_DAILY_CONG", ch.get("cong", 3000)))
    print("✅ Na Daily đang chạy: http://localhost:%d" % cong)
    print("   Telegram: %s" % ("@" + ten_bot if ten_bot else "chưa bật (xem cau-hinh.json)"))
    ThreadingHTTPServer(("127.0.0.1", cong), XuLy).serve_forever()


if __name__ == "__main__":
    main()
