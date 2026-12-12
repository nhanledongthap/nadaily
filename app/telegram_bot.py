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

import claude_chay
import kho

HUONG_DAN = """Na Daily nghe lệnh ạ. Sếp tag @{ten} rồi gõ:
• hôm nay đăng gì : viết bài cho khung giờ tới
• lịch : xem lịch tuần này
• chờ duyệt : các bài đang chờ Sếp duyệt
• bài 12 : xem chi tiết bài số 12
• duyệt 12 : duyệt bài 12 (em tự hẹn giờ đăng)
• sửa 12 đổi câu mở đầu vui hơn : em viết lại theo ý Sếp
• từ chối 12
• đã đăng 12 : đánh dấu đã đăng
• lịch tuần sau : em lập lịch 14 bài tuần tới
• id : xem mã nhóm / mã người dùng (để cấu hình)"""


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
        return self.api("sendMessage", **tham)

    def thong_bao(self, chu, nut=None):
        for chat_id in self.ch.get("nhom_cho_phep", []):
            try:
                self.gui(chat_id, chu, nut)
            except Exception as e:  # noqa: BLE001
                kho.ghi_nhat_ky("telegram.log", "gửi lỗi: %s" % e)

    # ---------- hiển thị ----------
    @staticmethod
    def nut_bai(bai):
        so = bai["so"]
        hang = []
        if bai.get("trang_thai") in ("cho_duyet", "loi", "nhap"):
            hang.append([{"text": "✅ Duyệt", "callback_data": "duyet:%d" % so},
                         {"text": "✏️ Sửa", "callback_data": "sua:%d" % so},
                         {"text": "❌ Từ chối", "callback_data": "tuchoi:%d" % so}])
        if bai.get("trang_thai") in ("da_len_lich", "da_duyet"):
            hang.append([{"text": "📢 Đã đăng", "callback_data": "dadang:%d" % so}])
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
        canh_bao = [k for k in bai.get("kiem_chung", []) if "✅" not in str(k.get("trang_thai", ""))]
        if canh_bao:
            dong.append("\n⚠️ Cần Sếp xác nhận:")
            for k in canh_bao:
                dong.append("  • %s (%s)" % (k.get("thong_tin", ""), k.get("trang_thai", "")))
        return "\n".join(dong)

    def gui_bai(self, chat_id, bai):
        anh = [s.get("anh") for s in bai.get("slides", []) if s.get("anh")]
        if anh and os.path.exists(os.path.join(kho.GOC, anh[0])):
            try:
                self.gui_anh(chat_id, os.path.join(kho.GOC, anh[0]), "Slide 1 bài #%d" % bai["so"])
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
                if "%s %s" % (ngay, gio.get(khung, "06:00")) > bay_gio:
                    return kho.tao_bai(ngay, khung)
        return None

    def lam_lenh(self, chat_id, nguoi_id, chu, msg_id, tra_loi_cho=None):
        goc = chu
        chu = re.sub(r"@\w+", "", chu).strip()
        k = bo_dau(chu).lstrip("/")
        so = re.search(r"\d+", k)
        so = int(so.group()) if so else None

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
            return self.gui(chat_id, "Em chưa hiểu lệnh. " + HUONG_DAN.format(ten=self.ten))
        bai = kho.doc_bai(so)
        if bai is None:
            return self.gui(chat_id, "Không có bài #%d." % so)
        if k.startswith("bai"):
            return self.gui_bai(chat_id, bai)
        if k.startswith("duyet"):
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
        if k.startswith("tu choi") or k.startswith("tuchoi"):
            kho.doi_trang_thai(so, "tu_choi", "Sếp từ chối qua Telegram")
            return self.gui(chat_id, "Đã từ chối bài #%d." % so, tra_loi=msg_id)
        if k.startswith("da dang") or k.startswith("dadang"):
            kho.doi_trang_thai(so, "da_dang", "Sếp báo đã đăng")
            return self.gui(chat_id, "Đã ghi nhận bài #%d đã đăng." % so, tra_loi=msg_id)
        return self.gui(chat_id, "Em chưa hiểu lệnh. " + HUONG_DAN.format(ten=self.ten))

    def lam_nut(self, cb):
        chat_id = cb["message"]["chat"]["id"]
        nguoi_id = cb["from"]["id"]
        self.api("answerCallbackQuery", callback_query_id=cb["id"])
        if not self.duoc_phep(chat_id, nguoi_id):
            return
        viec, so = cb["data"].split(":")
        so = int(so)
        if viec == "duyet":
            self.gui(chat_id, duyet_bai(so))
        elif viec == "sua":
            m = self.gui(chat_id, "Sửa bài #%d: Sếp trả lời tin này, ghi điều cần sửa." % so, ep_tra_loi=True)
            self.cho_sua[m["message_id"]] = so
            self.sua_gan_nhat = (chat_id, so, time.time())
        elif viec == "tuchoi":
            kho.doi_trang_thai(so, "tu_choi", "Sếp từ chối qua Telegram")
            self.gui(chat_id, "Đã từ chối bài #%d." % so)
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
                        chu = m.get("text") or ""
                        if not chu:
                            continue
                        tra_loi = (m.get("reply_to_message") or {}).get("message_id")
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
                        if nhac_bot:
                            self.lam_lenh(m["chat"]["id"], m["from"]["id"], chu, m["message_id"], tra_loi)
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
    thieu_anh = not bai.get("slides") or any(not sl.get("anh") for sl in bai.get("slides", []))
    if thieu_anh:
        return ("✅ Đã duyệt bài #%d. Bài chưa có đủ ảnh slide nên em chưa hẹn giờ được: Sếp mở ứng dụng, "
                "bấm \"Tạo ảnh slide\" rồi bấm \"Lên lịch lại\"." % so)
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
