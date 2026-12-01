# App Shell 色彩契約

適用於沿用 App Shell 配色的管理介面、Plugin HTML 與其測試預覽。使用者明確指定的品牌／公開頁例外仍優先，不為局部修改重設網站主題。

## Token 對應

| style-settings / runtime theme 欄位 | CSS 變數 | 用途 |
| --- | --- | --- |
| `bg` | `--bg` | 頁面背景 |
| `surface` / `surfaceSoft` | `--surface` / `--surface-soft` | 卡片與次要表面 |
| `text` / `muted` | `--text` / `--muted` | 文字與說明 |
| `line` / `lineStrong` | `--line` / `--line-strong` | 邊框 |
| `accent` | `--accent` | 圖示、重點、焦點與 checkbox accent-color |
| `activeBg` / `activeText` | `--active-bg` / `--active-text` | 主按鈕背景及文字，成對使用 |
| `red` / `amber` | `--red` / `--amber` | 錯誤及警告 |
| `shadow` | `--shadow` | 完整 box-shadow 值，不是單一顏色 |

目前 Core 的 `getThemeStyle` 沒有建立 `--danger`。例如 `var(--danger, #b94a48)` 會退回固定紅色，無法跟隨 Shell 的 `red` 設定；應使用 `var(--red)`。不要假設其他框架的 semantic token 在 LaFenice 一定存在。

## 執行環境

- Core React 管理頁位於 `.app-shell` 內，繼承父層共用變數；不要在頁面內重新宣告固定色票。可核對 `LaFeniceFrontend/src/config/themeUtils.ts` 的 `getThemeStyle`、`App.css` 的 `.app-shell` 與實際生效的 style settings。
- Plugin HTML 在 iframe 中，不會自動繼承父文件 CSS。使用既有 `lafenice:runtime-context`／HTML runtime helper 將傳入的 `theme` 映射為 token，並在主題變更時更新；不要跨 iframe 讀取 parent DOM 或把當次取得的顏色永久寫死。runtime 細節沿用主 skill 的 HTML 契約。
- 衍生淡背景或邊框可用 `color-mix` 組合共用 token；錯誤、成功、disabled、hover、focus 與陰影也需納入檢查，不只檢查大面積背景。
- 獨立預覽使用目標色票；無目標設定的隔離測試可用 Core 的 `defaultAppConfig.theme.colors` 搭配 `getThemeStyle`，並註明是預設主題，不代表實際部署色票。不要另造一組相似配色充當 Shell 驗收。

## 驗收

需要主題驗收時，檢查明／暗或目標的自訂主題，以及至少主按鈕與錯誤狀態的實際 computed style。確認 CSS 變數有定義、文字可讀、預覽沒有覆蓋色票；純元件邏輯測試不等同已完成視覺驗收。局部配色修正不需要更動資料庫設定或重做匯入流程。
