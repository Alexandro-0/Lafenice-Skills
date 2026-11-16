# 系統移轉契約（v1）

本文件供獨立安裝的 skills 使用，不要求 skills 同時帶有 Backend 原始碼。若有匹配版本 checkout，可核對 `LaFeniceBackend/docs/system_transfer.md`、`system_transfer.py` 及 `services/system_snapshot.py`；實際部署缺少功能時應報告版本限制，不改走 Plugin API。

## 封裝範圍

系統格式為 `lafenice-system`、schema 1。包含 Backend／Frontend Core source、templates、packaging scripts、Plugin skills、所有 Registry modules 與選定版本、MDC schemas/settings、系統與已宣告應用 collection 的索引定義，以及平台設定白名單。

設定包含選單、Gateway、roles、Language Pack、style／固定版本 Shell、Plugin 安裝紀錄、scheduler 定義、App Env 定義與 export defaults、Agent／Tool／Skill 定義、註冊／OAuth／email 設定、SEO 草稿／設定、媒體網路政策與 tenant-management role grants。保留 IDs 與版本引用；不從未知 collection 猜測設定。

不含業務資料與 history rows、使用者、tenant 定義／成員／presentation overrides、API keys／sessions、上傳檔／錄影、對話／memory／knowledge documents、logs／caches、container spool／volumes、`.env`、TLS 私鑰／憑證、PyArmor licenses、generated 執行目錄與 node_modules。自訂 Plugin settings collections 的 rows 也不在 v1 白名單；不能承諾所有任意 collection 都會移轉。

特殊處理：

| 項目 | 目的地行為 |
| --- | --- |
| App Env | 僅帶 `export_default`，不帶來源 running value；以目標新秘密重新加密。 |
| OAuth／SMTP | 秘密與測試認證移除，整合停用，需重新設定。 |
| Schedulers | 定義保留，排程停用；owner／locks／執行紀錄清除。 |
| SEO | 草稿／設定保留；可能含業務內容的 prepared／published／previous HTML 排除，需驗證新 origin 並重發布。 |
| Logo／HTML 引用的 uploads | 不隨包搬移，需另補資產。 |
| Access Control 擴充欄位 | 僅白名單設定保留，未知欄位及 Plugin 計數器排除並回報。 |

程式碼與設定文字依原樣封裝，不能保證移除硬編碼的秘密或資料樣本。交付前依分發範圍檢查；不要將秘密印在驗收報告。此封裝也不含預建 images 或離線安裝所需全部外部依賴。

## 匯出操作

下列 API 路徑相對於 `/{PROJECT_ROOT}/api`，使用經驗證的 super／ai JWT：

| 方法與路徑 | 用途 |
| --- | --- |
| `POST /system-transfer/export/prepare` | JSON `{"include_history": false}`（預設）；`true` 帶完整歷史。回傳 manifest、bytes、download_token 等。 |
| `GET /system-transfer/export/download/{token}` | 下載該次準備的不可變封裝；token 綁定同一使用者，並重新驗證角色及期限。 |
| `POST /system-transfer/import/preview` | multipart 欄位 `file`；唯讀驗證，不連線任何目標 DB、不執行封裝程式。 |

預設 manifest `code_history=latest_referenced`；完整歷史為 `all`。`source_version_count` 與 `omitted_version_count` 說明原始／省略版本數。固定舊版及其遞迴依賴仍保留。

下載 token 有效 30 分鐘、依 backend worker 保存，重啟失效。多 worker 需 sticky routing 或改用 CLI；每 worker 同時只允許一份準備工作（衝突 409）、最多保留三份封裝。過期暫存於下次 prepare 清理。

CLI 在匹配 checkout 的 `LaFeniceBackend` 目錄，以具備 backend dependencies 的 Python 執行；以下路徑是需替換的示例：

```powershell
python system_transfer.py export --source-env SOURCE.env --output system.tar.gz
python system_transfer.py export --source-env SOURCE.env --output system-history.tar.gz --include-history
python system_transfer.py inspect --archive system.tar.gz
```

兩個 export 命令是模式示例，不必都執行。可用 `--source-root MATCHING_CHECKOUT` 指定完整程式根目錄。來源匯出使用 snapshot transaction，不能修改來源 Registry 或 Plugin 安裝紀錄。輸出檔案必須尚不存在。

`inspect` 不連 DB，會驗證路徑、內容與 checksum 等契約；不要自行解壓執行未檢查封裝。限制為壓縮 256 MiB、展開 1 GiB、單檔 512 MiB、20,000 檔。Checksum 只能驗證完整性，不能證明發布者可信。

## 新環境還原

先建立獨立 MongoDB replica set 與完全空白的資料庫。不要先啟動 LaFenice，以免 seed collections。輸出目錄須尚不存在。確認實際目標不是來源或既有部署；只換資料庫顯示名稱不足以證明 Docker volumes 或外部服務已隔離。

建立明確目標 env（下列值均為佔位，不可直接執行）：

```dotenv
MONGO_URI=mongodb://NEW_MONGO:27017/?replicaSet=NEW_REPLICA_SET
MONGO_DATABASE=new_empty_database
JWT_SECRET=NEW_RANDOM_DEPLOYMENT_SECRET
```

以可信任、匹配版本的 Core CLI 執行：

```powershell
python system_transfer.py restore --archive system.tar.gz --target-env NEW_TARGET.env --output NEW_DIRECTORY
```

CLI 不隱式讀開發機 `.env`；`--source-env`／`--target-env` 內容不做環境變數插值，應提供已解析的設定檔。來源 portable settings 預設繼承；v1 拒絕 project root、URL mode 與 collection mapping 的不相容覆寫。硬編碼的 domains／service URLs 仍需人工檢查。

Restore 先驗證封裝，再獨佔空 DB、寫入 Core source 新目錄、交易式還原設定並建立索引、逐筆比對後完成。檔案與資料庫不是同一筆交易；失敗保留 failed／incomplete marker，backend 會拒絕啟動。不能刪 marker 當作修復，也不 drop、merge 或覆寫既有 DB；診斷後選新目的地重試。

還原後讀輸出目錄的 `system-restore-manifest.json` 與 `restore.env.example`：

- 設定新 MongoDB、Valkey、MQTT、storage 與整合端點和秘密，不能沿用來源服務。`restore.env.example` 是待補佔位範本，不是可直接上線的 env。
- 比對 Registry 程式來源、ID／固定版本引用、所有匯出設定與索引順序；確認應用 collection 無來源 rows。允許新環境正常啟動自行建立必要的 bootstrap 資料，但不能混淆為來源資料已恢復。
- 審閱後設定 `SYSTEM_RESTORE_ACTIVATE=<snapshot_id>`，再使用正常 build／packaging／backend 啟動流程。不要從外部腳本直接寫 generated 目錄。
- 設定新的 bootstrap super 帳號；來源帳號與密碼不會移轉。
- `SYSTEM_RESTORE_BACKGROUND_ENABLED` 預設保持 false，阻止 scheduler、MQTT listener 與 media 背景服務啟動。明確設 true 後，個別還原排程仍需逐一重新啟用。

驗證開發機設定時，在獨立容器網路及資料庫還原，檢查設定、排除資料與代表性頁面/API。保留封裝 hash、snapshot ID、非秘密的目標識別與驗收結果；不得為測試匯入開發機。
