"""Quy tắc an toàn TikTok (Sếp duyệt 29/12/2026, sau khi TikTok xoá bài #54 có ảnh bia và cấm đăng 7 ngày).

1. Bài có rượu bia, thuốc lá, sữa công thức cho trẻ dưới 2 tuổi: KHÔNG đăng TikTok, chỉ Facebook.
   Ảnh quảng cáo bia thì bỏ hẳn ở cả hai trang (bước viết bài lo việc này).
2. Clip của trang khác (tải từ link, hoặc Sếp đính kèm mà không ghi "tự quay"): không đăng TikTok, chỉ Facebook.
3. TikTok bị cấm tới `tiktok_cam_den`; sau đó tới `tiktok_1_bai_ngay_den` chỉ 1 bài TikTok mỗi ngày.
"""
import datetime
import re
import unicodedata

import kho

# Từ khoá (đã bỏ dấu, chữ thường). Ghép theo ranh giới từ để tránh bắt nhầm.
TU_CAM = [
    r"beer", r"heineken", r"tiger", r"budweiser", r"larue", r"sapporo", r"strongbow", r"bia sai gon",
    r"sai gon special", r"sai gon lager", r"333", r"halida", r"huda", r"carlsberg", r"san miguel", r"hanoi beer",
    r"ruou", r"vodka", r"whisky", r"soju", r"cocktail", r"thuoc la", r"vape", r"thuoc la dien tu",
    r"sua cong thuc", r"sua bot (cho )?tre (so sinh|em|nho)", r"sua cho tre (so sinh|duoi)",
    r"0\s*-\s*6 thang", r"6\s*-\s*12 thang", r"duoi 24 thang", r"tre so sinh",
]
_MAU = re.compile(r"(?<![a-z0-9])(" + "|".join(TU_CAM) + r")(?![a-z0-9])")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower()


def chu_goc(bai):
    phan = [bai.get(k) or "" for k in ("tieu_de", "chu_de", "caption_tiktok", "caption_facebook", "noi_dung_sep", "loi_thoai")]
    for s in bai.get("slides") or []:
        phan += [s.get("chu") or "", s.get("goi_y_anh") or ""]
    return "\n".join(phan).lower()


def chu_cua_bai(bai):
    phan = [bai.get(k) or "" for k in ("tieu_de", "chu_de", "caption_tiktok", "caption_facebook", "noi_dung_sep", "loi_thoai")]
    for s in bai.get("slides") or []:
        phan += [s.get("chu") or "", s.get("goi_y_anh") or ""]
    for l in bai.get("links") or []:
        if isinstance(l, dict):
            phan.append(l.get("san_pham") or "")
    return bo_dau("\n".join(phan))


def tu_bi_cam(bai):
    """Các từ bị cấm tìm thấy trong chữ của bài."""
    tu = set(m.group(1) for m in _MAU.finditer(chu_cua_bai(bai)))
    # "bia" phải đúng chữ không dấu (tránh nhầm "bìa", "bịa")
    if re.search(r"(?<![^\W\d_])bia(?![^\W\d_])", chu_goc(bai)):
        tu.add("bia")
    return sorted(tu)


def gio_dep(s):
    """'2027-01-05 15:00' -> '15h00 ngày 05/01'."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?", s or "")
    if not m:
        return s
    ngay = "ngày %s/%s" % (m.group(3), m.group(2))
    return ("%sh%s %s" % (m.group(4), m.group(5), ngay)) if m.group(4) else ngay


def ly_do_khong_tiktok(bai, now=None):
    """Trả về lý do (chuỗi) nếu bài này KHÔNG được đăng TikTok, None nếu được."""
    now = now or datetime.datetime.now()
    ch = kho.cau_hinh()
    if "tiktok" in [t.lower() for t in (ch.get("trang_tam_dung") or [])]:
        return "Sếp tạm dừng TikTok"
    cam_den = (ch.get("tiktok_cam_den") or "").strip()
    if cam_den and now.strftime("%Y-%m-%d %H:%M") < cam_den:
        return "TikTok đang cấm đăng tới %s" % gio_dep(cam_den)
    if bai.get("chi_facebook"):
        return "Bài chỉ đăng Facebook: %s" % (bai.get("ly_do_chi_facebook") or "nội dung TikTok hạn chế")
    tu = tu_bi_cam(bai)
    if tu:
        return "Có nội dung TikTok hạn chế (%s)" % ", ".join(tu)
    if bai.get("video") and not bai.get("tu_quay"):
        return "Clip không phải Sếp tự quay (TikTok coi là nội dung không nguyên bản)"
    den = (ch.get("tiktok_1_bai_ngay_den") or "").strip()
    if den and (bai.get("ngay") or "") <= den:
        for b in kho.ds_bai():
            if b.get("so") == bai.get("so") or b.get("ngay") != bai.get("ngay"):
                continue
            ll = b.get("len_lich") or {}
            if str(ll.get("tiktok", "")).startswith(("ok", "da_dang")) or (
                    b.get("trang_thai") == "da_dang" and "tiktok" in (b.get("link_dang") or {})):
                return "Tuần đầu mở lại TikTok chỉ 1 bài/ngày, ngày %s đã có bài #%d" % (bai.get("ngay"), b["so"])
    return None


def trang_duoc_dang(bai):
    """(danh sách trang được đăng, {trang: lý do bỏ})."""
    bo = {}
    ld = ly_do_khong_tiktok(bai)
    if ld:
        bo["tiktok"] = ld
    return [t for t in bai.get("trang", []) if t.lower() not in bo], bo
