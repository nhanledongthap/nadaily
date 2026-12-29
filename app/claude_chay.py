"""Hàng đợi việc giao cho Claude (chạy lệnh `claude -p` trên máy Sếp).

Mỗi lúc chỉ chạy 1 việc để không ghi chồng file.
"""
import datetime
import json
import shutil
import signal
import os
import queue
import shlex
import subprocess
import threading

import kho
import ve_anh

_hang_doi = queue.Queue()
_dang_chay = {"viec": None}
_tien_trinh = {"p": None}
_da_dung = set()  # bài Sếp vừa bấm Dừng khi đang chạy
_nghe = []  # hàm gọi lại khi xong việc: f(loai, so, thanh_cong, ghi_chu)

TOOLS_VIET = "Read,Write,Edit,Glob,Grep,WebFetch,mcp__playwright"
TOOLS_LICH = "Read,Write,Edit,Glob,Grep"
TOOLS_DANG = "Read,Write,Edit,Glob,Grep,mcp__playwright"


def dang_ky_nghe(ham):
    _nghe.append(ham)


def trang_thai_hang_doi():
    return {"dang_chay": _dang_chay["viec"], "con_cho": _hang_doi.qsize()}


def _mcp_config(an_cua_so=False):
    """Cấu hình Playwright MCP.
    Mặc định (trinh_duyet = "chrome_cua_sep"): dùng thẳng Chrome Sếp đang mở và đã đăng nhập,
    qua tiện ích "Playwright MCP Bridge". Có playwright_token thì khỏi bấm cho phép mỗi lần.
    trinh_duyet = "chrome_rieng": hồ sơ Chrome riêng của ứng dụng như cũ."""
    ch = kho.cau_hinh()
    dung_chrome_sep = ch.get("trinh_duyet", "chrome_cua_sep") != "chrome_rieng"
    duong = os.path.join(kho.NHAT_KY, "mcp-playwright%s.json" % ("-an" if an_cua_so and not dung_chrome_sep else ""))
    may_chu = {}
    if dung_chrome_sep:
        args = ["-y", "@playwright/mcp@latest", "--extension"]
        ho_so = (ch.get("chrome_ho_so") or "").strip()
        if ho_so:  # tên thư mục hồ sơ Chrome, vd "Profile 1" (xem ở chrome://version)
            args.append("--profile-dir-name=" + ho_so)
        token = (ch.get("playwright_token") or "").strip()
        if "=" in token:  # Sếp dán cả dòng PLAYWRIGHT_MCP_EXTENSION_TOKEN=...
            token = token.split("=", 1)[1].strip()
        if token and "DAN_" not in token:
            may_chu["env"] = {"PLAYWRIGHT_MCP_EXTENSION_TOKEN": token}
    else:
        args = ["-y", "@playwright/mcp@latest", "--browser", "chrome", "--user-data-dir",
                os.path.join(kho.DU_LIEU, "chrome-profile")]
        if an_cua_so:
            args.append("--headless")
    npx = shutil.which("npx") or next((p for p in ("/usr/local/bin/npx", "/opt/homebrew/bin/npx")
                                       if os.path.exists(p)), "npx")
    may_chu.update({"command": npx, "args": args})
    with open(duong, "w", encoding="utf-8") as f:
        json.dump({"mcpServers": {"playwright": may_chu}}, f, indent=2)
    return duong


def _chay_claude(prompt, tools, dung_trinh_duyet=False, gioi_han_giay=1200, an_cua_so=False):
    ch = kho.cau_hinh()
    lenh = shlex.split(ch.get("claude_lenh", "claude")) + [
        "-p", prompt, "--allowedTools", tools, "--output-format", "text"]
    if dung_trinh_duyet:
        lenh += ["--mcp-config", _mcp_config(an_cua_so)]
    # Dùng gói Claude của Sếp, không qua cổng trung gian (giống Na Work).
    moi_truong = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    thu_muc_cau_hinh = ch.get("claude_config_dir")
    if thu_muc_cau_hinh:
        moi_truong["CLAUDE_CONFIG_DIR"] = os.path.expanduser(thu_muc_cau_hinh)
    # Popen + nhóm tiến trình riêng để nút "Dừng" tắt được cả Claude lẫn trình duyệt nó mở
    p = subprocess.Popen(lenh, cwd=kho.GOC, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env=moi_truong, start_new_session=True)
    _tien_trinh["p"] = p
    try:
        out, err = p.communicate(timeout=gioi_han_giay)
    except subprocess.TimeoutExpired:
        _tat(p)
        out, err = p.communicate()
        err = (err or "") + "\nQuá thời gian %ds" % gioi_han_giay
    finally:
        _tien_trinh["p"] = None
    kho.ghi_nhat_ky("claude.log", "LỆNH: %s\nKẾT QUẢ (%s):\n%s\n%s" % (
        prompt[:300], p.returncode, (out or "")[-4000:], (err or "")[-2000:]))
    return p.returncode == 0, (out or err or "").strip()


def _tat(p):
    try:
        os.killpg(os.getpgid(p.pid), signal.SIGTERM)
    except Exception:  # noqa: BLE001
        try:
            p.terminate()
        except Exception:  # noqa: BLE001
            pass


def dung(so):
    """Sếp bấm Dừng: bỏ các việc đang chờ của bài, tắt việc đang chạy. Trả về câu báo."""
    con_lai, bo = [], 0
    while True:
        try:
            v = _hang_doi.get_nowait()
        except queue.Empty:
            break
        if v[1] == so:
            bo += 1
        else:
            con_lai.append(v)
    for v in con_lai:
        _hang_doi.put(v)
    dang = _dang_chay["viec"]
    dang_chay_bai_nay = bool(dang and dang.get("so") == so)
    if dang_chay_bai_nay:
        _da_dung.add(so)
        p = _tien_trinh.get("p")
        if p:
            _tat(p)
    if not dang_chay_bai_nay and not bo:
        bai = kho.doc_bai(so)
        if bai and bai.get("trang_thai") in ("da_duyet", "dang_len_lich", "dang_viet"):
            kho.doi_trang_thai(so, "cho_duyet", "Sếp dừng")
            return "⛔ Đã dừng bài #%d, bài quay về Chờ duyệt." % so
        return "Bài #%d không có việc nào đang chạy." % so
    kho.doi_trang_thai(so, "cho_duyet", "Sếp dừng")
    them = (" Nếu lúc dừng em đã hẹn giờ xong 1 trang, Sếp bấm \"Huỷ lịch\" để em gỡ."
            if dang and dang.get("loai") == "len_lich" else "")
    return "⛔ Đã dừng bài #%d, bài quay về Chờ duyệt.%s" % (so, them)


def _mo_ta_bai(bai):
    return "bài số %d (ngày %s, khung %s lúc %s, chủ đề: %s, loại %s)" % (
        bai["so"], bai.get("ngay"), bai.get("khung"), bai.get("gio"),
        bai.get("chu_de") or "tự chọn theo lịch", bai.get("loai", "CS"))


def prompt_viet(bai, yeu_cau_sua=None):
    duong = os.path.relpath(kho.duong_dan_bai(bai["so"]), kho.GOC)
    p = ("Đọc CLAUDE.md và quy-trinh/hom-nay-dang-gi.md rồi làm đúng quy trình cho %s. "
         "File dữ liệu của bài là %s. " % (_mo_ta_bai(bai), duong))
    if bai.get("nguon") == "sep" and not yeu_cau_sua:
        p += ("ĐÂY LÀ BÀI SẾP GỬI THÊM (làm theo mục 'Bài Sếp gửi thêm' trong quy trình). Nội dung/link Sếp gửi: \"%s\". "
              "Slide nào đã có anh_nen (ảnh Sếp gửi) thì GIỮ NGUYÊN ảnh, chỉ viết chữ cho slide đó. "
              "Không cần theo lịch tuần, không sửa ngay/gio/khung. " % bai.get("noi_dung_sep", ""))
    if bai.get("dang") == "video" and bai.get("video"):
        khung = [os.path.join(kho.GOC, k) for k in bai.get("khung_hinh") or []]
        p += ("BÀI NÀY LÀ VIDEO (làm theo mục 'Bài Sếp gửi kèm video' trong quy trình): đăng nguyên video, KHÔNG làm slide "
              "(để slides = []). Dùng Read xem các khung hình cắt từ video: %s để biết sản phẩm, giá, chữ trên hình. "
              "Lời nói trong video (máy tự nghe, có thể sai chính tả): \"%s\". "
              "Viết tieu_de, caption_tiktok, caption_facebook, hashtags, links, kiem_chung dựa trên video + nội dung/link Sếp gửi. "
              % (json.dumps(khung, ensure_ascii=False), (bai.get("loi_thoai") or "(không có)")[:3000]))
    p += ("AN TOÀN TIKTOK (Sếp chốt 29/12, TikTok đã xoá bài có ảnh bia và cấm đăng 7 ngày): xem kỹ TỪNG ẢNH bằng Read. "
          "Ảnh quảng cáo/bán rượu bia, thuốc lá thì BỎ HẲN khỏi bài (cả TikTok lẫn Facebook), thay ảnh BHX khác. "
          "Bài nói về rượu bia, thuốc lá, sữa công thức/sữa bột cho trẻ dưới 2 tuổi thì đặt \"chi_facebook\": true và "
          "\"ly_do_chi_facebook\": \"...\" (chỉ đăng Facebook). ")
    if yeu_cau_sua:
        p += ("Đây là YÊU CẦU SỬA của Sếp, giữ phần còn lại, chỉ sửa theo ý này: \"%s\". " % yeu_cau_sua)
    p += ("Ghi kết quả bằng cách sửa file JSON đó theo mục 'Cấu trúc file bài' trong quy trình, "
          "đặt trang_thai = \"cho_duyet\". Không đổi các trường so, ngay, khung, gio, trang, lich_su. "
          "Trả lời ngắn 1-2 câu tóm tắt bài và các mục cần Sếp xác nhận.")
    return p


def trang_dang(bai):
    """Trang được đăng/hẹn, theo quy tắc an toàn TikTok (an_toan_tiktok.py, Sếp duyệt 29/12)."""
    import an_toan_tiktok
    con, bo = an_toan_tiktok.trang_duoc_dang(bai)
    chu = ", ".join(con) if con else "(không trang nào)"
    for t, ly_do in bo.items():
        chu += (" (KHÔNG ĐĂNG %s: %s. KHÔNG mở, KHÔNG đăng, KHÔNG hẹn giờ trên %s; ghi len_lich.%s = \"bo_qua\" "
                "và vẫn coi là không lỗi)" % (t, ly_do, t, t))
    return chu


def _mo_ta_media(bai):
    """Bài video (21/12): đăng nguyên video, giữ âm thanh gốc. Bài ảnh: danh sách ảnh slide."""
    if bai.get("dang") == "video" and bai.get("video"):
        return ("ĐÂY LÀ BÀI VIDEO (làm theo mục 'Bài video' trong quy-trinh/dang-di.md): tải lên đúng 1 file video %s, "
                "KHÔNG dùng ảnh slide. TikTok: đăng dạng video, GIỮ ÂM THANH GỐC (không gắn nhạc nền, bỏ qua mục Nhạc nền). "
                "Facebook: tạo bài có video (nếu chỉ có lựa chọn Thước phim/Reels thì dùng Thước phim). "
                % json.dumps(os.path.join(kho.GOC, bai["video"]), ensure_ascii=False))
    anh = [os.path.join(kho.GOC, s["anh"]) for s in bai.get("slides", []) if s.get("anh")]
    return "Ảnh slide theo thứ tự: %s. " % json.dumps(anh, ensure_ascii=False)


def prompt_len_lich(bai):
    duong = os.path.relpath(kho.duong_dan_bai(bai["so"]), kho.GOC)
    return ("Đọc CLAUDE.md và quy-trinh/dang-di.md (phần 'Lên lịch tự động từ ứng dụng'). "
            "Lên lịch %s lên các trang %s bằng chức năng Lên lịch / Hẹn giờ có sẵn của nền tảng, "
            "dùng trình duyệt Playwright (Chrome của Sếp, đã đăng nhập sẵn; mở tab mới để làm, xong thì đóng tab đó, không đụng các tab khác của Sếp). %s"
            "Caption lấy trong file %s. Gắn NHẠC NỀN theo mục 'Nhạc nền' trong quy-trinh/dang-di.md (TikTok: nhạc thương mại, không lời; "
            "trường nhac_nen trong file là ý Sếp nếu có) và ghi tên nhạc đã gắn vào trường nhac_da_chon. "
            "Không bấm Đăng ngay, chỉ Lên lịch đúng %s %s. "
            "Xong thì cập nhật file JSON: trường len_lich = {\"tiktok\": \"ok\" hoặc \"loi: lý do\", "
            "\"facebook\": \"ok\" hoặc \"can_sep_dang\" hoặc \"loi: lý do\"}; trang_thai = \"da_len_lich\" "
            "nếu không có lỗi, ngược lại \"loi\". Trả lời ngắn kết quả từng trang."
            % (_mo_ta_bai(bai), trang_dang(bai), _mo_ta_media(bai),
               duong, bai.get("ngay"), bai.get("gio")))


def prompt_lich_tuan(tu_ngay):
    return ("Đọc CLAUDE.md và quy-trinh/len-lich-tuan.md. Lập lịch 7 ngày bắt đầu thứ Hai %s. "
            "Ngoài cập nhật lich/lich-tuan.md, ghi thêm file du-lieu/lich-moi.json là một mảng 14 phần tử "
            "dạng {\"ngay\": \"YYYY-MM-DD\", \"khung\": \"sang\"|\"chieu\", \"chu_de\": \"...\", "
            "\"so_chu_de\": số, \"loai\": \"KM\"|\"BH\"|\"CS\"}. Sếp chốt 25/12: ít nhất 12 bài KM/BH (khuyến mãi, bán hàng, sản phẩm), "
            "chỉ 1–2 bài CS (chia sẻ) mỗi tuần. Trả lời ngắn bảng lịch." % tu_ngay)


HASHTAG_GOC = ["#bhx", "#bachhoaxanh", "#KhuyenMai", "#LeNhan"]  # Sếp chốt 20/12: bắt buộc ở mọi bài


LINK_MAC_DINH = "https://bachhoaxanh.com/s/baQaO3"  # link affiliate gian hàng, mã 9363


def them_link_mac_dinh(bai):
    """Sếp chốt 20/12: bài không có link sản phẩm thì gắn link mặc định (gian hàng BHX, mã 9363).
    Đồng thời bảo đảm caption có dòng mời đặt online. Trả về True nếu có thay đổi."""
    link = (kho.cau_hinh().get("affiliate_link_chung") or LINK_MAC_DINH).strip()
    doi = False
    links = [l for l in (bai.get("links") or []) if isinstance(l, dict) and (l.get("url") or "").strip()]
    if not links:
        links = [{"nen_tang": "Bách Hoá Xanh", "san_pham": "Gian hàng Bách Hoá Xanh", "url": link}]
        bai["links"] = links
        doi = True
    fb = bai.get("caption_facebook") or ""
    if "bachhoaxanh.com/s/" not in fb:
        dong = "\n".join("🛒 Đặt online: " + l["url"] for l in links[:3])
        bai["caption_facebook"] = (fb.rstrip() + "\n" + dong).strip()
        doi = True
    tt = bai.get("caption_tiktok") or ""
    if "bio" not in tt.lower():
        bai["caption_tiktok"] = (tt.rstrip() + "\n🛒 Link đặt hàng ở bio nha khách iu").strip()
        doi = True
    return doi


def them_hashtag_goc(bai):
    """Đảm bảo 4 hashtag gốc đứng đầu danh sách hashtag, không trùng (không phân biệt hoa thường).
    Kèm link mặc định nếu bài chưa có link sản phẩm."""
    doi_link = them_link_mac_dinh(bai)
    goc = [h.lower() for h in HASHTAG_GOC]
    cu = [h for h in (bai.get("hashtags") or []) if h and h.lower() not in goc]
    moi = HASHTAG_GOC + cu
    # Bài có link affiliate: phải ghi rõ là quảng cáo (Luật Quảng cáo 2025)
    if bai.get("links") and not any(h.lower() == "#tiepthilienket" for h in moi):
        moi.append("#tiepthilienket")
    if moi != bai.get("hashtags") or doi_link:
        bai["hashtags"] = moi
        kho.luu_bai(bai, "Thêm hashtag gốc" + (" + link affiliate mặc định" if doi_link else ""))


def them_viec(loai, so=None, **tham_so):
    """loai: viet | sua | len_lich | lich_tuan"""
    if so is not None:
        if loai in ("viet", "sua"):
            kho.doi_trang_thai(so, "dang_viet", "Giao Claude viết" if loai == "viet" else "Giao Claude sửa: " + tham_so.get("yeu_cau", ""))
        elif loai == "len_lich":
            kho.doi_trang_thai(so, "dang_len_lich", "Giao Claude lên lịch")
        elif loai == "cap_nhat":
            kho.doi_trang_thai(so, "dang_len_lich", "Giao Claude cập nhật bài đã hẹn giờ")
        elif loai == "dang_ngay":
            kho.doi_trang_thai(so, "dang_len_lich", "Giao Claude đăng ngay")
        elif loai == "huy_lich":
            kho.doi_trang_thai(so, "dang_huy_lich", "Giao Claude huỷ lịch")
    _hang_doi.put((loai, so, tham_so))


def prompt_huy_lich(bai):
    duong = os.path.relpath(kho.duong_dan_bai(bai["so"]), kho.GOC)
    return ("Đọc CLAUDE.md và quy-trinh/dang-di.md (phần 'Huỷ lịch'). Sếp yêu cầu HUỶ LỊCH %s đã hẹn giờ %s %s "
            "trên các trang %s. Dùng trình duyệt Playwright (Chrome của Sếp; mở tab mới, xong đóng tab đó). "
            "Tìm đúng bài đã lên lịch (khớp giờ hẹn và caption trong file %s), xoá bài đã lên lịch đó. "
            "Chỉ xoá bài hẹn giờ khớp bài này, không đụng bài khác, không xoá bài đã đăng. "
            "Xong cập nhật file JSON: len_lich = {\"tiktok\": \"da_huy\" hoặc \"khong_thay\" hoặc \"loi: lý do\", "
            "\"facebook\": ...}; trang_thai = \"cho_duyet\" nếu không còn lịch nào, ngược lại \"loi\". Trả lời ngắn từng trang."
            % (_mo_ta_bai(bai), bai.get("ngay"), bai.get("gio"), ", ".join(bai.get("trang", [])), duong))


def prompt_dang_ngay(bai):
    duong = os.path.relpath(kho.duong_dan_bai(bai["so"]), kho.GOC)
    return ("Đọc CLAUDE.md và quy-trinh/dang-di.md (phần 'Đăng ngay bài Sếp gửi thêm'). Sếp ĐÃ DUYỆT và CHỌN ĐĂNG NGAY %s "
            "lên các trang %s. Dùng trình duyệt Playwright (Chrome của Sếp, đã đăng nhập sẵn; mở tab mới, xong đóng tab đó, "
            "không đụng tab khác). %sCaption lấy trong file %s. TikTok gắn nhạc nền như mục 'Nhạc nền'. "
            "Bấm Đăng ngay (không hẹn giờ), mỗi trang đúng 1 lần; trước khi bấm, kiểm tra trang chưa có bài này để không đăng trùng. "
            "Xong cập nhật file JSON: len_lich = {\"tiktok\": \"da_dang\" hoặc \"loi: lý do\", \"facebook\": ...}; "
            "link_dang = {\"tiktok\": link bài, \"facebook\": link bài} nếu lấy được; trang_thai = \"da_dang\" nếu không lỗi, "
            "ngược lại \"loi\". Ghi tên nhạc vào nhac_da_chon. Trả lời ngắn kết quả từng trang."
            % (_mo_ta_bai(bai), trang_dang(bai), _mo_ta_media(bai), duong))


def prompt_cap_nhat(bai, cu):
    duong = os.path.relpath(kho.duong_dan_bai(bai["so"]), kho.GOC)
    return ("Đọc CLAUDE.md và quy-trinh/dang-di.md (phần 'Cập nhật bài đã hẹn giờ'). %s ĐÃ HẸN GIỜ trên %s lúc %s %s. "
            "Sếp vừa sửa bài (nội dung và/hoặc giờ). Bản mới trong file %s: giờ đăng mới %s %s. %s"
            "Dùng trình duyệt Playwright (Chrome của Sếp; mở tab mới, xong đóng tab đó, không đụng tab khác). "
            "Trên từng trang: tìm đúng bài đang hẹn giờ cũ, sửa cho khớp bản mới (caption, ảnh, giờ, nhạc nền theo mục 'Nhạc nền' trong quy-trinh/dang-di.md). "
            "Nếu nền tảng không cho sửa phần cần đổi thì xoá bài hẹn cũ rồi Lên lịch lại bằng bản mới đúng giờ mới. "
            "Không bấm Đăng ngay. Không đụng bài khác. Xong cập nhật file JSON: len_lich = {\"tiktok\": \"ok\" hoặc \"loi: lý do\", "
            "\"facebook\": ...}; trang_thai = \"da_len_lich\" nếu không lỗi, ngược lại \"loi\". Trả lời ngắn từng trang."
            % (_mo_ta_bai(bai), trang_dang(bai), cu.get("ngay"), cu.get("gio"), duong,
               bai.get("ngay"), bai.get("gio"), _mo_ta_media(bai)))


def prompt_danh_gia(bai):
    duong = os.path.relpath(kho.duong_dan_bai(bai["so"]), kho.GOC)
    return ("Đọc CLAUDE.md và quy-trinh/danh-gia-bai.md rồi đánh giá kết quả %s, đăng lúc %s %s trên %s. "
            "File bài: %s. Dùng trình duyệt Playwright (Chrome của Sếp; mở tab mới, xong đóng tab; CHỈ ĐỌC, không thích/bình luận/chia sẻ). "
            "Ghi trường danh_gia vào file bài đúng cấu trúc trong quy trình, cập nhật ho-so/bai-hoc.md. "
            "Không đổi các trường khác ngoài danh_gia, trang_thai, link_dang. Trả lời ngắn kết quả."
            % (_mo_ta_bai(bai), bai.get("ngay"), bai.get("gio"), ", ".join(bai.get("trang", [])), duong))


def prompt_so_lieu_kenh():
    import tong_quan
    now = datetime.datetime.now()
    ds = []
    for b in kho.ds_bai():
        if b.get("trang_thai") != "da_dang":
            continue
        try:
            luc = datetime.datetime.strptime("%s %s" % (b.get("ngay"), b.get("gio")), "%Y-%m-%d %H:%M")
        except (TypeError, ValueError):
            continue
        if now - datetime.timedelta(days=7) <= luc <= now:
            ds.append({"so": b["so"], "ngay": b.get("ngay"), "gio": b.get("gio"),
                       "tieu_de": b.get("tieu_de") or b.get("chu_de"), "link_dang": b.get("link_dang"),
                       "caption_tiktok": (b.get("caption_tiktok") or "")[:80]})
    return ("Đọc CLAUDE.md và quy-trinh/danh-gia-bai.md (mục 'Cập nhật số liệu kênh'). CHỈ ĐỌC số liệu, không thích/bình luận/chia sẻ/sửa gì. "
            "Dùng trình duyệt Playwright (Chrome của Sếp; mở tab mới, xong đóng tab đó, không đụng tab khác). "
            "1) Đọc số người theo dõi hiện tại của TikTok @lenhan.bachhoaxanh và Facebook nhanle.mt. "
            "2) Đọc số liệu mới nhất của các bài đã đăng trong 7 ngày qua: %s. "
            "Ghi kết quả vào file %s (chỉ file này, ghi đè) đúng dạng JSON: "
            "{\"luc\": \"YYYY-MM-DD HH:MM\", \"tiktok_follower\": số hoặc null, \"facebook_follower\": số hoặc null, "
            "\"bai\": {\"<số bài>\": {\"tiktok\": {\"xem\": số, \"thich\": số, \"binh_luan\": số, \"chia_se\": số, \"luu\": số, \"link\": \"...\"}, "
            "\"facebook\": {\"cam_xuc\": số, \"binh_luan\": số, \"chia_se\": số, \"link\": \"...\"}}}}. "
            "Số ghi dạng số nguyên (17,8K → 17800). Không đọc được thì null, không bịa. Trả lời ngắn."
            % (json.dumps(ds, ensure_ascii=False), os.path.relpath(tong_quan.DUONG_MOI, kho.GOC)))


def them_viec_can_anh(loai, so, **tham_so):
    """Như them_viec, nhưng nếu bài thiếu ảnh slide thì tạo ảnh trước (chạy nền)."""
    bai = kho.doc_bai(so)
    if not bai or not any(not s.get("anh") for s in bai.get("slides", [])):
        them_viec(loai, so, **tham_so)
        return False

    def _lam():
        ok, kq = ve_anh.tao_anh(so)
        if not ok:
            kho.doi_trang_thai(so, "loi", "Tạo ảnh lỗi: %s" % kq)
            for ham in _nghe:
                try:
                    ham(loai, so, False, "Tạo ảnh lỗi: %s" % kq, tham_so)
                except Exception:  # noqa: BLE001
                    pass
            return
        them_viec(loai, so, **tham_so)
    threading.Thread(target=_lam, daemon=True).start()
    return True


def doi_lich(so, ngay, gio):
    """Đổi giờ đăng. Bài đã hẹn giờ trên nền tảng thì giao Claude sửa giờ ở đó."""
    bai = kho.doc_bai(so)
    cu = {"ngay": bai.get("ngay"), "gio": bai.get("gio")}
    bai["ngay"], bai["gio"] = ngay, gio
    bai["khung"] = "sang" if gio < "12:00" else "chieu"
    bai["da_nhac"] = False
    kho.luu_bai(bai, "Đổi lịch %s %s → %s %s" % (cu["ngay"], cu["gio"], ngay, gio))
    if bai.get("trang_thai") == "da_len_lich":
        them_viec_can_anh("cap_nhat", so, cu=cu)
        return "Đã đổi lịch bài #%d sang %s %s. Em đang sửa giờ hẹn trên TikTok/Facebook." % (so, ngay, gio)
    return "Đã đổi lịch bài #%d sang %s %s." % (so, ngay, gio)


def _xu_ly(loai, so, tham_so):
    if loai == "lich_tuan":
        ok, ghi_chu = _chay_claude(prompt_lich_tuan(tham_so["tu_ngay"]), TOOLS_LICH)
        duong = os.path.join(kho.DU_LIEU, "lich-moi.json")
        so_bai = 0
        if os.path.exists(duong):
            try:
                with open(duong, encoding="utf-8") as f:
                    for o in json.load(f):
                        kho.tao_bai(o["ngay"], o["khung"], o.get("chu_de", ""), o.get("loai", "CS"), o.get("so_chu_de"))
                        so_bai += 1
            finally:
                os.replace(duong, duong + ".da-nhap")
        return so_bai > 0, "Đã tạo %d ô bài cho tuần %s. %s" % (so_bai, tham_so["tu_ngay"], ghi_chu[:500])

    if loai == "so_lieu_kenh":
        import tong_quan
        ok, ghi_chu = _chay_claude(prompt_so_lieu_kenh(), TOOLS_DANG, dung_trinh_duyet=True, gioi_han_giay=1500)
        dem = tong_quan.nhap_so_lieu_moi()
        if dem is None:
            return False, "Chưa đọc được số liệu kênh. " + ghi_chu[:300]
        return True, "Đã cập nhật số liệu kênh và %d bài." % dem
    bai = kho.doc_bai(so)
    if bai is None:
        return False, "Không thấy bài %s" % so
    if loai in ("viet", "sua"):
        ghi_video = []
        if loai == "viet" and bai.get("nguon") == "sep":
            try:
                import video
                ghi_video = video.chuan_bi(so)
            except Exception as e:  # noqa: BLE001
                ghi_video = ["xử lý video lỗi: %s" % e]
            bai = kho.doc_bai(so)
        ok, ghi_chu = _chay_claude(prompt_viet(bai, tham_so.get("yeu_cau")), TOOLS_VIET, dung_trinh_duyet=True, an_cua_so=True)
        if so in _da_dung:
            _da_dung.discard(so)
            return False, "Đã dừng theo lệnh Sếp."
        bai = kho.doc_bai(so)
        if bai and bai.get("trang_thai") != "cho_duyet":
            kho.doi_trang_thai(so, "loi", "Claude chưa viết xong: " + ghi_chu[:300])
            return False, ghi_chu
        if ghi_video:
            ghi_chu += "\n⚠️ Video: " + "; ".join(ghi_video)
        if bai:
            them_hashtag_goc(bai)
            # Sếp chốt 20/12: lấy ảnh có sẵn trong bài BHX tham khảo, rồi vẽ sẵn ảnh slide để Sếp xem khi duyệt
            try:
                import lay_anh
                import ve_anh
                _, loi_anh = lay_anh.tai_anh_bai(so)
                if loi_anh:
                    ghi_chu += "\n⚠️ Ảnh: " + "; ".join(loi_anh)
                ve_anh.tao_anh(so)
            except Exception as e:  # noqa: BLE001
                kho.ghi_nhat_ky("claude.log", "lấy/vẽ ảnh bài %s lỗi: %s" % (so, e))
        return ok, ghi_chu
    if loai == "danh_gia":
        truoc = (bai.get("danh_gia") or {}).get("luc")
        ok, ghi_chu = _chay_claude(prompt_danh_gia(bai), TOOLS_DANG, dung_trinh_duyet=True, gioi_han_giay=900)
        sau = (kho.doc_bai(so) or {}).get("danh_gia") or {}
        return bool(sau.get("luc")) and sau.get("luc") != truoc, ghi_chu
    if loai == "huy_lich":
        ok, ghi_chu = _chay_claude(prompt_huy_lich(bai), TOOLS_DANG, dung_trinh_duyet=True, gioi_han_giay=1200)
        bai = kho.doc_bai(so)
        if bai and bai.get("trang_thai") == "dang_huy_lich":
            kho.doi_trang_thai(so, "loi", "Huỷ lịch chưa xong: " + ghi_chu[:300])
            return False, ghi_chu
        return bool(bai) and bai.get("trang_thai") == "cho_duyet", ghi_chu
    if loai == "dang_ngay":
        ok, ghi_chu = _chay_claude(prompt_dang_ngay(bai), TOOLS_DANG, dung_trinh_duyet=True, gioi_han_giay=1800)
        if so in _da_dung:
            _da_dung.discard(so)
        bai = kho.doc_bai(so)
        if bai and bai.get("trang_thai") == "dang_len_lich":
            kho.doi_trang_thai(so, "loi", "Đăng ngay chưa xong: " + ghi_chu[:300])
            return False, ghi_chu
        return bool(bai) and bai.get("trang_thai") == "da_dang", ghi_chu
    if loai in ("len_lich", "cap_nhat"):
        nhac = prompt_len_lich(bai) if loai == "len_lich" else prompt_cap_nhat(bai, tham_so.get("cu") or {})
        ok, ghi_chu = _chay_claude(nhac, TOOLS_DANG, dung_trinh_duyet=True, gioi_han_giay=1800)
        if so in _da_dung:
            _da_dung.discard(so)
            kho.doi_trang_thai(so, "cho_duyet", "Đã dừng lên lịch theo lệnh Sếp")
            return False, "Đã dừng theo lệnh Sếp."
        bai = kho.doc_bai(so)
        if bai and bai.get("trang_thai") == "dang_len_lich":
            kho.doi_trang_thai(so, "loi", "Lên lịch chưa xong: " + ghi_chu[:300])
            return False, ghi_chu
        return bool(bai) and bai.get("trang_thai") == "da_len_lich", ghi_chu
    return False, "Không rõ việc " + loai


def _vong_lap():
    while True:
        loai, so, tham_so = _hang_doi.get()
        _dang_chay["viec"] = {"loai": loai, "so": so}
        try:
            ok, ghi_chu = _xu_ly(loai, so, tham_so)
        except Exception as e:  # noqa: BLE001 - báo mọi lỗi về cho Sếp
            ok, ghi_chu = False, "Lỗi: %s" % e
            if so is not None:
                kho.doi_trang_thai(so, "loi", ghi_chu[:300])
        kho.ghi_nhat_ky("viec.log", "%s %s -> %s %s" % (loai, so, ok, ghi_chu[:300]))
        _dang_chay["viec"] = None
        for ham in _nghe:
            try:
                ham(loai, so, ok, ghi_chu, tham_so)
            except Exception as e:  # noqa: BLE001
                kho.ghi_nhat_ky("loi.log", "nghe: %s" % e)


def khoi_dong():
    threading.Thread(target=_vong_lap, daemon=True, name="claude").start()
