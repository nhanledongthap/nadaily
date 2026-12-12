#!/bin/zsh
# Bấm đúp 1 lần: Na Daily tự chạy nền mỗi khi mở máy (launchd, giống Na Work).
# Không cần mở cửa sổ Terminal nữa. Gỡ: bấm đúp tat-chay-tu-dong.command
THU_MUC="$(cd "$(dirname "$0")" && pwd -P)"
NHAN="com.lenhandt.nadaily"
PLIST="$HOME/Library/LaunchAgents/$NHAN.plist"
NHAT_KY="$HOME/Library/Logs/nadaily"
DUONG_PATH="$HOME/.local/bin:$HOME/.bun/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
mkdir -p "$HOME/Library/LaunchAgents" "$NHAT_KY"
[ -f "$THU_MUC/cau-hinh.json" ] || cp "$THU_MUC/cau-hinh.mau.json" "$THU_MUC/cau-hinh.json"

echo "1. Tắt Na Daily đang chạy (nếu có)..."
launchctl unload "$PLIST" 2>/dev/null
pkill -f "$THU_MUC/app/server.py" 2>/dev/null
pkill -f "python3 app/server.py" 2>/dev/null
sleep 1

viet_plist_nen() {
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$NHAN</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/caffeinate</string><string>-i</string>
    <string>/usr/bin/python3</string><string>$THU_MUC/app/server.py</string>
  </array>
  <key>WorkingDirectory</key><string>$THU_MUC</string>
  <key>EnvironmentVariables</key>
  <dict><key>PATH</key><string>$DUONG_PATH</string><key>HOME</key><string>$HOME</string><key>LANG</key><string>en_US.UTF-8</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$NHAT_KY/out.log</string>
  <key>StandardErrorPath</key><string>$NHAT_KY/err.log</string>
</dict>
</plist>
PL
}

viet_plist_terminal() {
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$NHAN</string>
  <key>ProgramArguments</key>
  <array><string>/usr/bin/open</string><string>-a</string><string>Terminal</string><string>$THU_MUC/chay-ung-dung.command</string></array>
  <key>RunAtLoad</key><true/>
  <key>StandardErrorPath</key><string>$NHAT_KY/err.log</string>
</dict>
</plist>
PL
}

echo "2. Cài chạy nền tự động..."
: > "$NHAT_KY/err.log"
viet_plist_nen
launchctl load "$PLIST"
for i in 1 2 3 4 5 6 7 8; do
  sleep 2
  curl -s -m 2 http://localhost:3000/api/tong-quan >/dev/null 2>&1 && break
done

if curl -s -m 2 http://localhost:3000/api/tong-quan >/dev/null 2>&1; then
  echo ""
  echo "✅ XONG. Na Daily đang chạy nền và sẽ tự chạy mỗi khi mở máy."
  echo "   Trang web: http://localhost:3000  ·  Nhật ký: $NHAT_KY"
  echo "   Kiểm tra: launchctl list | grep nadaily"
  open "http://localhost:3000"
else
  echo ""
  echo "⚠️  macOS chặn chạy nền trong thư mục Desktop:"
  tail -5 "$NHAT_KY/err.log"
  echo "→ Chuyển sang cách 2: mỗi lần mở máy tự bật cửa sổ Terminal Na Daily."
  launchctl unload "$PLIST" 2>/dev/null
  viet_plist_terminal
  launchctl load "$PLIST"
  echo "✅ Đã cài cách 2. Cửa sổ Na Daily sẽ tự mở mỗi khi đăng nhập máy (đừng đóng nó)."
fi
echo ""
echo "Có thể đóng cửa sổ này."
