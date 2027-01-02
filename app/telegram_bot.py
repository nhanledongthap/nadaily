"""Bot Telegram "Na Daily": Sếp tag @bot trong nhóm để ra lệnh, duyệt bài bằng nút bấm."""
import datetime
import json
import mimetypes
import os
import re
import threading
import time
import unicodedata
import urllib.request
import uuid

import bai_sep
import claude_chay
import kho
import ve_anh

HUONG_DAN = """Na Daily nghe lệnh ạ. Sếp tag @{ten} rồi gõ:
• hôm nay đăng gì : viết bài cho khung giờ tới
• lịch : xem lịch tuần này
• chờ duyệt : các bài đang chờ Sếp duyệt
• bài 12 : xem chi tiết bài số 12
• duyệt 12 : duyệt bài 12 (em tự hẹn giờ đăng)
• sửa 12 đổi câu mở đầu vui hơn : em viết lại theo ý Sếp
• từ chối 12
• đổi lịch 12 15/12 14:00 : đổi giờ đăng (đã hẹn giờ thì em sửa trên TikTok/Facebook)
• nhạc 12 lofi vui tươi : chọn kiểu/tên nhạc nền TikTok (bỏ trống = em tự chọn nhạc thương mại không lời)
• đánh giá 12 : xem kết quả bài 12 (em cũng tự đánh giá mỗi bài sau 24 giờ)
• dừng 12 : dừng ngay việc đang làm với bài 12 (vd lỡ bấm duyệt)
• huỷ lịch 12 : gỡ bài 12 đã hẹn giờ trên TikTok/Facebook
• đã đăng 12 : đánh dấu đã đăng
• lịch tuần sau : em lập lịch 14 bài tuần tới
📨 Bài Sếp muốn đăng thêm: gửi link, ảnh, video (dưới 20MB) hoặc "đăng thêm <nội dung>" vào nhóm (không cần tag). Có video thì em đăng nguyên video; link có clip thì em tự tải. Em viết thành bài rồi hỏi Sếp Đăng ngay hay Lên lịch.
🖼 Ảnh và chữ slide (không cần mở máy):
• gửi ảnh, chú thích "15" : gắn ảnh vào slide trống kế tiếp của bài 15 ("15 2" = slide 2)
• ảnh 15 : các ảnh Sếp gửi sau đó lần lượt thành nền slide 1, 2, 3...
• chữ 15 2 nội dung mới : đổi chữ slide 2
• thêm slide 15 nội dung / xoá slide 15 3
• tạo ảnh 15 : em làm ảnh slide và gửi Sếp xem
• id : xem mã nhóm / mã người dùng (để cấu hình)"""


CHUA_RO = ("Dạ em chưa rõ ý Sếp. Sếp nhắn kèm số bài giúp em, ví dụ: \"đăng tiktok 72\", \"sửa 72 ...\", "
           "\"duyệt 72\", hoặc gõ \"trợ giúp\" để xem các lệnh.")
# Lệnh cần số bài; Sếp nhắn không kèm số thì lấy bài vừa nhắc (dài trước ngắn sau)
LENH_CO_SO = ("tu choi", "huy lich", "danh gia", "da dang", "tao anh", "dang", "duyet", "sua", "dung", "bai")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower().strip()


class BotNaDaily(object):
    def __init__(self):
        self.ch = kho.cau_hinh()["telegram"]
        self.token = self.ch.get("token", "")
        self.ten = ""
        self.offset = 0
        self.cho_sua = {}  # message_id của tin hỏi "sửa gì" -> số bài
        self.sua_gan_nhat = None  # (chat_id, số bài, thời điểm): tin kế tiếp của Sếp trong 10 phút là nội dung sửa
        self.dang_nhan_anh = None  # (chat_id, số bài, slide kế tiếp hoặc None, thời điểm)
        self.nhom_anh = {}  # media_group_id -> [số bài, slide kế tiếp hoặc None]
        # Bài Sếp gửi thêm (20/12): gom link/ảnh/nội dung trong GOM_GIAY giây thành 1 bài
        self.gom = {}  # chat_id -> {"chu": [], "anh": [(bytes, duoi)], "hen": Timer, "msg_id": id}
        self.khoa_gom = threading.Lock()
        self.cho_gio = {}  # message_id tin hỏi giờ đăng -> số bài
        self.bai_gan_nhat = {}  # chat_id -> (số bài vừa nhắc tới, thời điểm): Sếp nhắn không kèm số thì hiểu là bài này

    # ---------- gọi API ----------
    def api(self, phuong_thuc, **tham_so):
        url = "https://api.telegram.org/bot%s/%s" % (self.token, phuong_thuc)
        du_lieu = json.dumps(tham_so).encode("utf-8")
        req = urllib.request.Request(url, data=du_lieu, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=70) as r:
            kq = json.loads(r.read().decode("utf-8"))
        if not kq.get("ok"):
            raise RuntimeError(kq.get("description"))
        return kq.get("result")

    def gui_anh(self, chat_id, duong_anh, chu_thich="", nut=None):
        ranh_gioi = uuid.uuid4().hex
        truong = {"chat_id": str(chat_id), "caption": chu_thich[:1000]}
        if nut:
            truong["reply_markup"] = json.dumps(nut)
        than = b""
        for k, v in truong.items():
            than += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (ranh_gioi, k, v)).encode("utf-8")
        loai = mimetypes.guess_type(duong_anh)[0] or "image/png"
        with open(duong_anh, "rb") as f:
            anh = f.read()
        than += ("--%s\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n"
                 % (ranh_gioi, os.path.basename(duong_anh), loai)).encode("utf-8") + anh + b"\r\n"
        than += ("--%s--\r\n" % ranh_gioi).encode("utf-8")
        req = urllib.request.Request("https://api.telegram.org/bot%s/sendPhoto" % self.token, data=than,
                                     headers={"Content-Type": "multipart/form-data; boundary=" + ranh_gioi})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))

    def gui(self, chat_id, chu, nut=None, tra_loi=None, ep_tra_loi=False):
        tham = {"chat_id": chat_id, "text": chu[:4000], "disable_web_page_preview": True}
        if nut:
            tham["reply_markup"] = nut
        elif ep_tra_loi:
            tham["reply_markup"] = {"force_reply": True, "selective": True}
        if tra_loi:
            tham["reply_to_message_id"] = tra_loi
        so = re.search(r"#(\d+)", chu or "")
        if so:
            self.bai_gan_nhat[chat_id] = (int(so.group(1)), time.time())
        return self.api("sendMessage", **tham)

    def thong_bao(self, chu, nut=None):
        for chat_id in self.ch.get("nhom_cho_phep", []):
            try:
                self.gui(chat_id, chu, nut)
            except Exception as e:  # noqa: BLE001
                kho.ghi_nhat_ky("telegram.log", "gửi lỗi: %s" % e)

    def gui_album(self, chat_id, ds_anh, chu_thich=""):
        ranh_gioi = uuid.uuid4().hex
        media, than = [], b""
        for i, duong in enumerate(ds_anh[:10]):
            media.append({"type": "photo", "media": "attach://a%d" % i})
            with open(duong, "rb") as f:
                than += ("--%s\r\nContent-Disposition: form-data; name=\"a%d\"; filename=\"%s\"\r\nContent-Type: image/png\r\n\r\n"
                         % (ranh_gioi, i, os.path.basename(duong))).encode("utf-8") + f.read() + b"\r\n"
        if chu_thich and media:
            media[0]["caption"] = chu_thich[:1000]
        dau = ("--%s\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n%s\r\n"
               "--%s\r\nContent-Disposition: form-data; name=\"media\"\r\n\r\n%s\r\n"
               % (ranh_gioi, chat_id, ranh_gioi, json.dumps(media))).encode("utf-8")
        than = dau + than + ("--%s--\r\n" % ranh_gioi).encode("utf-8")
        req = urllib.request.Request("https://api.telegram.org/bot%s/sendMediaGroup" % self.token, data=than,
                                     headers={"Content-Type": "multipart/form-data; boundary=" + ranh_gioi})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))

    def tai_file(self, file_id):
        f = self.api("getFile", file_id=file_id)
        url = "https://api.telegram.org/file/bot%s/%s" % (self.token, f["file_path"])
        with urllib.request.urlopen(url, timeout=120) as r:
            return r.read(), os.path.splitext(f["file_path"])[1].lstrip(".").lower() or "jpg"

    # ---------- bài Sếp gửi thêm ----------
    GOM_GIAY = 40

    def gom_bai(self, chat_id, msg_id, chu="", anh=None, video=None):
        with self.khoa_gom:
            g = self.gom.get(chat_id)
            moi = g is None
            if moi:
                g = self.gom[chat_id] = {"chu": [], "anh": [], "video": [], "hen": None, "msg_id": msg_id}
            if chu:
                g["chu"].append(chu)
            if anh:
                g["anh"].append(anh)
            if video:
                g["video"].append(video)
            if g["hen"]:
                g["hen"].cancel()
            g["hen"] = threading.Timer(self.GOM_GIAY, self.xong_gom, args=(chat_id,))
            g["hen"].daemon = True
            g["hen"].start()
        if moi:
            self.gui(chat_id, "📥 Em nhận bài Sếp gửi thêm. Sếp gửi tiếp ảnh/nội dung trong %d giây nữa thì em gom chung 1 bài."
                     % self.GOM_GIAY, tra_loi=msg_id)

    def xong_gom(self, chat_id):
        with self.khoa_gom:
            g = self.gom.pop(chat_id, None)
        if not g:
            return
        try:
            bai = bai_sep.tao_bai("\n".join(g["chu"]), g["anh"], ds_video=g["video"])
            self.gui(chat_id, "✍️ Em đang viết bài #%d từ %s Sếp gửi. Xong em gửi Sếp duyệt (chọn Đăng ngay hoặc Lên lịch)."
                     % (bai["so"], " + ".join(x for x in ("video" if g["video"] else "",
                                                          ("%d ảnh" % len(g["anh"])) if g["anh"] else "",
                                                          "nội dung" if g["chu"] else "") if x)))
        except Exception as e:  # noqa: BLE001
            kho.ghi_nhat_ky("telegram.log", "tạo bài Sếp gửi lỗi: %s" % e)
            self.gui(chat_id, "⚠️ Em chưa tạo được bài từ nội dung Sếp gửi: %s" % e)

    def hoi_cach_dang(self, chat_id, so):
        """Bài Sếp gửi thêm: khi duyệt hỏi Đăng ngay hay Lên lịch."""
        self.gui(chat_id, "Bài #%d: Sếp muốn đăng thế nào ạ?" % so, nut={"inline_keyboard": [
            [{"text": "🚀 Đăng ngay", "callback_data": "dangngay:%d" % so},
             {"text": "🕒 Lên lịch", "callback_data": "lenlich:%d" % so}]]})

    def hoi_gio(self, chat_id, so):
        hang = [[{"text": "⏰ %s %s" % ("%s/%s" % (ng[8:10], ng[5:7]), g),
                  "callback_data": "hen:%d:%s%s" % (so, ng.replace("-", ""), g.replace(":", ""))}]
                for ng, g in bai_sep.goi_y_gio(4)]
        hang.append([{"text": "✍️ Giờ khác", "callback_data": "giokhac:%d" % so}])
        self.gui(chat_id, "Hẹn giờ đăng bài #%d lúc nào ạ?" % so, nut={"inline_keyboard": hang})

    # ---------- ảnh và chữ slide qua Telegram ----------
    @staticmethod
    def gan_anh(so, vi_tri, du_lieu, duoi):
        """Gắn ảnh làm nền slide. vi_tri None: slide đầu tiên chưa có nền, hết thì thêm slide mới."""
        bai = kho.doc_bai(so)
        slides = bai.setdefault("slides", [])
        if vi_tri is None:
            trong = [i for i, sl in enumerate(slides) if not sl.get("anh_nen")]
            vi_tri = trong[0] + 1 if trong else len(slides) + 1
        while len(slides) < vi_tri:
            slides.append({"chu": "", "goi_y_anh": ""})
        thu_muc = os.path.join(kho.THU_MUC_ANH, str(so))
        os.makedirs(thu_muc, exist_ok=True)
        ten = "nen-%d-%d.%s" % (vi_tri, int(time.time() * 1000), re.sub(r"[^a-z0-9]", "", duoi) or "jpg")
        with open(os.path.join(thu_muc, ten), "wb") as f:
            f.write(du_lieu)
        sl = slides[vi_tri - 1]
        sl["anh_nen"] = "du-lieu/anh/%d/%s" % (so, ten)
        sl.pop("anh", None)
        doi_lai_cho_duyet(bai)
        kho.luu_bai(bai, "Sếp gửi ảnh nền slide %d qua Telegram" % vi_tri)
        return vi_tri, len(slides)

    def nhan_anh(self, m):
        chat_id = m["chat"]["id"]
        chu = re.sub(r"@\w+", "", m.get("caption") or "").strip()
        # Chú thích chỉ là số ("15" / "#15 2") thì là ảnh cho bài có sẵn; chú thích là nội dung thì là bài Sếp gửi thêm
        so_trong_chu = [int(x) for x in re.findall(r"\d+", chu)] if re.match(r"^#?\d+(\s+\d+)?$", chu) else []
        mg = m.get("media_group_id")
        tra_loi = m.get("reply_to_message") or {}
        so = vi_tri = None
        if so_trong_chu:
            so = so_trong_chu[0]
            vi_tri = so_trong_chu[1] if len(so_trong_chu) > 1 else None
        elif mg and mg in self.nhom_anh:
            so, vi_tri = self.nhom_anh[mg]
        elif re.search(r"#(\d+)", tra_loi.get("text") or tra_loi.get("caption") or ""):
            so = int(re.search(r"#(\d+)", tra_loi.get("text") or tra_loi.get("caption") or "").group(1))
        elif self.dang_nhan_anh and self.dang_nhan_anh[0] == chat_id and time.time() - self.dang_nhan_anh[3] < 1800:
            so, vi_tri = self.dang_nhan_anh[1], self.dang_nhan_anh[2]
        if so is None:
            # Ảnh không gắn với bài nào: Sếp gửi bài thêm, gom làm bài mới
            file_id = m["photo"][-1]["file_id"] if m.get("photo") else m["document"]["file_id"]
            self.gom_bai(chat_id, m["message_id"], chu=chu, anh=self.tai_file(file_id))
            return
        if kho.doc_bai(so) is None:
            return self.gui(chat_id, "Không có bài #%d." % so, tra_loi=m["message_id"])
        if m.get("photo"):
            file_id = m["photo"][-1]["file_id"]
        else:
            file_id = m["document"]["file_id"]
        du_lieu, duoi = self.tai_file(file_id)
        da_hen = kho.doc_bai(so).get("trang_thai") == "da_len_lich"
        dung, tong = self.gan_anh(so, vi_tri, du_lieu, duoi)
        if da_hen:
            self.gui(chat_id, "Lưu ý: bài #%d đã hẹn giờ rồi. Đổi ảnh xong Sếp phải duyệt lại, và xoá lịch cũ trong TikTok Studio / Facebook để không đăng 2 lần." % so)
        ke = dung + 1 if vi_tri is not None else None
        if mg:
            self.nhom_anh[mg] = (so, ke)
        if self.dang_nhan_anh and self.dang_nhan_anh[1] == so and not so_trong_chu:
            self.dang_nhan_anh = (chat_id, so, dung + 1, time.time())
        self.gui(chat_id, "🖼 Đã gắn ảnh vào slide %d/%d bài #%d. Gửi xong ảnh thì gõ \"@%s tạo ảnh %d\"."
                 % (dung, tong, so, self.ten, so), tra_loi=m["message_id"])

    def nhan_video(self, m):
        """Sếp gửi clip vào nhóm (21/12): gom làm bài Sếp gửi thêm, đăng nguyên video."""
        chat_id = m["chat"]["id"]
        chu = re.sub(r"@\w+", "", m.get("caption") or "").strip()
        tep = m.get("video") or m.get("video_note") or m.get("document") or {}
        if (tep.get("file_size") or 0) > 20 * 1024 * 1024:
            link = (kho.cau_hinh().get("link_app") or "").strip()
            return self.gui(chat_id, "⚠️ Telegram chỉ cho bot nhận video dưới 20MB. Sếp gửi video này qua nút "
                            "\"📨 Gửi bài đăng thêm\" trên web giúp em nhé%s" % ((": " + link) if link else "."),
                            tra_loi=m["message_id"])
        try:
            du_lieu, duoi = self.tai_file(tep["file_id"])
        except Exception as e:  # noqa: BLE001
            return self.gui(chat_id, "⚠️ Em chưa tải được video: %s. Sếp gửi qua web giúp em nhé." % e, tra_loi=m["message_id"])
        if duoi not in ("mp4", "mov", "m4v", "webm", "mkv", "3gp"):
            duoi = "mp4"
        self.gom_bai(chat_id, m["message_id"], chu=chu, video=(du_lieu, duoi))

    def tao_anh_va_gui(self, chat_id, so):
        ok, kq = ve_anh.tao_anh(so)
        if not ok:
            return self.gui(chat_id, "⚠️ " + kq)
        bai = kho.doc_bai(so)
        ds = [os.path.join(kho.GOC, sl["anh"]) for sl in bai["slides"] if sl.get("anh")]
        try:
            self.gui_album(chat_id, ds, "Ảnh slide bài #%d (%d ảnh)" % (so, len(ds)))
        except Exception as e:  # noqa: BLE001
            kho.ghi_nhat_ky("telegram.log", "gửi album lỗi: %s" % e)
        self.gui(chat_id, self.tom_tat(bai, False), self.nut_bai(bai))

    # ---------- hiển thị ----------
    @staticmethod
    def nut_bai(bai):
        so = bai["so"]
        hang = []
        if bai.get("trang_thai") in ("cho_duyet", "loi", "nhap") and bai.get("nguon") == "sep":
            hang.append([{"text": "🚀 Đăng ngay", "callback_data": "dangngay:%d" % so},
                         {"text": "🕒 Lên lịch", "callback_data": "lenlich:%d" % so}])
            hang.append([{"text": "✏️ Sửa", "callback_data": "sua:%d" % so},
                         {"text": "❌ Từ chối", "callback_data": "tuchoi:%d" % so}])
        elif bai.get("trang_thai") in ("cho_duyet", "loi", "nhap"):
            hang.append([{"text": "✅ Duyệt", "callback_data": "duyet:%d" % so},
                         {"text": "✏️ Sửa", "callback_data": "sua:%d" % so},
                         {"text": "❌ Từ chối", "callback_data": "tuchoi:%d" % so}])
        if bai.get("trang_thai") in ("da_duyet", "dang_len_lich", "dang_viet"):
            hang.append([{"text": "⛔ Dừng", "callback_data": "dung:%d" % so}])
        if bai.get("trang_thai") in ("da_len_lich", "da_duyet"):
            hang.append([{"text": "📢 Đã đăng", "callback_data": "dadang:%d" % so},
                         {"text": "🗑 Huỷ lịch", "callback_data": "huylich:%d" % so}])
        link = (kho.cau_hinh().get("link_app") or "").strip()
        if link.startswith("https://"):
            hang.append([{"text": "🌐 Mở bài trên web để chỉnh", "url": "%s/#bai=%d" % (link.rstrip("/"), so)}])
        return {"inline_keyboard": hang} if hang else None

    @staticmethod
    def tom_tat(bai, day_du=True):
        dong = ["#%d · %s %s %s · %s · %s" % (
            bai["so"], bai.get("ngay", ""), bai.get("gio", ""), bai.get("loai", ""),
            kho.TRANG_THAI.get(bai.get("trang_thai"), bai.get("trang_thai")),
            bai.get("tieu_de") or bai.get("chu_de") or "(chưa có chủ đề)")]
        if not day_du:
            return dong[0]
        if bai.get("moc_cau"):
            dong.append("\n🎣 Móc câu: " + bai["moc_cau"][0])
        try:
            import an_toan_tiktok
            ld = an_toan_tiktok.ly_do_khong_tiktok(bai) if bai.get("trang_thai") != "da_dang" else None
        except Exception:  # noqa: BLE001
            ld = None
        if ld:
            dong.append("\n📵 Không đăng TikTok: %s. Facebook vẫn đăng." % ld)
        if bai.get("video"):
            dong.append("\n🎬 Bài video: đăng nguyên clip, giữ âm thanh gốc (xem video trên web).")
        if bai.get("slides"):
            dong.append("\n🖼 Slide:")
            for i, s in enumerate(bai["slides"], 1):
                dong.append("  %d. %s" % (i, s.get("chu", "")))
        if bai.get("caption_tiktok"):
            dong.append("\n🎵 TikTok:\n" + bai["caption_tiktok"])
        if bai.get("caption_facebook"):
            dong.append("\n📘 Facebook:\n" + bai["caption_facebook"])
        if bai.get("hashtags"):
            dong.append("\n# " + " ".join(bai["hashtags"]))
        for l in bai.get("links", []):
            dong.append("🔗 %s: %s" % (l.get("nen_tang", ""), l.get("url", "")))
        if bai.get("nhac_da_chon"):
            dong.append("🎶 " + " · ".join("%s: %s" % kv for kv in bai["nhac_da_chon"].items()))
        elif bai.get("nhac_nen"):
            dong.append("🎶 Nhạc Sếp muốn: " + bai["nhac_nen"])
        canh_bao = [k for k in bai.get("kiem_chung", []) if "✅" not in str(k.get("trang_thai", ""))]
        if canh_bao:
            dong.append("\n⚠️ Cần Sếp xác nhận:")
            for k in canh_bao:
                dong.append("  • %s (%s)" % (k.get("thong_tin", ""), k.get("trang_thai", "")))
        return "\n".join(dong)

    def gui_bai(self, chat_id, bai):
        anh = [s.get("anh") for s in bai.get("slides", []) if s.get("anh")]
        nhan = "Slide 1 bài #%d" % bai["so"]
        if bai.get("video") and bai.get("khung_hinh"):
            anh = list(bai["khung_hinh"])
            nhan = "🎬 Khung hình trong video bài #%d" % bai["so"]
        if anh and os.path.exists(os.path.join(kho.GOC, anh[0])):
            try:
                self.gui_anh(chat_id, os.path.join(kho.GOC, anh[0]), nhan)
            except Exception as e:  # noqa: BLE001
                kho.ghi_nhat_ky("telegram.log", "gửi ảnh lỗi: %s" % e)
        self.gui(chat_id, self.tom_tat(bai), self.nut_bai(bai))

    # ---------- xử lý lệnh ----------
    def duoc_phep(self, chat_id, nguoi_id):
        nhom = self.ch.get("nhom_cho_phep", [])
        nguoi = self.ch.get("nguoi_cho_phep", [])
        return chat_id in nhom and (not nguoi or nguoi_id in nguoi)

    def bai_tiep_theo(self):
        bay_gio = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        for bai in kho.ds_bai():
            if "%s %s" % (bai.get("ngay"), bai.get("gio")) >= bay_gio and bai.get("trang_thai") in ("nhap", "loi"):
                return bai
        # chưa có ô nào: tạo ô cho khung kế tiếp
        now = datetime.datetime.now()
        gio = kho.cau_hinh().get("gio_dang", {})
        for cong_ngay in range(0, 3):
            ngay = (now + datetime.timedelta(days=cong_ngay)).strftime("%Y-%m-%d")
            for khung in ("sang", "chieu"):
                if "%s %s" % (ngay, gio.get(khung, "05:30" if khung == "sang" else "14:00")) > bay_gio:
                    return kho.tao_bai(ngay, khung)
        return None

    def lam_lenh(self, chat_id, nguoi_id, chu, msg_id, tra_loi_cho=None, khong_tag=False):
        goc = chu
        chu = re.sub(r"@\w+", "", chu).strip()
        k = bo_dau(chu).lstrip("/")
        so = re.search(r"\d+", k)
        so = int(so.group()) if so else None
        # 2/1: Sếp nhắn không kèm số bài ("Đăng TikTok luôn") -> hiểu là bài vừa nhắc trong 60 phút
        gan = self.bai_gan_nhat.get(chat_id)
        # Câu nói thường có ý "đăng lên TikTok/Facebook" ở giữa câu ("bài này đăng tiktok luôn nha") -> lệnh đăng
        if not k.startswith("dang") and tra_loi_cho not in self.cho_sua and re.search(
                r"\bdang\b.*\b(tiktok|facebook|fb)\b|\b(tiktok|facebook|fb)\b.*\bluon\b", k):
            trang_noi = " ".join(t for t in ("tiktok", "facebook", "fb") if re.search(r"\b%s\b" % t, k))
            chu = "đăng %s%s" % (trang_noi, (" %d" % so) if so else "")
            k = bo_dau(chu)
        if so is None and gan and time.time() - gan[1] < 3600 and tra_loi_cho not in self.cho_sua:
            for lenh in LENH_CO_SO:
                if k == lenh or k.startswith(lenh + " "):
                    so = gan[0]
                    n = len(lenh.split())
                    tu = chu.split()
                    chu = " ".join(tu[:n] + [str(so)] + tu[n:])
                    k = bo_dau(chu).lstrip("/")
                    break

        if k.startswith("id"):
            return self.gui(chat_id, "Mã nhóm (chat_id): %s\nMã của Sếp (user_id): %s" % (chat_id, nguoi_id), tra_loi=msg_id)
        if not self.duoc_phep(chat_id, nguoi_id):
            return self.gui(chat_id, "Nhóm hoặc người dùng này chưa được cấp quyền. Gõ 'id' để lấy mã rồi thêm vào cau-hinh.json.", tra_loi=msg_id)

        if tra_loi_cho in self.cho_sua:
            so_bai = self.cho_sua.pop(tra_loi_cho)
            self.sua_gan_nhat = None
            claude_chay.them_viec("sua", so_bai, yeu_cau=goc)
            return self.gui(chat_id, "Dạ, em đang sửa bài #%d theo ý Sếp." % so_bai, tra_loi=msg_id)

        if k in ("", "start", "trogiup", "help", "tro giup"):
            return self.gui(chat_id, HUONG_DAN.format(ten=self.ten))
        if k.startswith("hom nay") or k.startswith("homnay") or k.startswith("viet bai"):
            bai = self.bai_tiep_theo()
            if not bai:
                return self.gui(chat_id, "Em chưa tìm được khung giờ trống ạ.")
            claude_chay.them_viec("viet", bai["so"])
            return self.gui(chat_id, "Dạ, em đang viết bài #%d (%s %s). Xong em gửi Sếp duyệt." % (bai["so"], bai["ngay"], bai["gio"]), tra_loi=msg_id)
        if k.startswith("lich tuan") or k.startswith("lichtuan"):
            now = datetime.date.today()
            thu_hai = now + datetime.timedelta(days=7 - now.weekday())
            claude_chay.them_viec("lich_tuan", tu_ngay=thu_hai.isoformat(), chat_id=chat_id)
            return self.gui(chat_id, "Dạ, em đang lập lịch tuần từ %s." % thu_hai.strftime("%d/%m"), tra_loi=msg_id)
        if k.startswith("lich"):
            now = datetime.date.today()
            thu_hai = now - datetime.timedelta(days=now.weekday())
            cuoi = thu_hai + datetime.timedelta(days=6)
            ds = [b for b in kho.ds_bai() if thu_hai.isoformat() <= b.get("ngay", "") <= cuoi.isoformat()]
            if not ds:
                return self.gui(chat_id, "Tuần này chưa có bài. Gõ 'lịch tuần sau' hoặc 'hôm nay đăng gì'.")
            return self.gui(chat_id, "📅 Lịch tuần này:\n" + "\n".join(self.tom_tat(b, False) for b in ds))
        if k.startswith("cho duyet") or k.startswith("choduyet"):
            ds = [b for b in kho.ds_bai() if b.get("trang_thai") == "cho_duyet"]
            if not ds:
                return self.gui(chat_id, "Không có bài nào chờ duyệt ạ.")
            for b in ds[:5]:
                self.gui_bai(chat_id, b)
            return None
        if so is None:
            if khong_tag:
                return self.gui(chat_id, CHUA_RO, tra_loi=msg_id)
            return self.gui(chat_id, "Em chưa hiểu lệnh. " + HUONG_DAN.format(ten=self.ten))
        bai = kho.doc_bai(so)
        if bai is None:
            return self.gui(chat_id, "Không có bài #%d." % so)
        if k.startswith("tao anh"):
            threading.Thread(target=self.tao_anh_va_gui, args=(chat_id, so), daemon=True).start()
            return self.gui(chat_id, "Dạ, em đang tạo ảnh slide bài #%d, khoảng 1 phút." % so, tra_loi=msg_id)
        if k.startswith("them slide"):
            noi_dung = re.sub(r"^\S+\s+\S+\s*\d+\s*", "", chu).strip()
            bai.setdefault("slides", []).append({"chu": noi_dung, "goi_y_anh": ""})
            doi_lai_cho_duyet(bai)
            kho.luu_bai(bai, "Sếp thêm slide qua Telegram")
            return self.gui(chat_id, "Đã thêm slide %d cho bài #%d." % (len(bai["slides"]), so), tra_loi=msg_id)
        if k.startswith("xoa slide"):
            sos = [int(x) for x in re.findall(r"\d+", k)]
            if len(sos) < 2 or not 1 <= sos[1] <= len(bai.get("slides", [])):
                return self.gui(chat_id, "Sếp gõ: xoá slide <số bài> <số slide>, ví dụ: xoá slide 15 3", tra_loi=msg_id)
            bai["slides"].pop(sos[1] - 1)
            for sl in bai["slides"]:
                sl.pop("anh", None)
            doi_lai_cho_duyet(bai)
            kho.luu_bai(bai, "Sếp xoá slide %d qua Telegram" % sos[1])
            return self.gui(chat_id, "Đã xoá slide %d bài #%d. Gõ \"tạo ảnh %d\" để làm lại ảnh." % (sos[1], so, so), tra_loi=msg_id)
        if k.startswith("anh"):
            sos = [int(x) for x in re.findall(r"\d+", k)]
            bat_dau = sos[1] if len(sos) > 1 else 1
            self.dang_nhan_anh = (chat_id, so, bat_dau, time.time())
            return self.gui(chat_id, "Dạ, Sếp gửi ảnh vào nhóm. Ảnh đầu tiên làm nền slide %d bài #%d, các ảnh sau lần lượt slide kế tiếp."
                            % (bat_dau, so), tra_loi=msg_id)
        if k.startswith("chu"):
            mm = re.match(r"^\S+\s+(\d+)\s+(\d+)\s+(.+)$", chu, re.S)
            if not mm:
                return self.gui(chat_id, "Sếp gõ: chữ <số bài> <số slide> <nội dung>, ví dụ: chữ 15 2 Mua 5 tặng 5", tra_loi=msg_id)
            i = int(mm.group(2))
            slides = bai.setdefault("slides", [])
            if not 1 <= i <= len(slides) + 1:
                return self.gui(chat_id, "Bài #%d chỉ có %d slide." % (so, len(slides)), tra_loi=msg_id)
            if i == len(slides) + 1:
                slides.append({"chu": "", "goi_y_anh": ""})
            slides[i - 1]["chu"] = mm.group(3).strip()
            slides[i - 1].pop("anh", None)
            doi_lai_cho_duyet(bai)
            kho.luu_bai(bai, "Sếp sửa chữ slide %d qua Telegram" % i)
            return self.gui(chat_id, "Đã đổi chữ slide %d bài #%d. Gõ \"tạo ảnh %d\" để làm lại ảnh." % (i, so, so), tra_loi=msg_id)
        if k.startswith("bai"):
            return self.gui_bai(chat_id, bai)
        if re.match(r"^dang(?! them)\b", k):
            chu_tl, nut = self.dang_them_trang(bai, k)
            return self.gui(chat_id, chu_tl, nut=nut, tra_loi=msg_id)
        if k.startswith("duyet"):
            if bai.get("nguon") == "sep":
                return self.hoi_cach_dang(chat_id, so)
            return self.gui(chat_id, duyet_bai(so), tra_loi=msg_id)
        if k.startswith("sua"):
            y = re.sub(r"^\S+\s*\d+\s*", "", chu).strip()
            if not y:
                m = self.gui(chat_id, "Sửa bài #%d: Sếp trả lời tin này, ghi điều cần sửa." % so, ep_tra_loi=True)
                self.cho_sua[m["message_id"]] = so
                self.sua_gan_nhat = (chat_id, so, time.time())
                return None
            claude_chay.them_viec("sua", so, yeu_cau=y)
            return self.gui(chat_id, "Dạ, em đang sửa bài #%d." % so, tra_loi=msg_id)
        if k.startswith("doi lich") or k.startswith("doilich"):
            mm = re.search(r"(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\s+(\d{1,2})[:h](\d{2})", chu)
            if not mm:
                return self.gui(chat_id, "Sếp gõ: đổi lịch <số bài> <dd/mm> <hh:mm>, ví dụ: đổi lịch 15 14/12 14:00", tra_loi=msg_id)
            hom_nay = datetime.date.today()
            nam = int(mm.group(3)) if mm.group(3) else hom_nay.year
            try:
                ngay = datetime.date(nam, int(mm.group(2)), int(mm.group(1)))
                if not mm.group(3) and ngay < hom_nay:
                    ngay = ngay.replace(year=nam + 1)
            except ValueError:
                return self.gui(chat_id, "Ngày không hợp lệ ạ.", tra_loi=msg_id)
            gio = "%02d:%s" % (int(mm.group(4)), mm.group(5))
            return self.gui(chat_id, claude_chay.doi_lich(so, ngay.isoformat(), gio), tra_loi=msg_id)
        if k.startswith("danh gia"):
            claude_chay.them_viec("danh_gia", so)
            return self.gui(chat_id, "Dạ, Nhã Vy đang xem kết quả bài #%d, xong em gửi Sếp." % so, tra_loi=msg_id)
        if k.startswith("nhac"):
            y = re.sub(r"^\S+\s*\d+\s*", "", chu).strip()
            bai["nhac_nen"] = y
            kho.luu_bai(bai, "Sếp chọn nhạc nền qua Telegram: %s" % (y or "em tự chọn"))
            them = " Bài đã hẹn giờ, Sếp gõ \"đổi lịch\" giữ giờ cũ hoặc sửa trên ứng dụng để em cập nhật nhạc." if bai.get("trang_thai") == "da_len_lich" else ""
            return self.gui(chat_id, "🎶 Bài #%d: %s.%s" % (so, ("nhạc nền \"%s\"" % y) if y else "em tự chọn nhạc thương mại không lời", them), tra_loi=msg_id)
        if k.startswith("dung"):
            return self.gui(chat_id, claude_chay.dung(so), tra_loi=msg_id)
        if k.startswith("huy lich") or k.startswith("huylich"):
            claude_chay.dung(so)
            claude_chay.them_viec("huy_lich", so)
            return self.gui(chat_id, "Dạ, em đang gỡ lịch hẹn bài #%d trên TikTok/Facebook." % so, tra_loi=msg_id)
        if k.startswith("tu choi") or k.startswith("tuchoi"):
            kho.doi_trang_thai(so, "tu_choi", "Sếp từ chối qua Telegram")
            return self.gui(chat_id, "Đã từ chối bài #%d." % so, tra_loi=msg_id)
        if k.startswith("da dang") or k.startswith("dadang"):
            kho.doi_trang_thai(so, "da_dang", "Sếp báo đã đăng")
            return self.gui(chat_id, "Đã ghi nhận bài #%d đã đăng." % so, tra_loi=msg_id)
        if khong_tag:
            return self.gui(chat_id, CHUA_RO, tra_loi=msg_id)
        return self.gui(chat_id, "Em chưa hiểu lệnh. " + HUONG_DAN.format(ten=self.ten))

    @staticmethod
    def dang_them_trang(bai, k, xac_nhan=False):
        """'đăng tiktok 72' / 'đăng 72': đăng ngay bài lên trang còn thiếu (2/1). Hỏi xác nhận trước, giữ quy tắc an toàn TikTok.
        Trả về (câu trả lời, nút)."""
        import an_toan_tiktok
        so = bai["so"]
        muon = [t for t in ("tiktok", "facebook") if t in k or (t == "facebook" and re.search(r"\bfb\b", k))]
        ll = bai.get("len_lich") or {}
        da = [t for t in ("tiktok", "facebook") if str(ll.get(t, "")).startswith(("da_dang", "ok"))]
        if not muon:
            muon = [t for t in (bai.get("trang") or ["tiktok", "facebook"]) if t not in da]
        muon = [t for t in muon if t not in da]
        if not muon:
            return "Bài #%d đã đăng/hẹn giờ đủ trang rồi ạ." % so, None
        if "tiktok" in muon:
            ld = an_toan_tiktok.ly_do_khong_tiktok(bai)
            if ld:
                muon.remove("tiktok")
                if not muon:
                    return ("Dạ bài #%d em chưa đăng TikTok được: %s. Em giữ bài, không đăng để tránh TikTok phạt nặng hơn. "
                            "Khi hết hạn chế, Sếp nhắn \"đăng tiktok %d\" là em đăng." % (so, ld, so)), None
        if bai.get("nguon") != "sep":
            return ("Bài #%d là bài theo lịch, em chỉ hẹn giờ đúng lịch. Sếp muốn đổi giờ thì nhắn \"đổi lịch %d dd/mm hh:mm\"."
                    % (so, so)), None
        if bai.get("trang_thai") in ("dang_viet", "dang_len_lich", "dang_huy_lich"):
            return "Bài #%d đang có việc chạy, xong em báo Sếp rồi mình đăng tiếp ạ." % so, None
        ten = ", ".join({"tiktok": "TikTok", "facebook": "Facebook"}[t] for t in muon)
        if not xac_nhan:
            td = bai.get("tieu_de") or bai.get("chu_de")
            return ("Đăng NGAY bài #%d%s lên %s? Trang đã đăng rồi em không đăng lại."
                    % (so, (" (%s)" % td) if td else "", ten),
                    {"inline_keyboard": [[{"text": "🚀 Đúng, đăng ngay", "callback_data": "dangtrang:%d:%s" % (so, ",".join(muon))},
                                          {"text": "Thôi", "callback_data": "thoidangtrang:%d" % so}]]})
        trang = list(dict.fromkeys(list(bai.get("trang") or []) + muon))
        kho.doi_trang_thai(so, "da_duyet", "Sếp nhắn đăng thêm lên %s" % ten, trang=trang, cach_dang="ngay")
        claude_chay.them_viec_can_anh("dang_ngay", so)
        return "Dạ, em đang đăng bài #%d lên %s." % (so, ten), None

    def nhan_gio(self, chat_id, so, chu, msg_id):
        now = datetime.datetime.now()
        mm = re.search(r"(?:(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\s+)?(\d{1,2})[:h](\d{2})", chu)
        if not mm:
            m = self.gui(chat_id, "Em chưa hiểu giờ. Sếp trả lời lại, ví dụ \"20:30\" hoặc \"21/12 09:00\".", ep_tra_loi=True)
            self.cho_gio[m["message_id"]] = so
            return
        d, th, nam, h, p = mm.groups()
        ngay = datetime.date(int(nam or now.year), int(th), int(d)) if d else now.date()
        self.gui(chat_id, bai_sep.duyet(so, "lich", ngay.isoformat(), "%02d:%s" % (int(h), p)), tra_loi=msg_id)

    def lam_nut(self, cb):
        chat_id = cb["message"]["chat"]["id"]
        nguoi_id = cb["from"]["id"]
        self.api("answerCallbackQuery", callback_query_id=cb["id"])
        if not self.duoc_phep(chat_id, nguoi_id):
            return
        phan = cb["data"].split(":")
        viec, so = phan[0], int(phan[1])
        if viec == "duyet":
            if (kho.doc_bai(so) or {}).get("nguon") == "sep":
                return self.hoi_cach_dang(chat_id, so)
            self.gui(chat_id, duyet_bai(so))
        elif viec == "dangngay":
            self.gui(chat_id, "Đăng NGAY bài #%d lên TikTok và Facebook?" % so, nut={"inline_keyboard": [[
                {"text": "🚀 Đúng, đăng ngay", "callback_data": "dangngayok:%d" % so},
                {"text": "Thôi", "callback_data": "thoidang:%d" % so}]]})
        elif viec == "dangngayok":
            self.gui(chat_id, bai_sep.duyet(so, "ngay"))
        elif viec == "dangtrang" and len(phan) > 2:
            bai = kho.doc_bai(so)
            if bai:
                self.gui(chat_id, self.dang_them_trang(bai, phan[2].replace(",", " "), xac_nhan=True)[0])
        elif viec == "thoidangtrang":
            self.gui(chat_id, "Dạ, em giữ nguyên bài #%d." % so)
        elif viec == "thoidang":
            self.gui(chat_id, "Dạ, bài #%d vẫn chờ Sếp duyệt." % so)
        elif viec == "lenlich":
            self.hoi_gio(chat_id, so)
        elif viec == "hen" and len(phan) > 2 and re.match(r"^\d{12}$", phan[2]):
            t = phan[2]
            self.gui(chat_id, bai_sep.duyet(so, "lich", "%s-%s-%s" % (t[:4], t[4:6], t[6:8]), "%s:%s" % (t[8:10], t[10:12])))
        elif viec == "giokhac":
            m = self.gui(chat_id, "Bài #%d: Sếp trả lời tin này, ghi giờ đăng, ví dụ \"20:30\" (hôm nay) hoặc \"21/12 09:00\"." % so,
                         ep_tra_loi=True)
            self.cho_gio[m["message_id"]] = so
        elif viec == "sua":
            m = self.gui(chat_id, "Sửa bài #%d: Sếp trả lời tin này, ghi điều cần sửa." % so, ep_tra_loi=True)
            self.cho_sua[m["message_id"]] = so
            self.sua_gan_nhat = (chat_id, so, time.time())
        elif viec == "tuchoi":
            kho.doi_trang_thai(so, "tu_choi", "Sếp từ chối qua Telegram")
            self.gui(chat_id, "Đã từ chối bài #%d." % so)
        elif viec == "dung":
            self.gui(chat_id, claude_chay.dung(so))
        elif viec == "huylich":
            self.gui(chat_id, "Gỡ lịch hẹn bài #%d trên TikTok/Facebook?" % so, nut={"inline_keyboard": [[
                {"text": "🗑 Đúng, huỷ lịch", "callback_data": "huylichok:%d" % so},
                {"text": "Thôi", "callback_data": "thoi:%d" % so}]]})
        elif viec == "huylichok":
            claude_chay.dung(so)
            claude_chay.them_viec("huy_lich", so)
            self.gui(chat_id, "Dạ, em đang gỡ lịch hẹn bài #%d." % so)
        elif viec == "thoi":
            self.gui(chat_id, "Dạ, giữ nguyên lịch bài #%d." % so)
        elif viec == "dadang":
            kho.doi_trang_thai(so, "da_dang", "Sếp báo đã đăng")
            self.gui(chat_id, "Đã ghi nhận bài #%d đã đăng." % so)

    def vong_lap(self):
        while True:
            try:
                cap_nhat = self.api("getUpdates", offset=self.offset, timeout=50,
                                    allowed_updates=["message", "callback_query"])
                for u in cap_nhat:
                    self.offset = u["update_id"] + 1
                    _m = u.get("message") or (u.get("callback_query") or {}).get("message") or {}
                    kho.ghi_nhat_ky("telegram.log", "nhận tin: chat=%s (%s) từ=%s: %s" % (
                        (_m.get("chat") or {}).get("id"), (_m.get("chat") or {}).get("type"),
                        ((u.get("message") or u.get("callback_query") or {}).get("from") or {}).get("id"),
                        (_m.get("text") or "")[:60]))
                    try:
                        if "callback_query" in u:
                            self.lam_nut(u["callback_query"])
                            continue
                        m = u.get("message") or {}
                        la_video = m.get("video") or m.get("video_note") or str(
                            (m.get("document") or {}).get("mime_type", "")).startswith("video/")
                        if la_video and self.duoc_phep(m["chat"]["id"], (m.get("from") or {}).get("id")):
                            self.nhan_video(m)
                            continue
                        la_anh = m.get("photo") or str((m.get("document") or {}).get("mime_type", "")).startswith("image/")
                        if la_anh and self.duoc_phep(m["chat"]["id"], (m.get("from") or {}).get("id")):
                            self.nhan_anh(m)
                            continue
                        chu = m.get("text") or ""
                        if not chu:
                            continue
                        tra_loi = (m.get("reply_to_message") or {}).get("message_id")
                        cho_phep = self.duoc_phep(m["chat"]["id"], (m.get("from") or {}).get("id"))
                        if cho_phep and tra_loi in self.cho_gio:
                            self.nhan_gio(m["chat"]["id"], self.cho_gio.pop(tra_loi), chu, m["message_id"])
                            continue
                        k_tin = bo_dau(re.sub(r"@\w+", "", chu)).lstrip("/")
                        la_bai_them = k_tin.startswith("dang them") or k_tin.startswith("bai moi")
                        if cho_phep and tra_loi not in self.cho_sua and (la_bai_them or (
                                re.search(r"https?://", chu) and not re.match(r"^(sua|nhac|chu|them slide)\b", k_tin))):
                            noi_dung = re.sub(r"^\s*(@\w+\s*)?/?(đăng thêm|dang them|bài mới|bai moi)\s*:?", "", chu, flags=re.I).strip()
                            self.gom_bai(m["chat"]["id"], m["message_id"], chu=noi_dung)
                            continue
                        nhac_bot = ("@" + self.ten.lower()) in chu.lower() or chu.startswith("/") \
                            or m["chat"]["type"] == "private" or tra_loi in self.cho_sua
                        sg = self.sua_gan_nhat
                        if not nhac_bot and sg and sg[0] == m["chat"]["id"] and time.time() - sg[2] < 600 \
                                and self.duoc_phep(m["chat"]["id"], m["from"]["id"]):
                            # Sếp gõ thẳng nội dung sửa mà không bấm "trả lời": vẫn nhận
                            ma_hoi = [k for k, v in self.cho_sua.items() if v == sg[1]]
                            tra_loi = ma_hoi[-1] if ma_hoi else None
                            if tra_loi is None:
                                self.cho_sua[-1] = sg[1]
                                tra_loi = -1
                            nhac_bot = True
                        khong_tag = False
                        if not nhac_bot and cho_phep:
                            # 2/1: Sếp nhắn thường trong nhóm (không tag) vẫn trả lời, không im lặng
                            nhac_bot = khong_tag = True
                        if nhac_bot:
                            self.lam_lenh(m["chat"]["id"], m["from"]["id"], chu, m["message_id"], tra_loi, khong_tag)
                    except Exception as e:  # noqa: BLE001
                        kho.ghi_nhat_ky("telegram.log", "xử lý lỗi: %s" % e)
            except Exception as e:  # noqa: BLE001
                kho.ghi_nhat_ky("telegram.log", "getUpdates lỗi: %s" % e)
                time.sleep(10)

    def khoi_dong(self):
        toi = self.api("getMe")
        self.ten = toi.get("username", "")
        kho.ghi_nhat_ky("telegram.log", "Kết nối @%s, nhóm cho phép: %s" % (self.ten, self.ch.get("nhom_cho_phep")))
        try:
            self.api("setMyCommands", commands=[
                {"command": "homnay", "description": "Hôm nay đăng gì"},
                {"command": "lich", "description": "Lịch tuần này"},
                {"command": "choduyet", "description": "Bài chờ duyệt"},
                {"command": "lichtuan", "description": "Lập lịch tuần sau"},
                {"command": "trogiup", "description": "Hướng dẫn"},
                {"command": "id", "description": "Lấy mã nhóm để cấu hình"},
            ])
        except Exception:  # noqa: BLE001
            pass
        threading.Thread(target=self.vong_lap, daemon=True, name="telegram").start()
        return self.ten


BOT = None


def duyet_bai(so):
    bai = kho.doi_trang_thai(so, "da_duyet", "Sếp duyệt")
    if bai is None:
        return "Không có bài #%d." % so
    if not bai.get("slides"):
        return "✅ Đã duyệt bài #%d, nhưng bài chưa có slide nào nên em chưa hẹn giờ được." % so
    thieu_anh = any(not sl.get("anh") for sl in bai.get("slides", []))
    if thieu_anh:
        threading.Thread(target=_tao_anh_roi_len_lich, args=(so,), daemon=True).start()
        return "✅ Đã duyệt bài #%d. Bài chưa có ảnh slide, em tạo ảnh trước rồi hẹn giờ %s %s." % (
            so, bai.get("ngay"), bai.get("gio"))
    if kho.cau_hinh().get("tu_dong_len_lich", True):
        claude_chay.them_viec("len_lich", so)
        return "✅ Đã duyệt bài #%d. Em đang đưa lên lịch hẹn giờ %s %s." % (so, bai.get("ngay"), bai.get("gio"))
    return "✅ Đã duyệt bài #%d." % so


def khoi_dong():
    global BOT
    ch = kho.cau_hinh().get("telegram", {})
    if not ch.get("bat") or not ch.get("token") or "DAN_TOKEN" in ch.get("token", ""):
        return None
    BOT = BotNaDaily()
    return BOT.khoi_dong()


def doi_lai_cho_duyet(bai):
    """Sửa bài đã duyệt thì phải duyệt lại (giống khi sửa trên ứng dụng)."""
    if bai.get("trang_thai") in ("da_duyet", "da_len_lich", "loi"):
        bai["trang_thai"] = "cho_duyet"


def _tao_anh_roi_len_lich(so):
    ok, kq = ve_anh.tao_anh(so)
    if not ok:
        kho.doi_trang_thai(so, "loi", "Tạo ảnh lỗi: %s" % kq)
        if BOT:
            BOT.thong_bao("⚠️ Bài #%d: %s" % (so, kq))
        return
    if kho.cau_hinh().get("tu_dong_len_lich", True):
        claude_chay.them_viec("len_lich", so)
        if BOT:
            BOT.thong_bao("🖼 Đã tạo %d ảnh cho bài #%d, em đang hẹn giờ." % (kq, so))
