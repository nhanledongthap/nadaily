---
name: dang-di
description: Dùng khi Sếp nhắn "đăng đi", "đăng bài" sau khi đã duyệt bài, để mở Chrome điền sẵn bài lên TikTok và Facebook cho Sếp tự bấm Đăng, rồi ghi sổ theo dõi.
---

# Đăng đi

**Nguyên tắc: em chuẩn bị, Sếp bấm Đăng.** Không bao giờ tự bấm nút Đăng/Post/Chia sẻ.

## Chuẩn bị
1. Lấy bài mới nhất có trạng thái ✍️ trong `lich/lich-tuan.md` (hoặc bài Sếp chỉ định) trong `bai-viet/`.
2. Nếu bảng kiểm chứng còn dòng ⚠️ → hỏi Sếp xác nhận trước, dừng lại.
3. Hỏi Sếp đường dẫn ảnh slide đã làm (trên máy) nếu chưa có.

## Đăng qua Chrome (Claude in Chrome, Chrome Sếp đã đăng nhập sẵn)
1. Mở tab mới.
2. **TikTok:** vào trang Tải lên (tiktok.com/tiktokstudio/upload), tải ảnh slide theo đúng thứ tự, dán Caption TikTok. Bài BH: gắn sản phẩm TikTok Shop theo link Sếp gửi nếu giao diện cho phép.
3. **Facebook:** vào facebook.com/nhanle.mt, bấm "Ảnh/video", tải ảnh, dán Caption Facebook. Chế độ: Công khai (hỏi Sếp nếu khác).
4. Có thể dùng chức năng **Lên lịch** của nền tảng cho đúng 5h30 / 14h00 nếu Sếp muốn đặt trước.
5. Dừng ở màn hình trước nút Đăng, chụp màn hình, nhắn Sếp: "Bài đã điền sẵn, Sếp kiểm tra rồi bấm Đăng nhé."
6. Gặp trang đăng nhập, mã xác minh, captcha → dừng, nhờ Sếp tự xử lý.

## Sau khi Sếp báo đã đăng
1. Lấy link bài trên TikTok và Facebook.
2. Cập nhật dòng tương ứng trong `so-theo-doi.md` (cột TikTok, Facebook).
3. Đổi trạng thái trong `lich/lich-tuan.md` thành ✅.

## Lên lịch tự động từ ứng dụng
Khi Sếp bấm **Duyệt** trong ứng dụng hoặc trên Telegram, ứng dụng giao việc này. Bấm Duyệt chính là Sếp đã duyệt nội dung (kể cả các mục ⚠️).
1. Trình duyệt là **Chrome của Sếp** (đã đăng nhập sẵn TikTok, Facebook), nối qua tiện ích "Playwright MCP Bridge". Luôn mở **tab mới** để làm, xong đóng tab đó; không đụng, không đóng tab khác của Sếp. Gặp trang đăng nhập, mã xác minh, captcha → dừng, ghi `loi: cần Sếp đăng nhập lại`. Không kết nối được tiện ích → ghi `loi: chưa nối được Chrome của Sếp (tiện ích Playwright MCP Bridge)`.
2. **TikTok:** vào tiktok.com/tiktokstudio/upload, chọn đăng ảnh, tải ảnh slide theo đúng thứ tự (đường dẫn tuyệt đối trong lời nhắc), dán caption TikTok + hashtag. Bài BH: thêm sản phẩm TikTok Shop theo link nếu giao diện cho phép. **Bài có link affiliate (`links` không rỗng): bật "Tiết lộ nội dung thương mại" (Content disclosure) → chọn "Nội dung có thương hiệu"/Branded content** (chính sách TikTok bắt buộc khi có hoa hồng). Bật **Lên lịch** đúng ngày giờ của bài, bấm nút Lên lịch (Schedule). Không bấm Đăng ngay.
3. **Facebook:** vào facebook.com/nhanle.mt, tạo bài Ảnh, tải ảnh, dán caption Facebook. Nếu có tuỳ chọn Lên lịch (chế độ chuyên nghiệp) thì hẹn đúng giờ. Nếu không có tuỳ chọn Lên lịch: **đóng bài, không đăng**, ghi `can_sep_dang` (ứng dụng sẽ nhắc Sếp qua Telegram lúc tới giờ).
4. Ghi kết quả vào file bài: `len_lich` cho từng trang và `trang_thai` (`da_len_lich` hoặc `loi`).
5. Ảnh chưa có (slide không có trường `anh`) → không lên lịch, ghi `loi: chưa có ảnh slide, Sếp bấm Tạo ảnh slide`.

## Đăng ngay bài Sếp gửi thêm (Sếp chốt 20/12/2026)
Chỉ dùng cho bài có `"nguon": "sep"` và `"cach_dang": "ngay"` (Sếp đã bấm Đăng ngay khi duyệt).
- Làm như phần Lên lịch, nhưng ở bước cuối chọn **Đăng / Post ngay**, không hẹn giờ. TikTok gắn nhạc như mục Nhạc nền.
- Trước khi bấm, xem trang đã có bài này chưa (cùng caption trong 1 giờ qua) để không đăng 2 lần. Mỗi trang đúng 1 lần.
- Đăng xong lấy link bài ghi vào `link_dang`, `trang_thai` = `da_dang`. Lỗi trang nào ghi `loi: lý do` cho trang đó.

## Bài video (Sếp chốt 21/12/2026)
Bài có `"dang": "video"` và trường `video`:
- Tải lên đúng 1 file video (đường dẫn tuyệt đối trong lời nhắc), không dùng ảnh slide.
- **TikTok:** đăng dạng video, **giữ âm thanh gốc**, không gắn nhạc nền (bỏ qua mục Nhạc nền). Có link affiliate thì vẫn bật Tiết lộ nội dung thương mại như bài ảnh.
- **Facebook:** tạo bài có video trên trang cá nhân. Nếu chỉ có lựa chọn Thước phim (Reels) thì dùng Thước phim. Lên lịch / Đăng ngay như bài ảnh.
- Video lớn tải lên lâu: chờ thanh tải lên chạy xong mới bấm Lên lịch / Đăng.

## Trang bị bỏ qua (an toàn TikTok, 29/12/2026)
Lời nhắc ghi "KHÔNG ĐĂNG tiktok: <lý do>" thì không mở TikTok, ghi `len_lich.tiktok = "bo_qua"`, vẫn đăng/hẹn Facebook bình thường và coi là không lỗi.

## Nhạc nền (Sếp yêu cầu 13/12/2026)
- **TikTok:** mọi bài ảnh đều gắn nhạc nền khi Lên lịch. Trong trình soạn bài của TikTok Studio, mở mục **Âm thanh / Thêm âm thanh**, chọn trong thư viện **Âm thanh thương mại** (Commercial Music Library, được phép dùng cho nội dung bán hàng, gắn link tiếp thị):
  - **Không lời** (instrumental), tiết tấu vui, sáng, hợp đi chợ / deal: pop nhẹ, lo-fi, acoustic, ukulele, upbeat. Tránh nhạc buồn, nhạc có lời, nhạc trend có bản quyền.
  - Bài có link tiếp thị / TikTok Shop: **bắt buộc** chỉ dùng Âm thanh thương mại.
  - Trường `nhac_nen` trong file bài có ghi thì ưu tiên tìm đúng bài/kiểu nhạc đó trong thư viện thương mại; không có trong thư viện thương mại thì chọn bài không lời gần giống, ghi chú lại.
  - Âm lượng nhạc vừa phải (mặc định của TikTok là được). Đổi bài nhạc giữa các ngày để không lặp quá nhiều.
  - Ghi tên nhạc đã gắn vào `nhac_da_chon` = {"tiktok": "Tên bài – tác giả"}.
  - Không tìm được mục nhạc hoặc lỗi: vẫn Lên lịch bài, ghi `nhac_da_chon.tiktok` = "chưa gắn được: lý do".
- **Facebook (trang cá nhân, bản web):** bài ảnh không có chức năng gắn nhạc trên web. Không gắn, ghi `nhac_da_chon.facebook` = "web không hỗ trợ".

## Huỷ lịch (khi Sếp bấm "Huỷ lịch")
1. Dùng Chrome của Sếp (tab mới, xong đóng tab), như phần trên.
2. TikTok Studio > Bài đăng: tìm bài **đã lên lịch** có giờ hẹn và caption khớp file bài → Xoá.
3. Facebook: trang cá nhân > Quản lý bài viết / Bài viết đã lên lịch: tìm bài khớp giờ hẹn và caption → Xoá.
4. Chỉ xoá đúng bài hẹn giờ đó. Không xoá bài đã đăng, không đụng bài khác. Không thấy thì ghi `khong_thay`.
5. Ghi `len_lich` từng trang (`da_huy` / `khong_thay` / `loi: ...`), `trang_thai` = `cho_duyet` nếu không còn lịch, ngược lại `loi`.

## Cập nhật bài đã hẹn giờ (khi Sếp sửa nội dung hoặc đổi lịch)
1. Dùng Chrome của Sếp (tab mới, xong đóng tab).
2. Tìm đúng bài đang hẹn giờ theo **giờ hẹn cũ** và caption.
3. Sửa cho khớp bản mới trong file bài: caption, ảnh, giờ hẹn mới.
4. Nền tảng không cho sửa phần cần đổi (thường là ảnh) → xoá bài hẹn cũ, rồi Lên lịch lại bằng bản mới đúng giờ mới. Không bấm Đăng ngay.
5. Ghi `len_lich` từng trang, `trang_thai` = `da_len_lich` nếu ổn, ngược lại `loi`.
