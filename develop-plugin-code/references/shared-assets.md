# 共用 JavaScript 與 CSS

## 儲存前

沿用已驗證的 ApiBase 和單一認證方式。管理 API 需要權限，資源內容會公開，禁止放入金鑰、私有資料或需要授權才能查看的內容。受保護的資料由業務 API 驗證權限。

1. 查詢 `GET {ApiBase}/_code/modules/{module_key}` 和 `GET {ApiBase}/_code/modules/{module_key}/versions?include_content=true&sort=version&direction=desc&limit=1`。核對實際生效版本、plugin、group、GET 路由及引用頁面，保留原始內容和版本 ID。遇到權限錯誤先處理，不可當作新模組。
2. 每個資源使用獨立 module key。保留既有 endpoint，檢查名稱衝突。先以相容方式更新共用介面，再調整使用頁。禁止直接寫入生成目錄。
3. 對每個模組分別送出 `POST {ApiBase}/_code/modules/{module_key}/versions`，Content-Type 為 `application/json`。以下兩例分別使用 `sales_theme` 和 `sales_ui`，請替換成目標 Plugin 的資料與完整原始碼。

```json
{
  "code_type": "css", "plugin": "sales", "group": "sales",
  "message": "Add shared sales accent",
  "content": ".sales-page { --sales-accent: #24594b; }",
  "gateway": {"endpoint": "sales-theme", "plugin": "sales", "preserve_existing": true}
}
```

```json
{
  "code_type": "js", "plugin": "sales", "group": "sales",
  "message": "Initialize shared sales UI",
  "content": "document.querySelector('.sales-page')?.classList.add('sales-ready');",
  "gateway": {"endpoint": "sales-ui", "plugin": "sales", "preserve_existing": true}
}
```

一般資源自動註冊公開 GET，沒有 Code Pages 選單。明確指定 preserve_existing 可避免覆蓋既有路由，但不保證既有 handler 正確。若 plugin_routes_managed 為 true，路由由 Plugin 管理。儲存後讀回比對版本、UTF-8 內容及實際路由，不要直接覆寫衝突路由。

## HTML 引用及驗收

在每個需要資源的 iframe 文件 head 中引用。以下假設已確認 ApiBase 路徑是 /lafenice/api，請按照部署子路徑和實際 endpoint 替換。用頁面 class 限制樣式範圍，避免重複載入。

```html
<link rel="stylesheet" href="/lafenice/api/sales-theme">
<script defer src="/lafenice/api/sales-ui"></script>
```

- 不帶憑證及條件標頭 GET。確認 200、完整內容、text/css 或 application/javascript、nosniff 和 Cache-Control: no-cache。排除回傳登入頁或 SPA HTML 的情況。
- 支援 ETag 時，保留原值含引號。再次 GET 並帶 If-None-Match，未變更應回 304 且無本文。以原始 HTTP 回應驗證，瀏覽器可能合併快取結果。正常更新版本後帶舊標籤應回 200、新標籤和新內容。不要只為測試建立正式版本。
- 舊環境若無 ETag 或持續回 200，記錄實測差異，核對部署版本和代理設定，直接比對本文與 Registry。已知支援條件請求時，將異常列為待查。無須為 ETag 重建既有 wrapper。
- 在引用頁重新整理並確認樣式、互動及主控台，抽查其他共用頁。若需回復，先確認無其他人更新，再用保留的完整內容儲存新版本並重新驗收。
