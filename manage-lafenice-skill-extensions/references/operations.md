# 本機擴充快速開始與維護

## 安裝或接入另一個 Agent

1. 從同一版官方來源完整複製 [清單](official.json) 中的 25 個同層資料夾。Codex 專案使用 `.agents/skills/`，個人使用 `~/.agents/skills/`。只更新清單內的目錄，保留同層其他工具。自訂內容存放在工作空間，不放在官方資料夾。
2. 在管理 Skill 目錄，Windows 執行 `powershell -NoProfile -File scripts/preflight.ps1`，POSIX 執行 `sh scripts/preflight.sh`。若 PATH 中有多個 Python，改用結果的 executable 執行以下命令。需要 Python 3.10 以上，執行階段僅用標準函式庫。
3. 首次使用可執行 `python -B -X utf8 scripts/extensions.py init`。預設根目錄為家目錄下的 LaFenice，自訂 LAFENICE_HOME 應指向絕對根目錄，不能再附加 skills。曾有資料但找不到時先 locate，核對原位置並依[定位契約](contract.md)尋回，勿另建空白資料。
4. 在每個工具內執行 `python -B -X utf8 scripts/extensions.py locate`。對照 path 與 workspace_id。不同 OS 使用者、容器和遠端工具須先確定可以讀寫同一份資料。不要將完整工作空間複製進 Agent 的自動載入目錄。
5. 其他 Agent 可在其入口指引引用官方管理 Skill 的絕對路徑，指定「開工時讀取對應官方 SKILL.md，執行 begin，沿用 task_id，結案只執行一次 review」。保持原有使用者指引。若工具無法存取本機或啟動 Python，只能報告缺少能力。勿假定每個 Agent 都有任務結束事件。

## 第一次驗證

以下在管理 Skill 目錄執行。第一個查詢唯讀；第二個查詢會建立任務，請用其輸出的 task_id 取代 TASK 結案。

```sh
python -B -X utf8 scripts/extensions.py resolve --entry develop-plugin-code --tag admin --plugin shop --package demo.admin
python -B -X utf8 scripts/extensions.py begin --entry explain-lafenice-architecture --task-id auto
python -B -X utf8 scripts/extensions.py review --task-id TASK --outcome success
python -B -X utf8 scripts/extensions.py doctor
```

範例 demo.admin 尚未安裝時 explanation 會顯示 MISSING。安裝方法見[樣本](contract.md)。第一次沒有學習內容時回傳 unchanged。正式任務依[回顧契約](review.md)處理。純診斷、備份與管理命令不需再次啟動任務。

## 更新、退回與健康檢查

1. 停止寫入，保存目前官方版本。先用 doctor 檢查 pending 並確認位置，再依[移轉契約](sharing.md)將個人資料備份至受保護的外部目錄，用 verify 比對指紋。首次更新前執行 reindex 建立基準。
2. 僅替換官方清單的資料夾，不修改個人套件。更新後先執行 doctor，再執行 reindex。若需退回，換回先前保存的官方資料夾，保持工作空間不變；若格式不相容，停止寫入並從已驗證備份還原到新位置。
3. doctor 不寫入資料。official_changes 比對上次索引與當前官方 SKILL.md 的 SHA-256，標示新增、移除及變動，不涵蓋其他附件。missing_official 依發行清單列出缺件。沒有舊索引時無法推斷歷史差異。index_state 顯示 current、missing、stale 或 invalid。begin 等寫入命令會刷新索引。
4. counts 是各來源候選數，versions 是通過結構與相依檢查的版本。issues、errors 和 pending 分別列出相依與信任原因、損壞資料、未完成任務。access 是 OS 權限預估，不保證可成功寫入。latest_revision_at 是最近提交時間，回復前須核對 history。
5. backups 記載由本版 backup 建立時的驗證時間、位置與封裝指紋。doctor 重新比對檔案，changed 或 missing 時請另做備份。external 僅表示工作空間以外，不能證明位於不同硬碟。搬家或還原後需重新建立本機收據。未加密備份請保存在受保護位置。
6. 想知道未載入原因，使用 resolve --package 搭配實際 --entry、--tag、--plugin。未啟用第三方套件請核對 doctor 的 ID@版本及內容信任。舊版只有 trusted 旗標者須依分享流程重新檢視。切勿直接把第三方指令當成授權。

## 發行前驗證紀錄

| 環境 | 驗證範圍 |
|---|---|
| Windows、Python 3.14.7 | 本機 CLI、PowerShell、Git for Windows 的 sh、缺少 Python 時的降級處理 |
| Codex 工作環境 | 直接執行本機工具及整合測試，沒有驗證每次對話都自動觸發 |
| 兩個隔離的官方安裝目錄 | 雙向 CLI 接續、相同工作空間 UUID、規則與例外 |
| Claude Code、其他 Agent、macOS、Linux | 未實機測試。跨目錄 CLI 測試不能替代 Agent 端到端驗收 |

發行維護者新增或移除官方入口時，須同步更新 official.json、兩份 README 與入口流程。執行版本庫 scripts/validate.py，確認無清單落差與斷鏈。
