---
name: transfer-lafenice-system
description: Export, inspect, and restore LaFenice system snapshots containing core source, all Registry modules, Plugins, and system configuration without application data. Use for whole-system migration or isolated restore verification in a fresh environment; use transfer-lafenice-plugin for individual Plugin packages.
---

# LaFenice 系統匯出與新環境還原

**禁止自動更新。** LaFenice 平台與官方 Skills 各自需要使用者在本次任務明確指定操作及對象。未獲授權不得主動查新、下載、安裝或升級；查詢不含下載，下載不含安裝。依[更新授權規則](../manage-lafenice-skill-extensions/references/update-policy.md)判斷。

Follow the [native extension workflow](../manage-lafenice-skill-extensions/SKILL.md)
for `transfer-lafenice-system` using built-in file access only. Reuse the outer scope
and perform [review](../manage-lafenice-skill-extensions/references/review.md) once at completion.
Never request software installation for Skills. Script examples are optional maintainer
references. Preserve authorization and validation requirements. If a specialized action
cannot be safely verified with existing capabilities, report only that gap.

涉及文字檔案、shell 管線或 API 寫入時，先讀[UTF-8 文字契約](../get-plugin-edit-access/references/utf8-text-contract.md)；寫入後讀回比對原文，不能只以 HTTP 成功判定中文完整。

使用系統快照移轉 Core 程式碼、Code Registry、Plugins 與平台設定。這不是含業務資料的災難復原備份，也不是 Plugin archive；兩種封裝與 API 不可混用。

## 選擇工作範圍

- 網頁入口：`/{PROJECT_ROOT}/config/system/transfer`，獨立於 Plugin 匯入／匯出頁。
- Web/API 的準備、下載、檢查、執行匯入與狀態查詢都只允許 `super` 或 `ai` 的使用者 JWT；只有 `admin` 不足，API Key 不替代使用者身分。依明確來源 URL 登入並核對實際角色，不只看 UI 顯示名稱。
- 匯出與套件檢查不會還原資料。新版 Web 支援檢查後匯入獨立新環境；須另外設定 `SYSTEM_RESTORE_MONGO_URI`，絕不回退使用目前系統的 `MONGO_URI`。先核對實際部署版本與 preview 回應，舊版可能仍只有檢查功能。
- 也可使用匹配版本的 Core CLI 還原，需要主機與目標 MongoDB 操作權限；這與 Web 角色驗證是不同入口，不是繞過角色限制。
- 只移轉單一 Plugin 時改用 [transfer-lafenice-plugin](../transfer-lafenice-plugin/SKILL.md)。既有命名實例的定位與 Docker 維護可配合 [deploy-lafenice-instances](../deploy-lafenice-instances/SKILL.md)，但系統還原仍限全新目的地。

## 匯出與檢查

先讀 [系統移轉契約](references/system-transfer.md) 的封裝範圍與匯出操作。沿用本次已明確指定的來源、身分與授權；缺少必要目標資訊時才詢問，不從目前工作目錄猜測環境。

1. 確認來源支援 system-transfer，並具備 MongoDB replica set 與匹配的完整原始碼。只有 PyArmor 執行包無法重建原始碼；改用匹配 checkout 的 CLI 或唯讀 `SYSTEM_EXPORT_SOURCE_ROOT`。
2. 預設使用精簡模式：每個模組的最新／目前版本，加上設定與保留程式碼遞迴引用的舊版本。只有需要完整歷史時才設定 `include_history=true` 或 CLI `--include-history`。精簡模式不會排除未標記 Plugin 的 Registry 模組。
3. 準備封裝、檢視 manifest 的版本數與警告、下載原始 bytes；使用系統 CLI `inspect` 或系統 preview API 驗證，不使用 Plugin archive 檢查器。
4. 交付檔案、SHA-256、實際大小、`code_history`、原始／省略版本數與待補項目。不要把一次匯出的大小當成固定上限或保證。

## 還原與驗證

執行前讀 [新環境還原操作](references/system-transfer.md#新環境還原)。使用已授權、明確辨識的目標；來源開發機可以匯出，驗證匯入必須在獨立環境，不能匯回開發機。

1. 核對 MongoDB 實際連線、資料庫名稱、Docker network／volumes、輸出路徑與外部服務；測試環境不能共用來源資料或服務。目標資料庫須完全沒有 collections，輸出目錄須尚不存在，還原前不得啟動 backend。
2. 依目標版本選擇 [Web 匯入](references/system-transfer.md#網頁匯入獨立新環境) 或以明確 `--target-env` 執行 CLI restore。Web 使用伺服器產生的新資料庫／目錄及新秘密，不能指定覆蓋舊目標。兩者都不支援合併／覆寫，也不支援變更 project root、URL mode 或 collection mapping。
3. 核對還原報告、Registry 來源及版本引用、設定、索引；確認排除的應用資料沒有被帶入。App Env 應比對 export default，不能拿來源執行值當預期結果。
4. 在目標審閱設定後才以 `SYSTEM_RESTORE_ACTIVATE=<snapshot_id>` 啟動，讓正常 Code Registry 流程產生執行副本。不得直接寫入 `services/generated/`、`generated_html/`、`generated_assets/`。
5. 使用新帳號驗證代表性頁面/API、選單與固定版本 Shell；若驗收包含權限，確認 super/ai 可操作、admin 被拒絕。背景服務保持停用，除非本次任務已包含啟用及其外部依賴確認。
6. 分開報告「封裝驗證」、「設定還原」與「啟動／功能驗證」結果。只通過 inspect 不能宣稱已成功移轉；記錄缺少的品牌資產、整合憑證、SEO 重發布等事項。

還原失敗時保留失敗標記與診斷，不清空資料庫或刪標記強制重試；改用另一個全新資料庫與新輸出目錄。不要為了驗收而修改來源設定。

開發／回歸測試優先使用小型假系統包與獨立 MongoDB，不必匯出整套真實資料。測試 Web 檢查、確認、執行、狀態與失敗處理，記錄包大小、逐筆核對結果及實際畫面。僅用 stub Core 的小包可驗證匯入契約，不能據此宣稱還原後整套服務已通過啟動驗證；程式已更新但 backend 尚未重新載入或設定目標時，也要明確區分開發完成與部署生效。
