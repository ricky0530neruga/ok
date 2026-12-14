# components

## Overview
前端的版面與共用元件：`AppLayout` 是整個畫面的外框與選單，`ChartCard` 是每張圖表外面的卡片。

## Interface
- `AppLayout({ theme, setTheme })` [AppLayout.jsx:AppLayout]：antd `Layout`，含標題列、明暗切換鈕、可收合側邊欄和內容區。
  - 選單 [AppLayout.jsx:PAGES]：`skills` 技能需求、`city` 地區分布、`salary` 薪資分布、`trend` 產業趨勢、`jobs` 職缺列表，預設為 `skills`。
  - 點選單會切換內容區顯示的頁面，並把 `isDark` 和 `dbStatus` 傳給頁面。
  - `db` 資料庫狀態頁；`AppLayout` 用 `useApi('/api/db/status', 15000)` 輪詢主從狀態 [AppLayout.jsx:dbStatus]。
- `DbStatusBadges({ status, onClick })` [DbStatus.jsx:DbStatusBadges]：標題列上的「主庫／從庫」燈號（圖示＋文字＋顏色），滑過顯示主機與錯誤，點擊切到資料庫狀態頁；API 本身連不上時顯示「API 離線」。
- `StateTag({ state, prefix })` [DbStatus.jsx:StateTag]：依 `nodeState()` 的 level 顯示對應的 antd `Tag`。
- `ChartCard({ title, subtitle, isDark, loading, error, chart, columns, rows, rowKey, height })` [ChartCard.jsx:ChartCard]：
  - 右上角的「圖表／表格」切換；表格用 `columns`、`rows` 畫 antd `Table`。
  - `error` 時顯示錯誤訊息和後端位址；`rows` 還沒到時顯示載入中；`loading` 時圖表降低不透明度而不是清空。

## Invariants
- 只有 `theme === 'dark'` 走暗色分支 [AppLayout.jsx:isDark]。
- `PAGES` 的 `key` 必須唯一，選中狀態由 `pageKey` 控制 [AppLayout.jsx:pageKey]。

## Side Effects
- 點切換鈕呼叫父元件的 `setTheme` [AppLayout.jsx:Button.onClick]。
- 這兩個元件本身不發網路請求；請求由 `../pages/` 透過 `../api.js` 發出。

## Verification
- Run: `npm run lint`（在 `frontend/` 執行）
