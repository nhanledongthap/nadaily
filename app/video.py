"""Video trong bài Sếp gửi thêm (Sếp chốt 21/12/2026).

- Sếp đính kèm clip (web hoặc Telegram) thì dùng clip đó; không có thì thử tải clip từ link Sếp gửi (yt-dlp).
- Cắt vài khung hình (ffmpeg) để Claude đọc sản phẩm, giá, chữ trên hình.
- Chuyển lời nói thành chữ (whisper, nếu máy có) để Claude viết caption.
- Bài video đăng nguyên video lên TikTok/Facebook, giữ âm thanh gốc.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import time

import kho

THU_MUC_VIDEO = os.path.join(kho.DU_LIEU, "video")
DUOI_VIDEO = ("mp4", "mov", "m4v", "webm", "mkv", "3gp")
SO_KHUNG = 8
TOI_DA_MB = 500
# Trang có clip mà yt-dlp tải được
HOST_CLIP = ("tiktok.com", "facebook.com", "fb.watch", "fb.com", "youtube.com", "youtu.be", "instagram.com")

_THU_MUC_LENH = ("/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin"),
                 os.path.expanduser("~/Library/Python/3.9/bin"), os.path.expanduser("~/Library/Python/3.11/bin"),
                 os.path.expanduser("~/Library/Python/3.12/bin"), os.path.expanduser("~/Library/Python/3.13/bin"))


def tim_lenh(ten):
    duong = shutil.which(ten)
    if duong:
        return duong
    for t in _THU_MUC_LENH:
        p = os.path.join(t, ten)
        if os.path.exists(p):
            return p
    return None


def thu_muc(so):
    d = os.path.join(THU_MUC_VIDEO, str(so))
    os.makedirs(d, exist_ok=True)
    return d


def la_duoi_video(duoi):
    return (duoi or "").lower().lstrip(".") in DUOI_VIDEO


def luu_video(so, du_lieu, duoi):
    """Lưu clip Sếp gửi (bytes). Trả về đường dẫn tương đối."""
    duoi = re.sub(r"[^a-z0-9]", "", (duoi or "mp4").lower()) or "mp4"
    ten = "goc-%d.%s" % (int(time.time() * 1000), duoi)
    with open(os.path.join(thu_muc(so), ten), "wb") as f:
        f.write(du_lieu)
    return _gan_video(so, ten, "Sếp đính kèm")


def luu_video_tu_dong(so, dong, do_dai, duoi):
    """Lưu clip từ luồng (web gửi file lớn) mà không giữ cả file trong bộ nhớ."""
    if do_dai > TOI_DA_MB * 1024 * 1024:
        raise ValueError("Video quá %dMB" % TOI_DA_MB)
    duoi = re.sub(r"[^a-z0-9]", "", (duoi or "mp4").lower()) or "mp4"
    if duoi not in DUOI_VIDEO:
        raise ValueError("Không phải file video")
    ten = "goc-%d.%s" % (int(time.time() * 1000), duoi)
    con = do_dai
    with open(os.path.join(thu_muc(so), ten), "wb") as f:
        while con > 0:
            khoi = dong.read(min(1024 * 1024, con))
            if not khoi:
                break
            f.write(khoi)
            con -= len(khoi)
    if con > 0:
        raise ValueError("Tải video lên bị ngắt giữa chừng")
    return _gan_video(so, ten, "Sếp đính kèm")


def _gan_video(so, ten, nguon):
    rel = "du-lieu/video/%d/%s" % (so, ten)
    bai = kho.doc_bai(so)
    bai["video"] = rel
    bai["dang"] = "video"
    bai["video_nguon"] = nguon
    bai.pop("khung_hinh", None)
    kho.luu_bai(bai, "Gắn video (%s)" % nguon)
    return rel


def link_co_clip(links):
    for u in links or []:
        host = re.sub(r"^https?://", "", u).split("/")[0].lower()
        if any(host == h or host.endswith("." + h) for h in HOST_CLIP):
            return u
    return None


def tai_tu_link(so, url):
    """Tải clip từ link (TikTok/Facebook/YouTube...). Trả về (ok, ghi chú)."""
    ytdlp = tim_lenh("yt-dlp")
    if not ytdlp:
        return False, "máy chưa có yt-dlp"
    d = thu_muc(so)
    mau = os.path.join(d, "link-%d.%%(ext)s" % int(time.time()))
    lenh = [ytdlp, "--no-playlist", "--no-progress", "--max-filesize", "%dM" % TOI_DA_MB,
            "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b", "--merge-output-format", "mp4",
            "-o", mau, url]
    ffmpeg = tim_lenh("ffmpeg")
    if ffmpeg:
        lenh[1:1] = ["--ffmpeg-location", os.path.dirname(ffmpeg)]
    try:
        kq = subprocess.run(lenh, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return False, "tải clip quá 10 phút"
    tep = [p for p in glob.glob(os.path.join(d, "link-*")) if la_duoi_video(os.path.splitext(p)[1])]
    if kq.returncode != 0 or not tep:
        loi = (kq.stderr or kq.stdout or "").strip().splitlines()
        return False, "không tải được clip: %s" % (loi[-1][:200] if loi else "không rõ lỗi")
    ten = os.path.basename(max(tep, key=os.path.getmtime))
    _gan_video(so, ten, "tải từ link " + url)
    return True, "đã tải clip từ link"


def do_dai_giay(duong):
    ffprobe = tim_lenh("ffprobe")
    if not ffprobe:
        return None
    try:
        kq = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", duong],
                            capture_output=True, text=True, timeout=60)
        return float(json.loads(kq.stdout)["format"]["duration"])
    except Exception:  # noqa: BLE001
        return None


def cat_khung(so):
    """Cắt SO_KHUNG khung hình rải đều trong video → du-lieu/video/<so>/khung-NN.jpg."""
    bai = kho.doc_bai(so)
    ffmpeg = tim_lenh("ffmpeg")
    if not ffmpeg:
        return [], "máy chưa có ffmpeg"
    goc = os.path.join(kho.GOC, bai["video"])
    d = thu_muc(so)
    for cu in glob.glob(os.path.join(d, "khung-*.jpg")):
        os.remove(cu)
    dai = do_dai_giay(goc) or 30.0
    ds = []
    for i in range(SO_KHUNG):
        giay = dai * (i + 0.5) / SO_KHUNG
        ra = os.path.join(d, "khung-%02d.jpg" % (i + 1))
        subprocess.run([ffmpeg, "-y", "-v", "error", "-ss", "%.2f" % giay, "-i", goc, "-frames:v", "1",
                        "-vf", "scale='min(1080,iw)':-2", "-q:v", "3", ra], capture_output=True, timeout=120)
        if os.path.exists(ra):
            ds.append("du-lieu/video/%d/khung-%02d.jpg" % (so, i + 1))
    bai = kho.doc_bai(so)
    bai["khung_hinh"] = ds
    bai["video_giay"] = round(dai, 1)
    kho.luu_bai(bai, "Cắt %d khung hình từ video" % len(ds))
    return ds, "" if ds else "không cắt được khung hình"


def nghe_loi_thoai(so):
    """Chuyển lời nói trong video thành chữ bằng whisper (nếu máy có). Trả về (chữ, ghi chú)."""
    whisper = tim_lenh("whisper")
    ffmpeg = tim_lenh("ffmpeg")
    if not whisper or not ffmpeg:
        return "", "máy chưa có whisper"
    bai = kho.doc_bai(so)
    goc = os.path.join(kho.GOC, bai["video"])
    d = thu_muc(so)
    am = os.path.join(d, "am-thanh.wav")
    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", goc, "-vn", "-ac", "1", "-ar", "16000", am],
                   capture_output=True, timeout=300)
    if not os.path.exists(am):
        return "", "video không có tiếng"
    mo_hinh = kho.cau_hinh().get("whisper_mo_hinh", "small")
    moi_truong = dict(os.environ)
    moi_truong["PATH"] = os.path.dirname(ffmpeg) + os.pathsep + moi_truong.get("PATH", "")
    try:
        subprocess.run([whisper, am, "--model", mo_hinh, "--language", "vi", "--output_format", "txt",
                        "--output_dir", d, "--fp16", "False"], capture_output=True, text=True, timeout=1200,
                       env=moi_truong)
    except subprocess.TimeoutExpired:
        return "", "nghe lời thoại quá lâu"
    txt = os.path.join(d, "am-thanh.txt")
    chu = ""
    if os.path.exists(txt):
        with open(txt, encoding="utf-8") as f:
            chu = f.read().strip()
    try:
        os.remove(am)
    except OSError:
        pass
    bai = kho.doc_bai(so)
    bai["loi_thoai"] = chu
    kho.luu_bai(bai, "Nghe lời thoại video (%d chữ)" % len(chu.split()))
    return chu, "" if chu else "không nghe được lời thoại"


def chuan_bi(so):
    """Chạy trước khi Claude viết bài: lấy clip (đính kèm hoặc từ link), cắt khung, nghe lời thoại.
    Trả về danh sách ghi chú (lỗi nhẹ, không chặn việc viết)."""
    bai = kho.doc_bai(so)
    ghi = []
    if not bai.get("video"):
        url = link_co_clip(bai.get("links_sep"))
        if not url:
            return ghi
        ok, gc = tai_tu_link(so, url)
        if not ok:
            ghi.append(gc)
            return ghi
        bai = kho.doc_bai(so)
    if not bai.get("khung_hinh"):
        _, gc = cat_khung(so)
        if gc:
            ghi.append(gc)
    if "loi_thoai" not in kho.doc_bai(so):
        _, gc = nghe_loi_thoai(so)
        if gc:
            ghi.append(gc)
    return ghi
