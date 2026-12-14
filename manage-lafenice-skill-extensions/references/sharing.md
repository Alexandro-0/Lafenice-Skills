# 舊版維護工具參考（僅供維護者）

客戶與 Agent 使用[原生管理](native.md)及[原生回顧](review.md)。下文僅供舊 CLI 相容性測試，禁止在一般任務中執行或要求安裝工具。

在管理 Skill 目錄執行 `python -B -X utf8 scripts/extensions.py` 加上下列參數。先讀[文字契約](../../get-plugin-edit-access/references/utf8-text-contract.md)。範例 ID、路徑、版本與雜湊要改成實際值。所有操作都在本機，不會自動傳送檔案、下載父項或執行匯入腳本。

| 目的 | 操作 | 內容與信任 |
|---|---|---|
| 分享單一能力 | export → inspect → import → enable | 公開白名單，接收方獨立選擇信任 |
| 自己換電腦 | backup → verify → recover | 含私人資料，還原後重新信任第三方 |
| 同機搬家 | relocate | 保留信任，切換定位，保留舊目錄 |
| 平台 Plugin 移轉 | 使用 transfer-lafenice-plugin | 平台 tar.gz，不包含本機 Skills |

## 製作分享套件

1. 只匯出自己有權分享的內容。確認作者、授權條件與公開檔案。手寫套件在 manifest.json 指定 author、license 和 share_files。不得自行授予授權或填入猜測的作者。SKILL.md 必須列入；可選 README.md、LICENSE、references/、templates/、tests/、examples/、scripts/ 下的必要檔案。工具另加公開 manifest.json 與 integrity.json。不得把私人筆記、原始日誌或機密資料放進公開目錄。
2. 執行 `export --package alice.report`。可重複使用 --share-file 縮小已宣告清單。相同檔名不覆蓋。選用的學習版本需指定新的公開 ID，逐檔列出，避免把本機範圍識別帶出。

```text
export --package learned.personal.report --public-id alice.report --author Alice --license MIT --share-file SKILL.md --share-file templates/input.json --share-file scripts/check.py --share-file tests/test_check.py
```

3. 檢視 exports 下的實際 ZIP，確認內文、相依、引用、授權和去識別結果再交付。工具只檢查常見敏感模式與 SKILL.md 的一般相對 Markdown 連結，不能證明沒有個資。未經使用者要求不得對外發布。

## 接收、信任、更新及再擴充

```text
inspect --input alice.report-1.0.0.zip
import --input alice.report-1.0.0.zip
enable --package alice.report --version 1.0.0 --trust DIGEST --dry-run
enable --package alice.report --version 1.0.0 --trust DIGEST
disable --package alice.report --dry-run
```

- inspect 不需工作空間。import 需要既有工作空間，首次使用可先 init。檔案先驗證再寫到 packages/ID/VERSION，預設未啟用。同 ID 同版本內容不同時拒絕替換。
- 清單與第三方文件都是不受信任的資料。逐檔檢視實際指令和腳本，核對作者來源、用途、授權、相依。sha256 是依排序檔名與各檔雜湊算出的內容指紋，不能證明作者身分。使用者明確信任此版本後才傳 --trust，禁止直接把 inspect 結果自動接到 enable。專屬套件另傳 --plugin 搭配已綁定的唯一名稱或別名。啟用不授權執行腳本或操作外部系統。
- 先看 dry-run 的 affected。缺相依或下游失效時選擇相容版本；不跳過檢查。切換版本後舊檔仍保留，重新啟用舊版本即可回退。disable 只取消啟用，保留原件。TRUST_CHANGED 代表內容指紋不符，停止載入並重新核對來源。
- 再擴充時建立自己的新 ID，在 extends 宣告父項，例如 `[{"id":"alice.report","min":"1.0.0","before":"2.0.0"}]`。只分享自己的檔案，父項由接收者另行取得。

## 備份、驗證、還原及搬家

```text
backup --destination D:\PrivateBackups
verify --input D:\PrivateBackups\skills-EXAMPLE.zip
recover --input D:\PrivateBackups\skills-EXAMPLE.zip --trust DIGEST --destination D:\MyLaFenice
relocate --destination D:\MyLaFenice
```

- backup 預設保存在本機 backups/。另存外部磁碟時使用絕對目錄。將回傳的 sha256 另存於可信位置。ZIP 未加密，需使用自己能控制的儲存裝置。包含 private、歷史、設定、工作狀態及已安裝版本，排除 staging、registry、exports、backups 和寫入鎖。
- 僅還原自己的備份。先 verify 並比對先前記錄的指紋、UUID、版本數及清單。recover 指定全新的根目錄，工具附加 skills。已有定位檔時，必須確認切換並提供 --confirm-id 舊 UUID。還原後使用 doctor 核對 pending、重新信任第三方並以 resolve 測試代表性任務。
- relocate 同機複製並重建索引，不刪舊資料。若 LAFENICE_HOME 指向舊位置，先記下原路徑，在該命令的環境移除變數並以 --home 指定舊根目錄，成功後才更新永久環境設定。確認各 Agent 的 locate 指向同一 UUID 和新路徑，避免繼續雙寫。
- 搬移期間停止其他工作。目的地已存在、雜湊不符、連結、重複路徑或超限都應停止，保留原件。若複製成功但定位更新失敗，核對後用 bind 重新連接。第一版僅接受可檢查的 UTF-8 文字檔，不支援隱藏檔、二進位附件或加密 ZIP。上限 4096 個資料檔、單檔 32 MiB、合計 128 MiB。超限時不建立不完整的備份。
