"""Tạo ảnh slide không cần mở trình duyệt: chạy Chrome ẩn (headless) mở trang /static/ve-anh.html.

Trang đó dùng đúng code vẽ của nút "Tạo ảnh slide" (static/ve-slide.js), tải ảnh lên ứng dụng.
Sau khi Chrome xong, file bài được gắn đường dẫn ảnh. Không đổi trạng thái bài.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import kho

_khoa = threading.Lock()


def _chrome():
    ch = kho.cau_hinh()
    for p in (ch.get("chrome_duong_dan"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              shutil.which("google-chrome"), shutil.which("chromium"), "/opt/pw-browsers/chromium/chrome-linux/chrome"):
        if p and os.path.exists(p):
            return p
    return None


def _cong():
    return int(os.environ.get("NA_DAILY_CONG", kho.cau_hinh().get("cong", 3000)))


def tao_anh(so, gioi_han_giay=120):
    """Trả về (True, số ảnh) hoặc (False, lý do)."""
    bai = kho.doc_bai(so)
    if bai is None:
        return False, "Không có bài #%d." % so
    if not bai.get("slides"):
        return False, "Bài #%d chưa có slide nào." % so
    chrome = _chrome()
    if not chrome:
        return False, "Không tìm thấy Google Chrome trên máy."
    with _khoa:
        bat_dau = time.time() - 1
        ho_so_tam = tempfile.mkdtemp(prefix="nadaily-ve-")
        lenh = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                "--user-data-dir=" + ho_so_tam, "--virtual-time-budget=90000", "--dump-dom",
                "http://localhost:%d/static/ve-anh.html?so=%d" % (_cong(), so)]
        if sys.platform != "darwin":
            lenh.insert(1, "--no-sandbox")
        try:
            kq = subprocess.run(lenh, capture_output=True, text=True, timeout=gioi_han_giay)
            dom = kq.stdout or ""
        except subprocess.TimeoutExpired:
            dom = ""
        finally:
            shutil.rmtree(ho_so_tam, ignore_errors=True)
        loi = re.search(r"LOI:([^<]*)", dom)
        if loi:
            return False, "Vẽ ảnh lỗi: " + loi.group(1).strip()
        bai = kho.doc_bai(so)
        thu_muc = os.path.join(kho.THU_MUC_ANH, str(so))
        anh_moi = []
        for i in range(len(bai["slides"])):
            f = os.path.join(thu_muc, "slide-%d.png" % (i + 1))
            if not (os.path.exists(f) and os.path.getmtime(f) >= bat_dau):
                return False, "Chrome chưa vẽ xong slide %d (thử lại giúp em)." % (i + 1)
            anh_moi.append("du-lieu/anh/%d/slide-%d.png" % (so, i + 1))
        for s, a in zip(bai["slides"], anh_moi):
            s["anh"] = a
        kho.luu_bai(bai, "Tạo %d ảnh slide (qua Telegram)" % len(anh_moi))
        return True, len(anh_moi)
