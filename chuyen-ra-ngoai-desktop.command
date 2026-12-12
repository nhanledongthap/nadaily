#!/bin/zsh
# Bấm đúp 1 lần: chuyển Na Daily ra ~/na-daily (ngoài Desktop, giống Na Work ở ~/bao-cao-bot)
# để chạy nền không cần cửa sổ Terminal. Trên Desktop/AI vẫn còn "Na Daily" (lối tắt trỏ tới ~/na-daily),
# mở ra thấy đầy đủ như cũ. Bản cũ được giữ lại ở ~/na-daily-ban-cu-<ngày>, không xoá gì.
set -e
NGUON="$(cd "$(dirname "$0")" && pwd -P)"
DICH="$HOME/na-daily"
CU="$HOME/na-daily-ban-cu-$(date +%Y%m%d-%H%M)"
LOI_TAT="$HOME/Desktop/AI/Na Daily"
PLIST="$HOME/Library/LaunchAgents/com.lenhandt.nadaily.plist"

if [ "$NGUON" = "$DICH" ]; then
  echo "Na Daily đã nằm ở $DICH rồi. Chạy cài tự động..."
  exec "$DICH/cai-chay-tu-dong.command"
fi

echo "1. Tắt Na Daily đang chạy..."
launchctl unload "$PLIST" 2>/dev/null || true
pkill -f "app/server.py" 2>/dev/null || true
sleep 1

echo "2. Chép Na Daily sang $DICH ..."
mkdir -p "$DICH"
rsync -a "$NGUON/" "$DICH/"

echo "3. Cất bản cũ vào $CU và tạo lối tắt trên Desktop..."
mv "$NGUON" "$CU"
ln -s "$DICH" "$LOI_TAT"

echo "4. Cài chạy nền tự động..."
chmod +x "$DICH"/*.command
"$DICH/cai-chay-tu-dong.command"
echo ""
echo "Bản cũ để ở: $CU (kiểm tra ổn vài ngày thì Sếp có thể xoá)."
