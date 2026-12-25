"""Trang Tổng quan kênh (Sếp duyệt 25/12/2026).

Số liệu lấy từ:
- `danh_gia` của từng bài (tự đánh giá sau 24 giờ, lúc 13h).
- `so_lieu_moi` của từng bài: số mới nhất, Nhã Vy đọc lại mỗi ngày cho các bài 7 ngày gần nhất.
- `du-lieu/kenh.json`: số người theo dõi TikTok/Facebook mỗi ngày.
Chỉ đọc trên TikTok Studio và Facebook, không bấm gì.
"""
import datetime
import json
import os

import kho

DUONG_KENH = os.path.join(kho.DU_LIEU, "kenh.json")
DUONG_MOI = os.path.join(kho.DU_LIEU, "so-lieu-kenh-moi.json")


def doc_kenh():
    try:
        with open(DUONG_KENH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def ghi_kenh(d):
    tam = DUONG_KENH + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, DUONG_KENH)


def _so(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return x
    if isinstance(x, str):
        s = x.strip().replace(",", ".").upper()
        try:
            if s.endswith("K"):
                return float(s[:-1]) * 1000
            if s.endswith("M"):
                return float(s[:-1]) * 1000000
            phan = s.split(".")
            if len(phan) > 1 and all(len(x) == 3 for x in phan[1:]):  # 1.234 = một nghìn hai trăm
                return float(s.replace(".", ""))
            return float(s)
        except ValueError:
            return None
    return None


def nhap_so_lieu_moi():
    """Gộp file Nhã Vy vừa ghi (so-lieu-kenh-moi.json) vào kenh.json và các file bài. Trả về số bài cập nhật."""
    try:
        with open(DUONG_MOI, encoding="utf-8") as f:
            moi = json.load(f)
    except (OSError, ValueError):
        return None
    luc = moi.get("luc") or kho.bay_gio()
    kenh = doc_kenh()
    ngay = luc[:10]
    nguoi_theo_doi = kenh.setdefault("nguoi_theo_doi", [])
    dong = {"ngay": ngay, "tiktok": _so(moi.get("tiktok_follower")), "facebook": _so(moi.get("facebook_follower"))}
    nguoi_theo_doi[:] = [x for x in nguoi_theo_doi if x.get("ngay") != ngay] + [dong]
    nguoi_theo_doi.sort(key=lambda x: x.get("ngay", ""))
    kenh["cap_nhat_luc"] = luc
    ghi_kenh(kenh)
    dem = 0
    for so, sl in (moi.get("bai") or {}).items():
        try:
            bai = kho.doc_bai(int(so))
        except (TypeError, ValueError):
            continue
        if not bai or not isinstance(sl, dict):
            continue
        sl = dict(sl)
        sl["luc"] = luc
        bai["so_lieu_moi"] = sl
        lk = bai.get("link_dang") if isinstance(bai.get("link_dang"), dict) else {}
        for k in ("tiktok", "facebook"):
            link = (sl.get(k) or {}).get("link") if isinstance(sl.get(k), dict) else None
            if link and not lk.get(k):
                lk[k] = link
        if lk:
            bai["link_dang"] = lk
        kho.luu_bai(bai, "Cập nhật số liệu mới nhất")
        dem += 1
    os.replace(DUONG_MOI, DUONG_MOI + ".da-nhap")
    return dem


def _luc_dang(bai):
    try:
        return datetime.datetime.strptime("%s %s" % (bai.get("ngay"), bai.get("gio")), "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return None


def _chi_so(bai):
    """Số liệu tốt nhất có của bài: số mới nhất, không có thì số lúc đánh giá 24 giờ."""
    dg = bai.get("danh_gia") or {}
    moi = bai.get("so_lieu_moi") or {}
    tt = moi.get("tiktok") if isinstance(moi.get("tiktok"), dict) else dg.get("tiktok")
    fb = moi.get("facebook") if isinstance(moi.get("facebook"), dict) else dg.get("facebook")
    tt = tt if isinstance(tt, dict) else {}
    fb = fb if isinstance(fb, dict) else {}

    def cong(d, ks):
        v = [_so(d.get(k)) for k in ks]
        v = [x for x in v if x is not None]
        return sum(v) if v else None
    lk = bai.get("link_dang") if isinstance(bai.get("link_dang"), dict) else {}
    return {
        "xem": _so(tt.get("xem")),
        "tt_tiktok": cong(tt, ("thich", "binh_luan", "chia_se", "luu")),
        "tt_facebook": cong(fb, ("cam_xuc", "binh_luan", "chia_se")),
        "binh_luan": cong({"a": tt.get("binh_luan"), "b": fb.get("binh_luan")}, ("a", "b")),
        "link_tiktok": tt.get("link") or lk.get("tiktok"),
        "link_facebook": fb.get("link") or lk.get("facebook"),
        "co_so": bool(tt or fb),
    }


def _anh_dai_dien(bai):
    for s in bai.get("slides") or []:
        if s.get("anh") or s.get("anh_nen"):
            return s.get("anh") or s.get("anh_nen")
    kh = bai.get("khung_hinh") or []
    return kh[0] if kh else None


def _tb(ds, k):
    v = [x[k] for x in ds if x.get(k) is not None]
    return round(sum(v) / len(v)) if v else None


def tinh(so_ngay=7):
    so_ngay = 30 if int(so_ngay or 7) >= 30 else 7
    now = datetime.datetime.now()
    dau = now - datetime.timedelta(days=so_ngay)
    dau_truoc = dau - datetime.timedelta(days=so_ngay)
    ky_nay, ky_truoc = [], []
    for bai in kho.ds_bai():
        if bai.get("trang_thai") != "da_dang" and not bai.get("danh_gia"):
            continue
        luc = _luc_dang(bai)
        if not luc or luc > now:
            continue
        cs = _chi_so(bai)
        dong = {
            "so": bai["so"], "ngay": bai.get("ngay"), "gio": bai.get("gio"),
            "tieu_de": bai.get("tieu_de") or bai.get("chu_de") or "",
            "loai": "CS" if bai.get("loai") == "CS" else "KM",
            "khung": bai.get("khung"), "nguon": "sep" if bai.get("nguon") == "sep" else "lich",
            "anh": _anh_dai_dien(bai), "video": bool(bai.get("video")),
            "xep_loai": (bai.get("danh_gia") or {}).get("xep_loai"),
            "can_chinh": (bai.get("danh_gia") or {}).get("can_chinh") or [],
            "goi_y": (bai.get("danh_gia") or {}).get("goi_y_bai_sau") or [],
            "so_luc": ((bai.get("so_lieu_moi") or {}).get("luc") or (bai.get("danh_gia") or {}).get("luc")),
        }
        dong.update(cs)
        if luc >= dau:
            ky_nay.append(dong)
        elif luc >= dau_truoc:
            ky_truoc.append(dong)
    ky_nay.sort(key=lambda x: (x["ngay"] or "", x["gio"] or ""))

    def tong(ds, k):
        v = [x[k] for x in ds if x.get(k) is not None]
        return sum(v) if v else None

    so_tong = {}
    for k in ("xem", "tt_tiktok", "tt_facebook"):
        so_tong[k] = {"nay": tong(ky_nay, k), "truoc": tong(ky_truoc, k)}
    so_tong["so_bai"] = {"nay": len(ky_nay), "truoc": len(ky_truoc)}

    kenh = doc_kenh()
    ntd = kenh.get("nguoi_theo_doi") or []
    theo_doi = {}
    for k in ("tiktok", "facebook"):
        co = [x for x in ntd if x.get(k) is not None]
        cuoi = co[-1] if co else None
        moc = [x for x in co if x.get("ngay", "") <= dau.strftime("%Y-%m-%d")]
        goc = moc[-1] if moc else (co[0] if co else None)
        theo_doi[k] = {"nay": cuoi[k] if cuoi else None, "ngay": cuoi.get("ngay") if cuoi else None,
                       "tang": (cuoi[k] - goc[k]) if cuoi and goc and goc is not cuoi else None}

    co_so = [x for x in ky_nay if x["co_so"]]
    top = sorted(co_so, key=lambda x: ((x["xem"] or 0), (x["tt_tiktok"] or 0) + (x["tt_facebook"] or 0)), reverse=True)[:5]

    def nhom(ten, loc):
        ds = [x for x in co_so if loc(x)]
        return {"ten": ten, "so_bai": len(ds), "xem_tb": _tb(ds, "xem"), "tt_fb_tb": _tb(ds, "tt_facebook")}
    so_sanh = [
        [nhom("Khuyến mãi", lambda x: x["loai"] == "KM"), nhom("Chia sẻ", lambda x: x["loai"] == "CS")],
        [nhom("Khung sáng", lambda x: x["khung"] == "sang"), nhom("Khung chiều", lambda x: x["khung"] == "chieu")],
        [nhom("Bài theo lịch", lambda x: x["nguon"] == "lich"), nhom("Bài Sếp gửi", lambda x: x["nguon"] == "sep")],
    ]
    yeu = [x for x in ky_nay if (x.get("xep_loai") or "").lower().startswith("y")]
    return {
        "so_ngay": so_ngay, "tu": dau.strftime("%Y-%m-%d"), "den": now.strftime("%Y-%m-%d"),
        "cap_nhat_luc": kenh.get("cap_nhat_luc"), "tong": so_tong, "theo_doi": theo_doi,
        "bai": ky_nay, "top": top, "so_sanh": so_sanh, "yeu": yeu,
        "chua_co_so": len(ky_nay) - len(co_so),
    }
