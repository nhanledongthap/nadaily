# Đánh giá bài sau 24 giờ (ứng dụng tự giao, hoặc Sếp nhắn "đánh giá <số>")

> Giờ chạy tự động: 13h mỗi ngày, mốc 13h đầu tiên sau khi bài đủ 24 giờ (Sếp chốt 20/12). Đổi giờ bằng `"gio_danh_gia"` trong cau-hinh.json.

Mục tiêu: xem bài có hiệu quả không, rút ra điều cần chỉnh để bài sau hấp dẫn hơn. **Chỉ đọc**: không thích, không bình luận, không chia sẻ, không sửa bài.

## Bước 1. Lấy số liệu (Chrome của Sếp, mở tab mới, xong đóng tab)
- **TikTok:** TikTok Studio > Bài đăng (hoặc Phân tích). Tìm bài theo ngày giờ đăng và caption trong file bài. Ghi: lượt xem, thích, bình luận, chia sẻ, lưu; nếu có: thời gian xem TB / tỉ lệ xem hết, lượt nhấp sản phẩm (TikTok Shop). Lấy link bài.
- **Facebook:** trang nhanle.mt, tìm bài theo giờ đăng và caption. Ghi: cảm xúc, bình luận, chia sẻ (lượt xem nếu có). Lấy link bài.
- Đọc nhanh vài bình luận để biết khách hỏi gì (giá, chi nhánh, hạn...). Không chép tên/thông tin cá nhân người bình luận.
- Không tìm thấy bài trên trang nào → ghi `"chua_thay"` cho trang đó.

## Bước 2. So sánh
- So với trung bình các bài đã đánh giá trước (trường `danh_gia` trong `du-lieu/bai/*.json`).
- Chưa đủ 3 bài để so: so với mốc kênh trong `ho-so/ho-so-thuong-hieu.md` (bài nổi bật cũ: bánh trung thu 17,8K xem; mẹo mua hàng 5,5K; snack mua 5 tặng 5 4,4K).
- Xếp loại: **Tốt** (cao hơn TB rõ rệt) / **Trung bình** / **Yếu**.

## Bước 3. Nhận xét và đề xuất (ngắn, cụ thể, làm được ngay)
Xét: móc câu slide 1, chữ trên ảnh có dễ đọc không, số slide, deal có hấp dẫn không, giờ đăng, caption + câu hỏi cuối có kéo bình luận không, hashtag, nhạc nền, link tiếp thị.
- `diem_manh`: 1–3 ý.
- `can_chinh`: 1–3 ý.
- `goi_y_bai_sau`: 1–3 ý (chủ đề, kiểu móc câu, giờ, định dạng).
Không nhắc đối thủ, không nói doanh số/doanh thu cửa hàng. Không bịa số: không đọc được thì ghi `null`.

## Bước 4. Ghi kết quả
Trong file bài, thêm:
```json
"danh_gia": {
  "luc": "YYYY-MM-DD HH:MM",
  "tiktok": {"xem": 0, "thich": 0, "binh_luan": 0, "chia_se": 0, "luu": 0, "link": "..."},
  "facebook": {"cam_xuc": 0, "binh_luan": 0, "chia_se": 0, "link": "..."},
  "xep_loai": "Tốt | Trung bình | Yếu",
  "so_sanh": "1 câu so với trung bình",
  "diem_manh": [], "can_chinh": [], "goi_y_bai_sau": []
}
```
Bài đã thấy trên nền tảng thì đặt `trang_thai` = `da_dang` và `link_dang` = {"tiktok": "...", "facebook": "..."}.

## Bước 5. Cập nhật bài học
Thêm 1–3 bài học mới (không trùng ý cũ) vào `ho-so/bai-hoc.md`, dạng: `- (dd/mm, bài #N) <bài học ngắn>`. Người viết đọc file này trước khi viết bài mới.

## Cập nhật số liệu kênh (trang Tổng quan, Sếp duyệt 25/12/2026)
Ứng dụng tự giao mỗi ngày sau 13h (hoặc Sếp bấm "🔄 Cập nhật số liệu" trên trang Tổng quan). **Chỉ đọc.**
1. Đọc số người theo dõi hiện tại: TikTok @lenhan.bachhoaxanh (TikTok Studio hoặc trang hồ sơ) và Facebook nhanle.mt.
2. Với từng bài đã đăng trong 7 ngày (danh sách trong lời nhắc): đọc số liệu mới nhất như Bước 1 và link bài.
3. Ghi đúng 1 file `du-lieu/so-lieu-kenh-moi.json` theo mẫu trong lời nhắc (số nguyên, không đọc được thì null). Ứng dụng tự gộp vào `du-lieu/kenh.json` và trường `so_lieu_moi` của từng bài.
