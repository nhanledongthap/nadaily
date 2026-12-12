#!/bin/bash
# Bấm đúp file này để mở ứng dụng Na Daily.
cd "$(dirname "$0")" || exit 1
[ -f cau-hinh.json ] || cp cau-hinh.mau.json cau-hinh.json
echo "Đang mở Na Daily... (giữ cửa sổ này mở, đóng cửa sổ là tắt ứng dụng)"
( sleep 2; open "http://localhost:3000" ) &
# caffeinate -i: giữ máy không ngủ khi ứng dụng đang chạy, để đăng đúng giờ.
exec caffeinate -i python3 app/server.py
