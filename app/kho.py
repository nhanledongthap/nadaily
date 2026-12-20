"""Kho dữ liệu Na Daily: đọc/ghi bài đăng, trang, cấu hình (file JSON trong du-lieu/)."""
import datetime
import json
import os
import threading

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DU_LIEU = os.path.join(GOC, "du-lieu")
THU_MUC_BAI = os.path.join(DU_LIEU, "bai")
THU_MUC_ANH = os.path.join(DU_LIEU, "anh")
NHAT_KY = os.path.join(DU_LIEU, "nhat-ky")
_khoa = threading.RLock()

TRANG_THAI = {
    "nhap": "Nháp",
    "dang_viet": "Đang viết",
    "cho_duyet": "Chờ duyệt",
    "da_duyet": "Đã duyệt",
    "dang_len_lich": "Đang lên lịch",
    "dang_huy_lich": "Đang huỷ lịch",
    "da_len_lich": "Đã hẹn giờ",
    "da_dang": "Đã đăng",
    "tu_choi": "Từ chối",
    "loi": "Lỗi",
}

for _d in (THU_MUC_BAI, THU_MUC_ANH, NHAT_KY):
    os.makedirs(_d, exist_ok=True)


def bay_gio():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _doc_json(duong_dan, mac_dinh):
    try:
        with open(duong_dan, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac_dinh


def _ghi_json(duong_dan, du_lieu):
    tam = duong_dan + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(du_lieu, f, ensure_ascii=False, indent=2)
    os.replace(tam, duong_dan)


def cau_hinh():
    mau = _doc_json(os.path.join(GOC, "cau-hinh.mau.json"), {})
    rieng = _doc_json(os.path.join(GOC, "cau-hinh.json"), {})
    kq = dict(mau)
    for k, v in rieng.items():
        if isinstance(v, dict) and isinstance(kq.get(k), dict):
            kq[k] = dict(kq[k], **v)
        else:
            kq[k] = v
    return kq


def ds_trang():
    return _doc_json(os.path.join(DU_LIEU, "trang.json"), [])


def duong_dan_bai(so):
    return os.path.join(THU_MUC_BAI, "%d.json" % int(so))


def doc_bai(so):
    with _khoa:
        bai = _doc_json(duong_dan_bai(so), None)
        if bai is not None:
            bai["so"] = int(so)
        return bai


def luu_bai(bai, viec=None):
    with _khoa:
        if viec:
            bai.setdefault("lich_su", []).append({"luc": bay_gio(), "viec": viec})
        _ghi_json(duong_dan_bai(bai["so"]), bai)
        return bai


def doi_trang_thai(so, trang_thai, viec=None, **them):
    with _khoa:
        bai = doc_bai(so)
        if bai is None:
            return None
        bai["trang_thai"] = trang_thai
        bai.update(them)
        return luu_bai(bai, viec or ("Chuyển sang: " + TRANG_THAI.get(trang_thai, trang_thai)))


def ds_bai():
    with _khoa:
        kq = []
        for ten in os.listdir(THU_MUC_BAI):
            if ten.endswith(".json") and ten[:-5].isdigit():
                bai = doc_bai(int(ten[:-5]))
                if bai:
                    kq.append(bai)
        kq.sort(key=lambda b: (b.get("ngay", ""), b.get("gio", ""), b["so"]))
        return kq


def so_moi():
    with _khoa:
        so = [int(t[:-5]) for t in os.listdir(THU_MUC_BAI) if t.endswith(".json") and t[:-5].isdigit()]
        return (max(so) + 1) if so else 1


def bai_trong(ngay, khung, chu_de="", loai="CS", so_chu_de=None):
    ch = cau_hinh()
    gio = ch.get("gio_dang", {}).get(khung, "05:30" if khung == "sang" else "14:00")
    return {
        "so": so_moi(),
        "ngay": ngay,
        "khung": khung,
        "gio": gio,
        "trang": [t["id"] for t in ds_trang()],
        "chu_de": chu_de,
        "so_chu_de": so_chu_de,
        "loai": loai,
        "tieu_de": "",
        "moc_cau": [],
        "slides": [],
        "caption_tiktok": "",
        "caption_facebook": "",
        "hashtags": [],
        "links": [],
        "kiem_chung": [],
        "trang_thai": "nhap",
        "len_lich": {},
        "link_dang": {},
        "lich_su": [],
    }


def tao_bai(ngay, khung, chu_de="", loai="CS", so_chu_de=None):
    with _khoa:
        bai = bai_trong(ngay, khung, chu_de, loai, so_chu_de)
        return luu_bai(bai, "Tạo bài")


def ghi_nhat_ky(ten, noi_dung):
    duong = os.path.join(NHAT_KY, ten)
    with open(duong, "a", encoding="utf-8") as f:
        f.write("[%s] %s\n" % (bay_gio(), noi_dung))
