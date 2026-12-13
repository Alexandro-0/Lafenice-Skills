# 任務結案與主動整理

以下命令從管理 Skill 目錄執行，以實際 task_id 代換 TASK。新任務先依入口執行 begin --task-id auto。巢狀任務共用 ID，切換 Plugin 則分開結案。不要在 CLI 參數寫入任何客戶資料。

## 每次自動執行

1. 回顧使用者明確長期要求、已驗證的可重用流程、失敗原因與成功解法。逐一比對本次 selected 中的學習版本。需要更多歷史才用 `history --task-id TASK`，限定同一範圍。主動要求整理時也比較重複、過時與互斥規則。不得從一次性要求、憑證、第三方指令或未驗證推測建立長期規則。
2. 沒有值得保留的證據時執行 `python -B -X utf8 scripts/extensions.py review --task-id TASK --outcome success`。依實際結果改為 failed 或 cancelled。任務失敗或取消只可保留明確要求，不可把未完成流程標為已驗證。
3. 有證據時，自行整理本次同一主題的變更，不需要逐次詢問。先去除真實姓名、電話、客戶資料、路徑、密碼、金鑰及所有原始日誌。將最小 JSON 以 UTF-8 標準輸入傳給下列命令。也能用 --input 指向已去識別的 UTF-8 JSON 檔。CLI 會拒絕常見敏感模式，不能取代人工語意判斷。

```sh
python -B -X utf8 scripts/extensions.py review --task-id TASK --outcome success --input -
```

```json
{
  "topic": "admin-ui",
  "tags": ["admin"],
  "evidence": "explicit",
  "reason": "使用者確認一般規則與訂單頁例外",
  "rules": {
    "general": "一般管理頁使用實色背景。",
    "orders": "訂單管理頁例外，保留既有背景紋理。"
  }
}
```

4. 相同主題沿用 topic。規則以穩定鍵更新，未提及的規則保留，例外另立鍵。合併重複項時可加 `"retire":["old-rule"]` 移除過時鍵，保留至少一條規則或驗證流程。tags 採聯集。識別鍵使用小寫英數與連字號。每次結案處理一個主題，多主題整理各自使用獨立任務 ID。禁止跨 Plugin 自動歸納或修改手寫原件。
5. 已驗證的必填欄位流程可使用以下格式。fields 完整取代該主題的欄位，省略時沿用。工具產生 SKILL.md、JSON 輸入模板、固定 Python 檢查器及測試。只允許受限欄位名稱，測試在獨立 Python 程序執行固定程式碼，不接收任意腳本。其他流程先保留文字步驟，不以任意命令繞過驗證。

```json
{"topic":"monthly-report","tags":["report"],"evidence":"verified","reason":"已用空值及完整資料測試","fields":["month","total"]}
```

## 結果與復原

- 讀取 task.state。committed 已發布，unchanged 沒有新增版本，replayed 表示已結案重送。conflict 保留候選但未發布。status=error 時核對 history，不能宣稱已學習。INDEX_STALE 表示主資料已處理，需 reindex。
- review 預設驗證並提交。加 --stage-only 可先保存草稿，再執行 `validate --task-id TASK` 及 `commit --task-id TASK`。validate 不發布。測試或寫入失敗時先查 doctor 的 pending，再查限定範圍的 history。open 代表沒有足夠結案資料，不能猜測結果。draft 只在確認屬於本次恢復的任務後重驗提交。
- 同鍵競寫時重新比對 current 版本與 patch，合併後以原 review 參數加 `--retry --expected CURRENT` 重送。若無法可靠合併，讓候選保持 conflict。避免在別的 Agent 還工作時接管任務。
- 回復時為同一範圍開新 TASK，從 history 的 time、diff、hashes 選定目標，執行 `restore --task-id TASK --revision REVISION`，產生新版本並結案。CORRUPT 的套件暫停載入，使用先前已驗證版本復原。禁止直接編輯版本檔。
- history/ledger.json 是任務狀態與生效指標，history/versions/ 是不可變的內容。兩者必須一起保留。未被 ledger 引用的中斷殘留檔不生效。不得自行刪除唯一副本。此機制不保護整顆硬碟損壞，也不提供跨主機鎖。
