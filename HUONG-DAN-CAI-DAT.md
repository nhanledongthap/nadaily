# Hướng dẫn cài đặt ứng dụng Na Daily

Làm 1 lần, khoảng 15 phút. Mở **Terminal** (Cmd + Space, gõ "Terminal").

## 1. Kiểm tra máy có đủ công cụ
Gõ từng dòng trong Terminal:

| Gõ | Thấy số phiên bản là được | Chưa có thì |
|---|---|---|
| `python3 --version` | Python 3.9 trở lên | máy hỏi cài "Command Line Tools" thì bấm Cài đặt |
| `node -v` | v18 trở lên | tải bản LTS ở nodejs.org rồi cài |
| `claude --version` | có số phiên bản | `npm install -g @anthropic-ai/claude-code`, rồi gõ `claude` và đăng nhập tài khoản Claude 1 lần |

Cần có Google Chrome trong thư mục Ứng dụng.

## 2. Mở ứng dụng
1. Vào thư mục `Desktop/AI/Na Daily`, bấm đúp **`chay-ung-dung.command`**.
   - macOS chặn: chuột phải vào file > Mở > Mở.
   - Báo không có quyền chạy: gõ trong Terminal `chmod +x ~/Desktop/AI/Na\ Daily/chay-ung-dung.command` rồi bấm đúp lại.
2. Chrome tự mở **http://localhost:3000**. Cửa sổ Terminal phải để mở; đóng nó là tắt ứng dụng.

## 2b. Cho Na Daily tự chạy khi mở máy (khuyên dùng)
Bấm đúp **`cai-chay-tu-dong.command`** 1 lần. Na Daily chạy nền (giống Na Work), không cần giữ cửa sổ Terminal, tự bật lại khi mở máy hoặc khi bị lỗi.
- Nếu macOS chặn chạy nền trong Desktop, file tự chuyển sang cách 2: mỗi lần đăng nhập máy tự mở 1 cửa sổ Terminal Na Daily.
- Gỡ: bấm đúp `tat-chay-tu-dong.command`. Nhật ký: `~/Library/Logs/nadaily/`.
- Sửa `cau-hinh.json` xong thì bấm đúp `cai-chay-tu-dong.command` lại để áp dụng.

## 3. Nối ứng dụng với Chrome của Sếp (1 lần)
Ứng dụng dùng thẳng Chrome Sếp đang mở (đã đăng nhập TikTok, Facebook), không mở Chrome mới.
1. Cài Node.js bản LTS từ https://nodejs.org (nếu chưa có).
2. Trong Chrome chính, cài tiện ích **Playwright MCP Bridge** từ Chrome Web Store.
3. Bấm biểu tượng tiện ích, chép **token** hiện ra, dán vào `cau-hinh.json` ở dòng `"playwright_token": "..."`. Có token thì ứng dụng khỏi hỏi cho phép mỗi lần.
4. Khi ứng dụng làm việc, Chrome sẽ mở thêm tab mới; Sếp để nguyên, làm xong tab tự đóng.

## 4. Tạo bot Telegram "Na Daily"
1. Trên Telegram, mở **@BotFather**, gửi `/newbot`.
2. Tên hiển thị: `Na Daily`. Username: ví dụ `NaDaily_BHX_bot` (phải kết thúc bằng `bot`).
3. BotFather gửi lại **token** (dãy dạng `123456:ABC...`). Không gửi token này cho ai, kể cả qua chat với Claude.
4. Gửi `/setprivacy` cho BotFather, chọn bot, chọn **Enable** (bot chỉ đọc tin có tag @bot, không đọc tin khác trong nhóm).
5. Thêm bot vào nhóm Telegram của Sếp.
6. Mở file `cau-hinh.json` trong thư mục Na Daily (bằng TextEdit), sửa:
   ```json
   "telegram": { "bat": true, "token": "DÁN_TOKEN_VÀO_ĐÂY", "nhom_cho_phep": [], "nguoi_cho_phep": [] }
   ```
7. Tắt ứng dụng (đóng cửa sổ Terminal) và bấm đúp `chay-ung-dung.command` lại.
8. Trong nhóm gõ `@NaDaily_BHX_bot id`. Bot trả về **mã nhóm** (số âm) và **mã của Sếp**.
9. Điền vào `cau-hinh.json`, ví dụ `"nhom_cho_phep": [-1001234567890], "nguoi_cho_phep": [123456789]`, rồi mở lại ứng dụng.
   Chỉ nhóm và người có trong danh sách mới ra lệnh được.

## 5. Giữ máy thức để đăng đúng giờ
- Cắm sạc, không gập máy lúc 6h và 14h.
- Cài đặt hệ thống > Pin (hoặc Năng lượng) > bật **Ngăn máy tự động ngủ khi tắt màn hình** khi cắm sạc.
- Ứng dụng đã tự giữ máy thức khi đang chạy.

## 6. Dùng hằng ngày
1. Trên lịch, bấm vào ô bài > **Nhờ Claude viết** (hoặc trên Telegram tag bot: `hôm nay đăng gì`).
2. Bài chuyển **Chờ duyệt**, Telegram gửi bản xem trước kèm nút.
3. Mở bài, tải poster/ảnh nền cho từng slide (Sửa tay > Ảnh nền), Lưu, rồi bấm **Tạo ảnh slide**.
4. Bấm **Duyệt** (trên ứng dụng hoặc nút trên Telegram). Claude mở Chrome riêng, đưa bài lên **lịch hẹn giờ** TikTok và Facebook.
5. Tới giờ, nền tảng tự đăng. Telegram nhắc Sếp kiểm tra. Facebook nào không hẹn giờ được thì bot báo để Sếp bấm đăng tay.
6. Bấm **Đã đăng** để ghi sổ.

## 7. Lỗi thường gặp
| Hiện tượng | Cách xử lý |
|---|---|
| Bài báo **Lỗi** khi lên lịch | Mở bài xem "Kết quả hẹn giờ". Thường do Chrome chưa mở, hết đăng nhập, hoặc tiện ích Playwright MCP Bridge chưa bật: mở Chrome, đăng nhập lại, rồi bấm Lên lịch lại |
| Telegram không trả lời | Kiểm tra `cau-hinh.json` (bat = true, token đúng), mở lại ứng dụng. Gõ có tag `@tên_bot` |
| Claude viết mãi không xong | Xem file `du-lieu/nhat-ky/claude.log`. Kiểm tra `claude --version` trong Terminal |
| Không mở được localhost:3000 | Cửa sổ Terminal của ứng dụng đã bị đóng: bấm đúp `chay-ung-dung.command` lại |

## Làm việc qua Telegram khi không ngồi máy
Máy Mac ở nhà chỉ cần bật và có mạng. Trong nhóm Na Daily:
- **Gửi ảnh** kèm chú thích `15` → ảnh thành nền slide trống kế tiếp của bài 15 (`15 2` = slide 2). Gửi nhiều ảnh một lần cũng được.
- `@NaDaily_bot ảnh 15` → các ảnh gửi sau lần lượt thành nền slide 1, 2, 3…
- `@NaDaily_bot chữ 15 2 nội dung mới` → đổi chữ slide 2.
- `@NaDaily_bot thêm slide 15 nội dung` / `@NaDaily_bot xoá slide 15 3`
- `@NaDaily_bot tạo ảnh 15` → em làm ảnh slide và gửi Sếp xem trong nhóm.
- `@NaDaily_bot duyệt 15` (hoặc nút ✅ Duyệt) → nếu chưa có ảnh, em tự tạo ảnh rồi hẹn giờ.
- `@NaDaily_bot sửa 15 ...` → nhờ Claude viết lại theo ý Sếp.

## Mở ứng dụng từ iPhone/iPad (Tailscale, mạng riêng của Sếp)
1. Máy Mac: cài **Tailscale** (https://tailscale.com/download/mac), đăng nhập bằng tài khoản Google của Sếp.
2. iPhone/iPad: cài **Tailscale** từ App Store, đăng nhập **cùng tài khoản**, bật kết nối.
3. Máy Mac, mở Terminal, chạy 1 lần: `tailscale serve --bg 3000`
   (nếu báo không có lệnh `tailscale`: mở Tailscale trên thanh menu > Settings > **Install CLI**, rồi chạy lại). Lần đầu có thể hiện link để bật HTTPS: Sếp mở link, bấm Enable.
4. Lệnh sẽ in ra link dạng `https://ten-may.xxxx.ts.net`. Mở link đó trên iPhone/iPad (nhớ bật Tailscale) và "Thêm vào MH chính".
Chỉ thiết bị đăng nhập Tailscale của Sếp mới mở được link này.

