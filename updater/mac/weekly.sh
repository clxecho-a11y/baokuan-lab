#!/bin/bash
# 爆款標題與縮圖實驗室：每週在 Mac mini 上抓 YouTube 公開資料（不用 AI token）。
# n8n 用 Execute Command 節點每週日 06:00（美東）執行：  bash ~/baokuan-lab/updater/mac/weekly.sh
set -eo pipefail
REPO="${BAOKUAN_REPO:-$HOME/baokuan-lab}"
[ -d "$REPO/.git" ] || git clone https://github.com/clxecho-a11y/baokuan-lab.git "$REPO"
cd "$REPO"
git pull --ff-only -q
mkdir -p raw/thumbs
python3 -m pip install -q --user -U yt-dlp >/dev/null 2>&1 || true
python3 updater/mac/fetch_youtube.py | tee raw/fetch_log.txt
git add raw
git commit -qm "每週資料：YouTube 公開影片 $(date +%Y-%m-%d)" || exit 0
git push -q
echo "done"
