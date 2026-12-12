#!/bin/zsh
# Gỡ chế độ tự chạy của Na Daily.
PLIST="$HOME/Library/LaunchAgents/com.lenhandt.nadaily.plist"
launchctl unload "$PLIST" 2>/dev/null
rm -f "$PLIST"
echo "✅ Đã tắt tự chạy Na Daily. Muốn mở tay: bấm đúp chay-ung-dung.command"
