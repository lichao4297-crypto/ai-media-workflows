#!/usr/bin/env bash
# Concat 0.2.13 重装脚本
# 用法：解压重装包后，在包目录里执行 sudo bash 重装脚本.sh
# 作用：装回 Concat，装好后自己验一遍版本和 50 个工具。
# 包里自带安装包就用包里的；包里没有安装包（仓库版）就从官方发布页下载，
# 下载完先对 SHA256，校验通过才装。
set -euo pipefail
PACK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEB="Concat-0.2.13-linux-x86_64.deb"
DEB_SHA="bf5204f000cdfa2a389a1c28a3c70ad4a1482b439280f36e5621ac319578dc87"
OFFICIAL_URL="https://github.com/jub0t/Concat/releases/download/v0.2.13/Concat-0.2.13-linux-x86_64.deb"

if [ "$(id -u)" != "0" ]; then
  echo "请用 root 权限运行：sudo bash 重装脚本.sh"
  exit 1
fi

echo "== 1/5 装依赖 =="
if [ -d "$PACK_DIR/安装包/依赖包" ]; then
  dpkg -i "$PACK_DIR/安装包/依赖包/libxcb-xkb1_1.15-1ubuntu2_amd64.deb" \
          "$PACK_DIR/安装包/依赖包/libxkbcommon-x11-0_1.6.0-1build1_amd64.deb" \
          "$PACK_DIR/安装包/依赖包/libatk1.0-0t64_2.52.0-1build1_amd64.deb" \
          "$PACK_DIR/安装包/依赖包/libatspi2.0-0t64_2.52.0-1build1_amd64.deb" \
          "$PACK_DIR/安装包/依赖包/libatk-bridge2.0-0t64_2.52.0-1build1_amd64.deb" \
          "$PACK_DIR/安装包/依赖包/libgtk-3-0t64_3.24.41-4ubuntu1.1_amd64.deb"
else
  echo "包里没有依赖包，改从系统软件源安装"
  apt-get update && apt-get install -y libxcb-xkb1 libxkbcommon-x11-0 libatk1.0-0t64 \
    libatspi2.0-0t64 libatk-bridge2.0-0t64 libgtk-3-0t64
fi

echo "== 2/5 装 Concat 主包 =="
DEB_PATH="$PACK_DIR/安装包/$DEB"
if [ ! -f "$DEB_PATH" ]; then
  echo "包里没有安装包，从官方发布页下载"
  curl -fL -o "/tmp/$DEB" "$OFFICIAL_URL"
  DEB_PATH="/tmp/$DEB"
fi
echo "$DEB_SHA  $DEB_PATH" | sha256sum -c -
dpkg -i "$DEB_PATH"

echo "== 3/5 装显卡驱动（导出必需）=="
if [ -f "$PACK_DIR/安装包/mesa-vulkan-drivers_25.2.8-0ubuntu0.24.04.5_amd64.deb" ]; then
  dpkg -i "$PACK_DIR/安装包/mesa-vulkan-drivers_25.2.8-0ubuntu0.24.04.5_amd64.deb"
else
  apt-get install -y mesa-vulkan-drivers || echo "警告：显卡驱动没装上，导出可能会失败，见使用说明"
fi

echo "== 4/5 把 libgtk-3 恢复回 1.3 版 =="
if [ -f "$PACK_DIR/安装包/依赖包/libgtk-3-0t64_3.24.41-4ubuntu1.3_amd64.deb" ]; then
  dpkg -i "$PACK_DIR/安装包/依赖包/libgtk-3-0t64_3.24.41-4ubuntu1.3_amd64.deb"
fi

echo "== 5/5 验证 =="
dpkg -l concat | tail -1
concat --version
python3 - "$PACK_DIR" <<'PYEOF'
import json, subprocess, sys
proc = subprocess.Popen(['/usr/bin/concat', '--mcp', 'headless'],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def send(o):
    proc.stdin.write(json.dumps(o) + "\n"); proc.stdin.flush()
send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "reinstall-check", "version": "1"}}})
while True:
    d = json.loads(proc.stdout.readline())
    if d.get("id") == 1:
        print("服务信息：", d["result"]["serverInfo"])
        break
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
while True:
    d = json.loads(proc.stdout.readline())
    if d.get("id") == 2:
        n = len(d["result"]["tools"])
        print(f"工具数量：{n} 个（应为 50 个）")
        assert n == 50, f"工具数量不对：{n}"
        break
send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "concat_version", "arguments": {}}})
while True:
    d = json.loads(proc.stdout.readline())
    if d.get("id") == 3:
        assert not d.get("result", {}).get("isError"), "concat_version 调用失败"
        print("concat_version 调用通过")
        break
proc.stdin.close(); proc.wait(timeout=10)
PYEOF

echo "== 模型检查 =="
MODEL_DIR="$HOME/.local/share/app.concat.editor"
MISSING=0
for sub in cutout-models tts-models whisper-models; do
  if [ ! -d "$MODEL_DIR/$sub" ]; then echo "缺：$sub 整个目录不在"; MISSING=1; fi
done
COUNT=$(find "$MODEL_DIR/cutout-models" "$MODEL_DIR/tts-models" "$MODEL_DIR/whisper-models" -type f 2>/dev/null | wc -l)
echo "已安装模型文件：$COUNT 个（应为 22 个）"
if [ "$COUNT" != "22" ]; then
  MISSING=1
  echo "模型不全。模型一般跟着家目录保留，换虚拟机不会丢；如果真的丢了，"
  echo "从官方模型发布页重新下载：https://github.com/jub0t/Concat/releases/tag/models-v1"
  echo "下载完按包里《校验清单》逐个对 SHA256。"
fi
if [ "$MISSING" = "0" ]; then echo "模型齐全。"; fi
echo "重装完成。"
