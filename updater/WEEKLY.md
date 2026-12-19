# 爆款標題與縮圖實驗室：每週更新步驟

所有時間皆為美東時間（ET）。網頁：https://clxecho-a11y.github.io/baokuan-lab/ ，庫：clxecho-a11y/baokuan-lab（main）。

每週分兩段：
1. **週日 06:00，Mac mini（不用 AI token）**：n8n 跑 `updater/mac/weekly.sh`，用 yt-dlp 抓 62 個頻道近半年的公開影片（不登入、不用 cookies），寫進 `raw/youtube.json.gz`，下載縮圖牆要用的縮圖到 `raw/thumbs/`，推回 GitHub。設定方法見 `updater/mac/README.md`。
2. **週日 09:00 以後，雲端排程（Claude）**（Mac mini 這段會逐支補抓 Shorts 觀看數，大約要跑 1–1.5 小時）：照下面步驟重建網頁並推上 GitHub。

## 雲端排程步驟（給沒看過之前對話的 session）

0. 用 `add_repo` 加 `clxecho-a11y/baokuan-lab`（access: push），clone 到工作資料夾，下面都在庫根目錄執行。全程用中文回報。不要動這個庫以外的東西。
1. **確認 Mac mini 有抓到資料**：
   `python3 -c "import gzip,json;print(json.load(gzip.open('raw/youtube.json.gz','rt'))['fetched_at'])"`
   如果檔案不存在，或 `fetched_at` 比現在早超過 3 天：不要重建，回報「Mac mini 這週沒抓到 YouTube 資料，網頁維持上週版本」，然後結束。
   看 `raw/fetch_log.txt` 最後幾行，有 `NO VIDEOS for:` 的頻道寫進回報。
2. **（有權限才做）YouTube Studio 點擊率**：用 echo.cheng@genesiskx.com 帳號的 **Google Drive 連接器**（帳號寫在工具說明的「Account address」）讀 `1dOKhPhnjLCLZeykKPVJBGR249ffE8Z-qw3mEZQvFGqg`（縮略圖點擊率數據2）。**只讀，不改、不分享、不複製這張表。** Google Sheets 連接器開不了這張表，不要用。
   - 呼叫那個 Drive 連接器的 `download_file_content`，`fileId` 填上面的 ID，`exportMimeType` 填 `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`（整本 xlsx，含所有分頁）。回傳是 base64：如果工具結果被存成檔案，就用那個檔案路徑；如果直接顯示在回覆裡，把整段 base64 寫進 `/tmp/studio.b64`。
   - 跑 `python3 updater/studio_from_xlsx.py <上一步的檔案> /tmp/studio_new.json`。這支程式只讀 C、E、F、O、P、R 欄（Video ID、發布日、Views、Impressions、CTR(%)、Content Type），**不碰 M、N 欄（收益、RPM）**；表頭對不上的分頁會跳過並列出來，跳過的分頁寫進回報。
   - 再跑 `python3 updater/add_studio.py /tmp/studio_new.json`，然後刪掉下載檔和 `/tmp/studio_new.json`（`rm -f /tmp/studio.b64 /tmp/studio_new.json` 和工具存的那個檔案）。
   - 找不到這個連接器、下載失敗（not found／權限不足）、或程式讀到 0 列：跳過這步，回報「點擊率資料沒更新」和原因。不要改用瀏覽器或別的方式開這張表。
   - 備用：如果 xlsx 下載不行但 `read_file_content` 讀得到，可以從它的文字裡只抄每列的 Video ID、發布日、Views、Impressions、CTR、Content Type，組成 `{"分頁名":[[Video ID, 發布日, Views, Impressions, CTR, Content Type],...]}` 存成 `/tmp/studio_new.json` 再跑 `add_studio.py`。收益、RPM 一律不抄、不寫進任何檔案或回報。
3. **競品表**：用 Google Sheets 連接器讀 `1ZjorrQUL8nQ3wgAyey4W079_oTGjHK5lk3LG4pj0TkI`（競爭頻道）。表上有、但 `data/meta.json` 的 chans 裡沒有的競品頻道，寫進回報（新頻道要人工加頻道 ID，這一步不自動加）。
4. **縮圖字**：跑 `python3 updater/build.py --missing`，會列出還沒有縮圖字的縮圖檔。逐張用 Read 工具看圖，把圖上的大字照抄（繁體、用字照圖，行與行之間用「／」連起來，例：`張又俠倒台／軍權落誰手？`），寫進 `updater/thumbtext.json`（`{"影片ID":"縮圖字"}`）。圖上沒有字就寫 `（無字縮圖）`。
5. **重建**：`python3 updater/build.py`。如果印出 `STOP:`，代表 Mac mini 的資料不完整，網頁不動，照實回報後結束（需要 Pillow：`pip install pillow`；需要 node）。
6. **測試**：`npm i --prefix /tmp/jt jsdom@24 >/dev/null && NODE_PATH=/tmp/jt/node_modules node updater/test.js`。最後一行要是 `PASS`；不是的話不要推，回報失敗訊息。
7. **推上 GitHub**：
   `git add data sprites updater/thumbtext.json updater/sources && git commit -m "每週更新 $(date +%F)" && git push`
   GitHub Pages 1–2 分鐘後會顯示新版。
8. **（可選）同步 Claude 私人頁面**：artifact slug `9197b4ed-f710-4bd8-94e3-b7b7d30fbbe9`。先 `list_files`，再用 `publish_files` 送 `index.html`、`features.js`、`data/*.json`、`sprites/g*.jpg`（mode `replace`，路徑照庫裡的相對路徑）。
9. **回報**（中文，3 句以內）：資料日期、影片數、這週新出現的爆款前 3 名（頻道＋標題＋倍數）、點擊率資料有沒有更新、有沒有頻道抓不到。

## 檔案說明
- `updater/common.py`：計算倍數、爆款、縮圖牆選片（Mac 和雲端共用）。
- `updater/mac/fetch_youtube.py`、`updater/mac/weekly.sh`：Mac mini 抓公開資料。
- `updater/build.py`：產生 `data/rows.json`、`data/meta.json`、`data/internal.json`、`sprites/`。
- `updater/studio_from_xlsx.py`：把下載的點擊率表（xlsx）轉成 add_studio 要的格式，只讀點擊率相關欄位。
- `updater/add_studio.py`：把 Studio 點擊率合併進 `updater/sources/studio.csv`（不含收益、RPM）。
- `updater/thumbtext.json`：縮圖字（每週只補新的）。
- 點擊率門檻（`data/internal.json` 的 thresh、thrS）來自門檻表 2026-12-05 重算版，目前不自動更新。
