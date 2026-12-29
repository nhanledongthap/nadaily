"""Bài Sếp gửi thêm (Sếp chốt 20/12/2026).

Sếp gửi link / ảnh / nội dung (Telegram hoặc ô "Gửi bài mới" trên web) → Nhã Vy viết thành bài slide → gửi Sếp duyệt.
Khi duyệt, Sếp chọn "Đăng ngay" hoặc "Lên lịch" (giờ Sếp chọn). Bài theo lịch vẫn làm như cũ; 1 ngày có thể 3–4 bài.
"""
import datetime
import os
import re
import time

import claude_chay
import kho

# Giờ gợi ý cho bài thêm (tránh trùng 5h30/14h của bài theo lịch)
GIO_GOI_Y = ["11:00", "17:00", "20:00"]


def tao_bai(noi_dung, ds_anh=(), nguoi_gui="Sếp", ds_video=(), cho_video=False, tu_quay=False):
    """ds_anh / ds_video: [(bytes, duoi)]. Tạo bài nguon=sep, gắn ảnh làm nền slide, giao Claude viết.
    Có video (21/12): bài đăng nguyên video (chỉ lấy clip đầu tiên).
    cho_video=True: web sẽ gửi file video sau (file lớn), chưa giao viết; gọi bat_dau_viet khi xong."""
    now = datetime.datetime.now()
    bai = kho.bai_trong(now.strftime("%Y-%m-%d"), "them")
    bai["ngay"], bai["gio"] = goi_y_gio()[0]
    bai["nguon"] = "sep"
    bai["loai"] = "KM"
    bai["chu_de"] = "Bài Sếp gửi thêm"
    bai["noi_dung_sep"] = (noi_dung or "").strip()
    bai["links_sep"] = re.findall(r"https?://\S+", noi_dung or "")
    # Clip Sếp tự quay mới được đăng TikTok (Sếp chốt 29/12): Sếp ghi "tự quay" khi gửi
    bai["tu_quay"] = bool(tu_quay) or bool(re.search(r"t[ựu]\s*quay", noi_dung or "", re.I))
    bai = kho.luu_bai(bai, "%s gửi bài thêm" % nguoi_gui)
    so = bai["so"]
    if ds_anh:
        thu_muc = os.path.join(kho.THU_MUC_ANH, str(so))
        os.makedirs(thu_muc, exist_ok=True)
        for i, (du_lieu, duoi) in enumerate(ds_anh, 1):
            ten = "sep-%d-%d.%s" % (i, int(time.time() * 1000), re.sub(r"[^a-z0-9]", "", (duoi or "").lower()) or "jpg")
            with open(os.path.join(thu_muc, ten), "wb") as f:
                f.write(du_lieu)
            bai["slides"].append({"chu": "", "goi_y_anh": "Ảnh Sếp gửi", "anh_nen": "du-lieu/anh/%d/%s" % (so, ten)})
        kho.luu_bai(bai, "Gắn %d ảnh Sếp gửi" % len(ds_anh))
    if ds_video:
        import video
        du_lieu, duoi = ds_video[0]
        video.luu_video(so, du_lieu, duoi)
    if not cho_video:
        claude_chay.them_viec("viet", so)
    return kho.doc_bai(so)


def bat_dau_viet(so):
    bai = kho.doc_bai(so)
    if bai and bai.get("nguon") == "sep" and bai.get("trang_thai") in ("nhap", None, ""):
        claude_chay.them_viec("viet", so)


def goi_y_gio(so_luong=3):
    """Các mốc (ngày, giờ) sắp tới trong GIO_GOI_Y, cách hiện tại ít nhất 30 phút."""
    now = datetime.datetime.now() + datetime.timedelta(minutes=30)
    kq = []
    for cong in range(0, 3):
        ngay = (now + datetime.timedelta(days=cong)).date()
        for g in GIO_GOI_Y:
            luc = datetime.datetime.combine(ngay, datetime.time(*map(int, g.split(":"))))
            if luc >= now:
                kq.append((ngay.isoformat(), g))
    return kq[:so_luong]


def duyet(so, cach, ngay=None, gio=None):
    """cach: 'ngay' (đăng ngay) | 'lich' (hẹn giờ ngay/gio). Trả lời 1 câu cho Sếp."""
    bai = kho.doc_bai(so)
    if bai is None:
        return "Không có bài #%d." % so
    if not bai.get("slides") and not bai.get("video"):
        return "Bài #%d chưa có slide hay video nào." % so
    if bai.get("trang_thai") in ("da_duyet", "dang_len_lich", "da_len_lich", "da_dang"):
        return "Bài #%d đã duyệt rồi ạ (%s), em không làm lại để tránh đăng 2 lần." % (
            so, kho.TRANG_THAI.get(bai.get("trang_thai"), bai.get("trang_thai")))
    if cach == "lich":
        if not (ngay and re.match(r"^\d{4}-\d{2}-\d{2}$", ngay) and gio and re.match(r"^\d{2}:\d{2}$", gio)):
            return "Giờ hẹn chưa đúng ạ."
        luc = datetime.datetime.strptime("%s %s" % (ngay, gio), "%Y-%m-%d %H:%M")
        if luc < datetime.datetime.now() + datetime.timedelta(minutes=20):
            return "Giờ hẹn phải sau bây giờ ít nhất 20 phút (TikTok/Facebook không cho hẹn sát giờ)."
        kho.doi_trang_thai(so, "da_duyet", "Sếp duyệt, hẹn giờ %s %s" % (ngay, gio), ngay=ngay, gio=gio, cach_dang="lich")
        claude_chay.them_viec_can_anh("len_lich", so)
        return "✅ Đã duyệt bài #%d. Em đang hẹn giờ đăng %s %s." % (so, ngay, gio)
    now = datetime.datetime.now()
    kho.doi_trang_thai(so, "da_duyet", "Sếp duyệt, chọn ĐĂNG NGAY", ngay=now.strftime("%Y-%m-%d"),
                       gio=now.strftime("%H:%M"), cach_dang="ngay")
    claude_chay.them_viec_can_anh("dang_ngay", so)
    return "✅ Đã duyệt bài #%d. Em đang đăng ngay lên TikTok/Facebook." % so
