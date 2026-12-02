# UTF-8 文字契約

適用於本套 skills 的文字檔、程式碼、Language Pack、metadata、設定與搬移；不改變既有授權、活動追蹤或 Code Registry 流程。

## 本機與 shell 邊界

- 新文字檔使用 UTF-8，預設不含 BOM。Python 明確使用 `encoding="utf-8"`；讀取允許 BOM 的外部 JSON 可使用 `utf-8-sig`。不要猜測舊檔編碼並覆寫原檔；先保留原始 bytes，確認來源編碼後才轉換。
- Windows 的 PowerShell、Python 和終端可能各用不同編碼。Python 命令使用 `python -X utf8 script.py`，需要管線時同時確認輸出端是 UTF-8；只改 console code page 不足以保證 stdin/stdout 一致。
- 含中文的 Python 程式先存為 UTF-8 檔案再執行，不將 source 透過 here-string 管線送進 `python -`。UTF-8 啟動參數仍不能修復上游已變成問號的內容。
- PowerShell 讀取用 `Get-Content -Raw -Encoding UTF8`。跨 Windows PowerShell 5.1/PowerShell 7 的無 BOM 寫入使用 `[IO.File]::WriteAllText($Path, $Text, [Text.UTF8Encoding]::new($false, $true))`；不要依賴 `>`、`Out-File` 或 `Set-Content` 的預設編碼。含非 ASCII 的 `.ps1` 若必須由 Windows PowerShell 5.1 直接執行，可使用 UTF-8 BOM，並明確記錄此例外。
- 解碼用 strict/fatal；不得以 `errors="ignore"`、`errors="replace"` 或刪除可疑字元來讓驗證通過。若看到 `�`、意外問號或疑似亂碼，先確認原始 bytes／原文，不能把所有問號當作損壞，也不要自動反向轉碼既有內容。

## JSON/API 傳輸

沿用已驗證的 API base、認證與活動追蹤 wrapper。不要另建繞過追蹤的 HTTP 通道。

```powershell
$json = $payload | ConvertTo-Json -Depth 40
$bodyBytes = [Text.UTF8Encoding]::new($false, $true).GetBytes($json)
# 在既有已授權請求流程內使用這些參數；PATCH 同理。
Invoke-RestMethod -Uri $Uri -Method Post -Headers $Headers `
  -ContentType "application/json; charset=utf-8" -Body $bodyBytes
```

Node fetch 的字串 body 本來就是 UTF-8，不能把「缺 charset」一概判為亂碼。可用隨附 `scripts/utf8_text.mjs` 的 `encodeJsonBody` 與 `decodeJsonBytes` 統一嚴格處理：透過既有 wrapper 傳送 bytes，將 response 的 `arrayBuffer()` 交給嚴格 JSON 解碼。不要先用容錯解碼的 `.text()` 再檢查 bytes。合法 JSON 的 `\uXXXX` escape 不是亂碼；比較 JSON 解析後的欄位。

## 寫入前後驗收

1. 寫入前保存原文／必要備份於專案允許的位置；正式程式碼仍經 Code Registry API，禁止直接編輯 generated 目錄。
2. 寫入後讀回該次保存的版本，逐字比較 `content`；可用 `assertTextRoundTrip` 或原文／讀回文字的 UTF-8 SHA-256。若 API 有明訂換行轉換，僅對該轉換做一致的比較，不做任意 trim 或 Unicode normalization。確認 latest 仍指向預期版本；併發變更時不要覆蓋他人版本。
3. Language Pack、metadata、menu 與設定比較本次更新的文字欄位；排除 server-owned timestamps 等欄位。HTTP 200、語法驗證成功不代表文字一致。
4. 不一致時停止後續發布／搬移，指出不一致欄位與版本，依現有授權及版本流程復原；不要反覆儲存亂碼，也不能宣稱驗收成功。Code Registry save 可能已立即生效，讀回失敗不能當作從未部署。
5. 有 UI 時另核對 response Content-Type 的 charset、HTML 前段 `<meta charset="utf-8">` 與瀏覽器實際文字；資料相等但畫面異常時再查顯示、字型或重複解碼。匯出／匯入需比對來源與目的文字，封裝 checksum 只能證明封裝 bytes 一致。

使用非敏感測試字串 `繁體中文／日本語／😀／𠮷／é` 覆蓋檔案、管線、JSON、讀回與有關的匯出／匯入。離線測試不能冒充遠端 API 或瀏覽器驗證；不在 production 自行建立無關測試資料。日誌只記欄位路徑、版本、安全摘要或結果，不輸出秘密及完整敏感 payload。
