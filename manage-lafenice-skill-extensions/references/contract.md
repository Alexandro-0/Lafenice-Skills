# 舊版維護工具參考（僅供維護者）

客戶與 Agent 使用[原生管理](native.md)及[原生回顧](review.md)。下文僅供舊 CLI 相容性測試，禁止在一般任務中執行或要求安裝工具。

在管理 Skill 目錄執行 `python -B -X utf8 scripts/extensions.py ACTION`。所有路徑以目前 OS 帳戶為準。CLI 正常輸出一行 UTF-8 JSON，status=ok、結束碼 0，或 status=error、code、detail、結束碼 1。參數語法錯誤由 argparse 回報，結束碼 2。task_id 原樣回傳，供呼叫端關聯。

| ACTION | 影響 |
|---|---|
| locate | 唯讀回傳 path、workspace_id、source |
| init | 首次建立工作空間及預設選擇設定，不覆寫既有資料 |
| bind --home ROOT --confirm-id UUID | 使用者確認後，以現有 workspace.json 的 UUID 重新綁定，變更定位檔，不搬移資料 |
| doctor | 唯讀列出官方名稱、Plugin 綁定、有效候選、排除及格式問題 |
| reindex | 重新掃描並原子替換 registry/index.json |
| resolve | 唯讀掃描，回傳 selected、excluded、errors 與 plugin_key |
| begin | 加上首次初始化及更新索引的 resolve。傳 --task-id auto 開啟可回顧任務，省略 ID 僅供舊版探索 |

未知 Plugin 在唯讀查詢時不建立綁定。帶任務 ID 的 begin 將明確名稱映射成本機專屬鍵，保存在 history/ledger.json，不會在平台建立 Plugin。

探索順序為 `--home ROOT`、`LAFENICE_HOME`、`~/.lafenice/skills-location.json`、`~/LaFenice`。ROOT 必須為絕對父目錄，工具再附加 skills。明示路徑不保存至定位檔，除非執行 bind。已知位置不一致時先核對兩份資料，必要時更正環境變數再綁定。若定位檔和環境變數一起遺失，請在 begin 前用 locate --home 指定舊位置並重新綁定。此版本不全盤搜尋、不自動搬家。

workspace.json 保存 schema_version=1、workspace_id 與 owner。索引只是快照，每次解析從來源重建，刪除索引不會改變信任。settings/selection.json 為必要設定，預設如下。

```json
{"disabled":[],"packages":{}}
```

## 本機樣本

在隔離的測試帳號或臨時 HOME 下 init。將 [report](../assets/report/manifest.json) 和 [admin](../assets/admin/manifest.json) 所在資料夾依下表複製到工作空間，僅在副本將 SKILL.md.example 改名為 SKILL.md。建立 plugin.json，內容為 `{"name":"shop","alias":"shop-dev"}`。

| 樣本 | 相對位置 | 觸發條件 |
|---|---|---|
| report | personal/demo.report/ | --tag report |
| admin | plugins/shop/skills/demo.admin/ | --plugin shop --tag admin |
| plugin.json | plugins/shop/plugin.json | 使用者提供的名稱或別名須唯一 |

執行入口示例，第一項只選 demo.report，第二項只選 demo.admin。未指定 Plugin 時不載入任何 plugin 範圍。

## 解析規則

- manifest.json 使用 schema_version=1，id 與資料夾同名，限小寫英數及分隔點、連字號。version 為三段數字。scope 為 personal 或 plugin。SKILL.md 保留 name、description。額外分享欄位留待後續階段。
- triggers 任一標籤符合即可。空標籤可由直接 extends 的官方 --entry 觸發。requires_official 為須存在的官方名稱陣列。extends 為父項陣列，例如 `[{"id":"demo.report","min":"1.0.0","before":"2.0.0"}]`，下限含、上限不含。父項不必再匹配標籤，但必須通過範圍及啟用檢查。
- packages/ID/VERSION/ 預設不載入。依[移轉契約](sharing.md)啟用後，selection.json 會記錄 version、trusted、sha256 及專屬範圍必要的 plugin_key。舊版缺少內容雜湊的信任須重新檢視。禁止將外部提供的設定當作使用者信任。
- disabled 按 ID 停用。不可寫入官方、第三方或 teams 目錄。索引不包含 Skill 正文。

## 錯誤與復原

| 代碼 | 處置 |
|---|---|
| ROOT / LINK | 檢查絕對根目錄、重疊安裝位置與連結 |
| MISSING / CONFLICT / UNRECOGNIZED | 核對舊路徑、UUID、掛載與完整備份，勿覆寫 |
| IO / VERIFY / FORMAT / SETTINGS / LAYOUT / PLUGIN_FORMAT | 檢查權限、UTF-8 JSON、必要設定與目錄結構 |
| AMBIGUOUS_PLUGIN / UNKNOWN_ENTRY | 確認唯一別名、官方入口及同層安裝 |
| DUPLICATE / CYCLE / MISSING_OFFICIAL / VERSION / VERSION_UNKNOWN | 核對相依鏈、版本及父項識別 |
| SCOPE / OUT_OF_SCOPE / NO_TRIGGER / DISABLED / UNTRUSTED_OR_INACTIVE | 核對綁定、標籤及使用者設定，勿自動擴大範圍 |

單一套件的錯誤由 errors 或 excluded 回報，其他有效分支仍可使用。CLI 成功不表示所有套件都載入。
