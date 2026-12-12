#!/bin/zsh
# Bấm đúp để mở Na Daily. Nếu Na Daily đã chạy tự động thì chỉ mở trang web.
cd "$(dirname "$0")" || exit 1
[ -f cau-hinh.json ] || cp cau-hinh.mau.json cau-hinh.json
# Dùng gói Claude của Sếp, không qua cổng trung gian (giống Na Work).
unset ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN ANTHROPIC_DEFAULT_OPUS_MODEL ANTHROPIC_DEFAULT_SONNET_MODEL ANTHROPIC_DEFAULT_HAIKU_MODEL
export PATH="$HOME/.local/bin:$HOME/.bun/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if curl -s -m 2 http://localhost:3000/api/tong-quan >/dev/null 2>&1; then
  echo "Na Daily đang chạy sẵn (tự động). Mở trang web..."
  open "http://localhost:3000"
  exit 0
fi
echo "Đang mở Na Daily... (giữ cửa sổ này mở, đóng cửa sổ là tắt ứng dụng)"
( sleep 2; open "http://localhost:3000" ) &
exec caffeinate -i /usr/bin/python3 app/server.py
