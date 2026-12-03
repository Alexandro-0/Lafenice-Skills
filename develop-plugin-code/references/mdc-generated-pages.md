# MDC generated pages 與歷史契約

本文件描述目前 repository 的生成基線，不是所有已部署版本的能力保證。使用者指定的互動需求優先於基線。只有遠端 API access 時，先 Generate Code，再讀回生成的 Registry source 與測試 endpoint；不要假設本機 skills 更新會同步部署端樣板。

## 生成來源與安全擴充

- `POST {ApiBase}/collection-config/generate-code`，body 為 `{"key":"orders","generate":{"data_management":true,"history":true}}`。`generate` 是 request 選項，不是 collection config 欄位。
- 後端每次讀取 `code_templates/mdc_api_template.py`、`metadata_collection_page.html`、`mdc_history_api_template.py`、`metadata_collection_history_page.html`，代入 collection/endpoint 後透過 Code Registry 儲存版本。
- HTML 載入 Registry 的 `metadata_collection_table`、`metadata_collection_modal`、`metadata_collection_floating_scroll`、`metadata_collection_file_preview` 共用模組。新頁面使用部署中實際的 helper 版本；產生頁面不等於更新 helper。
- 通用行為修改樣板；單一模組客製使用 Registry API。不要直接改 `services/generated/`、`generated_html/`、`generated_assets/`。
- 重產會取代 latest source。先備份並比對客製內容、route 與翻譯；不要為驗證樣板而直接重產使用者已有客製的頁面。

## 列表與導航基線

- 新增時，`type:string` 且 `unique:true` 的可寫欄位若缺值、空字串或純空白，由 API 依系統時區產生 `YYYYMMDD-0001`。計數器按 collection/欄位/日期原子遞增，跨 tenant 共用該欄位序列；超過四位自然擴展。保留手動值，PATCH 不重新取號；失敗可跳號。Modal 顯示留白自動產號提示，不攔截此欄位的空白新增。Counter 存於系統 `mdc_serial_counters`，不能因清空業務資料隨意重設。

- API 查詢使用日期、master context、搜尋及排序條件；頁面不傳 `limit` 或 `offset`。載入後本地分頁，分頁文字為英文。Core 仍有 50,000 筆讀取上限，不可宣稱無上限。
- 資料頁面以更新時間查詢；歷史頁面使用 `start` / `end` 查詢紀錄建立時間，初始最近 30 個日曆日、包含今天整天。歷史日期輸入與 epoch 轉換使用瀏覽器時區。重設恢復預設區間，返回保留使用者區間。
- 每個可讀 detail 各自一欄，以 relation 的 MDC/Language Pack 名稱為表頭。資料頁放在更新時間後；歷史頁放在紀錄建立時間後。
- 使用 `lafenice:navigate` 讓 App Shell 切換頁面，避免整頁刷新；breadcrumb 返回應保留頁碼、每頁筆數、搜尋/篩選、排序與水平/垂直捲動位置。
- 刷新保留原表格並顯示 loading，成功與失敗都清除 loading，不因取資料把列表位置歸零。
- 資料 row click 開啟編輯 modal。歷史 row：無 detail 開唯讀比較；一個 detail 直接進入；多個 detail 開選擇視窗。Row 上連結/按鈕及文字選取不觸發 row click。

## Modal 與顯示

- 沿用生成頁的 theme tokens、透明外層背景、寬版布局與手機版換行；不要把簡化 status page 或獨立 UI 展示頁當完整 MDC 模板。
- Modal 使用共用 helper 與資料頁的圓角、標題、內容捲動樣式。Overlay 訊息帶 `preserveBackground:true`，並處理 `lafenice:overlay:viewport` 保持背景 frame 位置；不以開關 modal 改變側邊欄收合狀態。
- 歷史 modal 僅顯示 `changes` 的 before/after，不提供寫入控制。選項顯示名稱，reference 使用 `reference_values`，file 使用預覽控制。
- Detail 歷史的 master 摘要顯示 API 提供的可讀欄位，沿用資料頁樣式。這是 master 當前資料，不代表該次歷史時間點的完整 master 快照。

## 歷史 API

```http
GET {ApiBase}/orders-api-history?start=<epoch_ms>&end=<epoch_ms>&operation=update
GET {ApiBase}/orders-api-history?document_id=<record_id>&sort=created_at&direction=desc
GET {ApiBase}/order-lines-api-history?master_field=order_id&master_id=<master_record_id>&start=<epoch_ms>&end=<epoch_ms>
```

API 支援 `document_id` 查詢，不代表每個生成 HTML 都會自動轉送 URL 的 `document_id`；如有此需求，先查生成 source 並測試。當前 detail HTML 會轉送 `master_field`、`master_id`，套用或重設一般篩選不能移除此關聯限制。

- `items` 包含紀錄識別、operation、document_id、時間、actor、可讀欄位的 `changes` / `written_fields`；不直接回傳 raw `original_data`、`payload`、`data_after`。
- `changes` 內含 `key`、`before`、`after`、`written`、`changed`。刪除的 before 取自原始資料，但仍限可讀欄位；新增的 before、刪除的 after 可為 null。
- `metadata.relations[].history_endpoint` 指向可讀 detail 的歷史頁；依實際回傳 endpoint 建連結，不猜測路由。
- `master_field` 必須是可讀 reference，且可讀其 master collection。篩選會比對歷史 before/after/payload 中的關聯，保留刪除與關聯異動紀錄；不只查目前仍存在的 detail。
- `master_context` 含 master 名稱、history endpoint、record_id/record_label、title_field、可讀且選入列表的 columns/item，以及 reference_values。不存在的 master 可保留 id，不能捏造快照。
- 初始化 seed 資料不一定有歷史。API 回傳空列表時，先確認是否曾透過正常 CRUD 寫入；不要捏造歷史紀錄或把空結果歸咎日期篩選。

自訂頁面的 endpoint 宣告沿用：

```html
<meta name="collection-history-api-endpoint" content="orders-api-history">
```

擴充時保留生成器的 collection/field access、tenant scope、reference 顯示與錯誤處理。驗收至少涵蓋不同 master 不混資料、多 detail 選擇、返回狀態、刪除前值、讀取受限欄位，以及手機版篩選按鈕與 modal。
