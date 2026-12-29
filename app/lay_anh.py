"""Tải ảnh có sẵn trong bài khuyến mãi của Bách Hoá Xanh (website / fanpage) về làm ảnh nền slide.

Sếp chốt 20/12/2026: bài tham khảo có ảnh thì lấy ảnh đó làm bài đăng; không có ảnh thì tự tạo ảnh theo nội dung.
Claude ghi link ảnh vào slides[i].anh_url khi viết bài, ở đây tải về và đặt anh_nen.
"""
import os
import time
import urllib.parse
import urllib.request

import kho

# Chỉ tải ảnh từ máy chủ ảnh của BHX / MWG và Facebook (fanpage BHX)
MAY_CHU_CHO_PHEP = ("bachhoaxanh.com", "tgdd.vn", "thegioididong.com", "fbcdn.net")
DUOI = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
TOI_DA = 15 * 1024 * 1024


def _hop_le(url):
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return False
    ten = (u.hostname or "").lower()
    return u.scheme == "https" and any(ten == m or ten.endswith("." + m) for m in MAY_CHU_CHO_PHEP)


def _tai(url, thu_muc, ten_goc):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh) NaDaily", "Referer": "https://www.bachhoaxanh.com/"})
    with urllib.request.urlopen(req, timeout=30) as r:
        loai = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if loai not in DUOI:
            raise ValueError("không phải ảnh (%s)" % loai)
        du_lieu = r.read(TOI_DA + 1)
    if len(du_lieu) > TOI_DA:
        raise ValueError("ảnh quá lớn")
    os.makedirs(thu_muc, exist_ok=True)
    ten = "%s.%s" % (ten_goc, DUOI[loai])
    with open(os.path.join(thu_muc, ten), "wb") as f:
        f.write(du_lieu)
    return ten


def tai_anh_bai(so):
    """Tải anh_url của các slide chưa có anh_nen. Trả về (số ảnh tải được, danh sách lỗi)."""
    bai = kho.doc_bai(so)
    if not bai:
        return 0, ["không thấy bài"]
    thu_muc = os.path.join(kho.THU_MUC_ANH, str(so))
    duoc, loi, doi = 0, [], False
    for i, sl in enumerate(bai.get("slides") or []):
        url = (sl.get("anh_url") or "").strip()
        # Ảnh qua máy chủ thu nhỏ của BHX (img.bhxwork.vn/.../https://cdnv2.tgdd.vn/...): lấy link ảnh gốc bên trong (29/12)
        if "bhxwork.vn/" in url and "https://" in url[8:]:
            url = url[url.index("https://", 8):]
        nen = sl.get("anh_nen") or ""
        # Không đè ảnh Sếp tự tải lên; ảnh tự lấy trước đó (nguon-*) thì được thay khi link đổi
        if not url or sl.get("anh_url_da_tai") == url or (nen and not os.path.basename(nen).startswith("nguon-")):
            continue
        if not _hop_le(url):
            loi.append("slide %d: link ảnh không thuộc BHX/fanpage" % (i + 1))
            sl["anh_url_da_tai"] = url
            doi = True
            continue
        try:
            ten = _tai(url, thu_muc, "nguon-%d-%d" % (i + 1, int(time.time())))
        except Exception as e:  # noqa: BLE001
            loi.append("slide %d: %s" % (i + 1, e))
            continue
        sl["anh_nen"] = "du-lieu/anh/%d/%s" % (so, ten)
        sl["anh_url_da_tai"] = url
        sl.pop("anh", None)
        duoc += 1
        doi = True
    if doi:
        kho.luu_bai(bai, "Lấy %d ảnh có sẵn từ bài BHX tham khảo" % duoc + (" (lỗi: %s)" % "; ".join(loi) if loi else ""))
    return duoc, loi
