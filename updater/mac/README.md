# Mac mini 每週抓資料（不用 AI token）

## 一次設定
1. 打開「終端機」，貼這一行，按 Enter（會下載程式並試跑一次，約 10–20 分鐘）：

   `git clone https://github.com/clxecho-a11y/baokuan-lab.git ~/baokuan-lab; bash ~/baokuan-lab/updater/mac/weekly.sh`

   已經下載過的話，只要貼：`bash ~/baokuan-lab/updater/mac/weekly.sh`

   最後出現 `done` 就成功了。
2. 在 n8n 新增一個工作流：
   - **Schedule Trigger**：每週日 06:00（美東）。
   - **Execute Command**：`bash ~/baokuan-lab/updater/mac/weekly.sh`
   - 存檔並啟用。

   如果 n8n 沒有 Execute Command 節點，改在終端機貼這一行（效果一樣，每週日 06:00 自動跑）：

   `(crontab -l 2>/dev/null; echo "0 6 * * 0 /bin/bash -lc 'bash ~/baokuan-lab/updater/mac/weekly.sh' >> ~/baokuan-lab-weekly.log 2>&1") | crontab -`

## 它會做什麼
- 用 yt-dlp 讀 62 個頻道的「影片」「Shorts」「直播」頁（公開資料，不登入、不用 cookies）。
- Shorts 頁沒有觀看數，所以每頻道最新 60 支 Shorts 逐支補抓：每次最多 400 支、每支間隔 2.5 秒，各頻道輪流，看過的會記住，幾週內補齊。YouTube 如果要求驗證、或開始放慢（連續失敗 8 次），就停下來等下週，不繞過。
- 存成 `raw/youtube.json.gz`，下載縮圖牆要用的縮圖，推回 GitHub。
- Mac mini 跑完後，週日早上的雲端排程會接手重建網頁。
