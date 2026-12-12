---
name: hom-nay-dang-gi
description: Dùng khi Sếp nhắn "hôm nay đăng gì", "bài sáng", "bài chiều", "viết bài" để viết trọn bộ bài ảnh slide cho TikTok và Facebook theo lịch tuần.
---

# Hôm nay đăng gì

## Bước 1: Xác định bài cần làm
1. Xem giờ hiện tại (giờ Việt Nam). Trước 6h00 → bài sáng hôm nay. Từ 6h00 đến trước 14h00 → bài chiều hôm nay. Sau 14h00 → bài sáng mai. Sếp nói rõ "bài sáng/chiều" thì theo Sếp.
2. Mở `lich/lich-tuan.md` lấy chủ đề của khung đó. Nếu lịch đã hết tuần → nhắc Sếp chạy "lên lịch tuần", tạm chọn 1 chủ đề phù hợp trong `ho-so/chu-de.md`.
3. Mở `so-theo-doi.md`: nếu chủ đề đã làm trong 14 ngày hoặc sản phẩm chính đã làm trong 7 ngày → đổi góc khác hoặc sản phẩm khác, báo Sếp.

## Bước 2: Lấy thông tin thật
- Bài deal, bài bán hàng: hỏi Sếp gửi ảnh poster khuyến mãi hoặc link tiếp thị. Nếu có công cụ trình duyệt, có thể xem trang khuyến mãi trên bachhoaxanh.com.
- Bài quán ngon, hậu trường: hỏi Sếp 2 đến 3 chi tiết thật (tên quán, món, giá, ảnh đã chụp).
- Không có thông tin thật thì không bịa. Viết khung bài, đánh dấu `[CẦN SẾP XÁC NHẬN]`.

## Bước 3: Viết bài (theo `ho-so/ho-so-thuong-hieu.md`)
Lưu vào `bai-viet/YYYY-MM-DD-sang.md` hoặc `bai-viet/YYYY-MM-DD-chieu.md` theo mẫu:

```markdown
# [Ngày] [Sáng 6h00 | Chiều 14h00]: [Tên chủ đề] ([CS|BH], chủ đề #)

## Móc câu (3 lựa chọn cho slide 1)
1. ...
2. ...
3. ...

## Slide (4 đến 7 slide)
| Slide | Chữ trên ảnh (ngắn, tối đa 12 chữ) | Ảnh gợi ý chụp / dùng |
|---|---|---|
| 1 | [móc câu] | ... |
| ... | ... | ... |
| cuối | Ghé Bách Hoá Xanh nhé khách iu / Link ở giỏ hàng | ... |

## Caption TikTok
(ngắn, 2 đến 4 dòng, có câu hỏi kéo bình luận, 4 đến 6 hashtag)

## Caption Facebook
(dài hơn, kể chuyện thân thiện như nói với bạn bè, 2 đến 3 hashtag)

## Link tiếp thị (chỉ bài BH)
- TikTok Shop: [link Sếp gửi]
- Shopee/Lazada: [link Sếp gửi]

## Bảng kiểm chứng
(theo `quy-tac/kiem-chung.md`)
```

## Bước 4: Lọc và kiểm
1. Chạy `quy-tac/bo-loc-van-mau.md` trên toàn bộ chữ, sửa hết cụm cấm.
2. Kiểm 2 luật cứng: không đối thủ, không doanh số cửa hàng.
3. Điền bảng kiểm chứng.

## Bước 5: Giao bài và ghi sổ
1. Đổi trạng thái trong `lich/lich-tuan.md` thành ✍️.
2. Thêm 1 dòng vào `so-theo-doi.md` (cột TikTok/Facebook để trống).
3. Trả lời Sếp ngắn: chủ đề, móc câu đề xuất, các mục ⚠️ cần Sếp xác nhận, và nhắc "duyệt xong nhắn **đăng đi**".
