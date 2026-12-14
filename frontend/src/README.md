# src

## Overview
前端的 React 原始碼。`main.jsx` 把 `App` 掛到頁面上，`App` 管理明暗主題並用 antd `ConfigProvider` 套用配色，`components/AppLayout` 負責版面和選單，`pages/` 的五個頁面呼叫後端 API 並用 Recharts 畫圖。

## Interface
- `main.jsx` [main.jsx:createRoot]：`createRoot(document.getElementById('root'))`，在 `<StrictMode>` 裡渲染 `<App />`。
- `App()` [App.jsx:App]：主題 state `useState("dark")`，`theme === "dark"` 用 `darkAlgorithm`，否則 `defaultAlgorithm`。
- `api.js`：
  - `API_BASE` [api.js:API_BASE]：`import.meta.env.VITE_API_BASE`，預設 `http://127.0.0.1:8000`。
  - `fetchData(path)` [api.js:fetchData]：GET `API_BASE + path`，非 2xx 丟 `Error("HTTP <狀態碼>")`，回傳 `body.data`。
  - `useApi(path, refreshMs?)` [api.js:useApi]：回傳 `{ data, error, loading, refresh }`；`path` 改變就重抓，重抓期間保留上一份 `data`；有 `refreshMs` 時定期重抓，`refresh()` 立即重抓。
- `dbStatus.js`：`nodeState(node)` 把主從狀態判定成 `ok`／`warn`／`down`／`unknown` [dbStatus.js:nodeState]；`DB_STATUS_PATH`、`DB_STATUS_REFRESH_MS`（15 秒）。
- `charts/chartTheme.jsx`：
  - `SKILLS` [chartTheme.jsx:SKILLS]：`['Python', 'Linux', 'Cloud', 'SQL', 'API', 'AI']`，決定技能的顏色順序。
  - `chartTheme(isDark)` [chartTheme.jsx:chartTheme]：回傳亮／暗模式的分類色、墨色、格線、tooltip 和圖例設定。
  - `formatNumber`、`formatPercent`。
- `pages/`（每頁都接收 `isDark` prop）：

  | 頁面 | 呼叫的 API | 內容 |
  |---|---|---|
  | `SkillsPage` | `/api/job/skills`、`/api/job/skills/salary` | 技能需求排行；各技能平均月薪範圍 |
  | `CityPage` | `/api/job/city`、`/api/job/skills/city` | 各縣市職缺數；縣市 × 技能堆疊長條 |
  | `SalaryPage` | `/api/job/salary`、`/api/job/info` | 職缺總數／月薪／面議統計；月薪分布 |
  | `TrendPage` | `/api/job/trend` | 2022～2025 趨勢折線，可切換人數／月薪／年薪 |
  | `JobsPage` | `/api/job/city`、`/api/job/info?city=&stype=` | 職缺表格，可依縣市與薪資類型篩選 |
  | `DbStatusPage` | `/api/db/status`（由 `AppLayout` 輪詢後以 `dbStatus` prop 傳入） | 主庫、從庫的在線狀態、GTID、複寫細節與錯誤訊息 |

- 子目錄：
  - [components](./components/README.md)：`AppLayout`（版面、選單切頁、明暗切換）和 `ChartCard`（圖表卡片，含「圖表／表格」切換）。

## Invariants
- 技能的顏色由 `SKILLS` 裡的位置決定，不隨排名或篩選改變 [chartTheme.jsx:skillColor]。`SERIES` 的色票順序是色盲安全機制，不要調換或自行新增顏色。
- 每張圖都有表格檢視 [components/ChartCard.jsx:ChartCard]。亮色模式有 4 個分類色對白底的對比低於 3:1，所以表格檢視不能拿掉。
- 前端要從 `http://localhost:5173` 開啟，因為後端 CORS 只允許這個來源。
- `/api/job/skills/city` 沒出現的技能由 `CityPage` 補 0 [pages/CityPage.jsx:skillCityRows]。

## Side Effects
- 各頁掛載時對 `API_BASE` 發 GET 請求；`JobsPage` 的篩選條件改變時會重抓。
- 頁面開著時，`AppLayout` 每 15 秒呼叫一次 `/api/db/status`，每次呼叫都會讓後端各連一次主庫和從庫。
- 把 React 樹掛到 id 為 `root` 的 DOM 元素；沒有使用 localStorage／sessionStorage／cookie。

## Verification
- Run: `npm run lint` 和 `npm run build`（在 `frontend/` 執行；`package.json` 沒有 `test` script）
