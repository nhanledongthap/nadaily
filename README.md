# Na Daily

Bộ trợ lý làm nội dung mỗi ngày cho kênh **Le Nhan - BHX** (TikTok @lenhan.bachhoaxanh, Facebook nhanle.mt).

## Ứng dụng quản trị kênh
Bấm đúp `chay-ung-dung.command` rồi mở http://localhost:3000. Lịch đăng, danh sách bài, xem chi tiết, Duyệt / Sửa / Từ chối, tự hẹn giờ lên TikTok và Facebook, điều khiển qua bot Telegram **Na Daily**. Cài đặt lần đầu: xem `HUONG-DAN-CAI-DAT.md`.

## Dùng bằng lời nhắn với Claude
1. Mở thư mục này bằng Claude (Claude Code hoặc Claude desktop).
2. Nhắn một trong 4 lệnh:
   - **hôm nay đăng gì**: viết trọn bộ bài ảnh slide + caption TikTok/Facebook.
   - **lên lịch tuần**: lập lịch 7 ngày, 2 bài/ngày (5h30, 14h00).
   - **đăng đi**: mở Chrome điền sẵn bài, Sếp tự bấm Đăng.
   - **báo cáo kênh**: xem view tuần qua và đề xuất.

## Thư mục
- `CLAUDE.md`: luật chung cho trợ lý.
- `ho-so/`: hồ sơ thương hiệu, 25 chủ đề theo 6 góc độ.
- `lich/lich-tuan.md`: lịch tuần hiện tại.
- `so-theo-doi.md`: sổ theo dõi chống trùng chủ đề.
- `quy-tac/`: bộ lọc văn mẫu và bảng kiểm chứng.
- `app/`: mã nguồn ứng dụng (Python, không cần cài thêm thư viện).
- `du-lieu/`: bài đăng (`bai/`), ảnh (`anh/`), danh sách trang (`trang.json`).
- `cau-hinh.mau.json`: mẫu cấu hình; bản thật `cau-hinh.json` chứa token Telegram, không đưa lên git.
- `quy-trinh/`: 4 quy trình ứng với 4 lệnh.
