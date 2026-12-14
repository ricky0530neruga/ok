# dragon_data_backend

## Overview
後端的 Python 套件。`main.py` 是唯讀的 FastAPI 服務，從 MySQL 讀職缺、技能和產業趨勢，提供給前端畫圖。資料由 `crawlers/` 收集，再由 `database/` 寫進資料庫。

## Interface
- `main()` [__init__.py:main]：`pyproject.toml` 的 console script `dragon-data-backend` 指向它，但它只印出 `Hello from dragon-data-backend!`，不會啟動 API。
- `app` [main.py:app]：`FastAPI(title="台灣 Python / AI 工程師職缺與技能需求與產業趨勢", version="0.1.0")`。啟動方式見專案根目錄 README。
- CORS [main.py:origins]：`allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"]`、`allow_methods=["GET"]`、`allow_headers=["*"]`。
- 路由（全部是 GET，回傳格式都是 `{"status": "OK", "count": <筆數>, "data": [...]}`，`/` 除外）：

  | 路徑 | 查詢參數 | 資料來源 | 回傳的 `data` |
  |---|---|---|---|
  | `/` [main.py:get_root] | 無 | 不查資料庫 | 回傳 `{"message": ..., "status": "OK"}` |
  | `/api/job/trend` [main.py:get_trend] | `year: int`、`industry: str`、`category: str`（對應欄位 `job_cate`） | `SELECT * FROM trend` | `trend` 的完整列 |
  | `/api/job/skills` [main.py:get_skills] | `skill: str` | `skills` 依 `skill_demand` 計數，數量多的排前面 | `{skill_demand, amount, perc}` |
  | `/api/job/info` [main.py:get_info] | `city: str`、`stype: str`（對應欄位 `salary_type`） | `SELECT * FROM jobs` | `jobs` 的完整列 |
  | `/api/job/skills/salary` [main.py:get_skills_and_salary] | `skill: str` | `skills JOIN jobs`，只算月薪，依技能取 `salary_min`／`salary_max` 平均 | `{skill_demand, avg_min, avg_max}` |
  | `/api/job/skills/city` [main.py:get_skills_and_city] | `skill: str` | `skills JOIN jobs`，依縣市與技能計數 | 每個縣市一筆：`{"city": ..., "<技能>": <數量>, ...}` |
  | `/api/job/salary` [main.py:get_salary] | 無 | `jobs` 月薪，以 (最小值＋最大值)/2 分組，每 1 萬一個區間 | `{range_start, amount, label}` |
  | `/api/job/city` [main.py:get_city] | `city: str` | `jobs` 依縣市計數，數量多的排前面 | `{city, amount}` |
  | `/api/db/status` [main.py:get_status_of_databases] | 無 | 直接連主庫與從庫檢查（見 [database](./database/README.md) 的 `db_status.py`） | `{checked_at, primary, replica, in_sync}` |

  所有查詢參數都可省略。
- 子目錄：
  - [crawlers](./crawlers/README.md)：`run_all_crawler.main()` 抓 Yourator、iPAS 職缺並讀勞動部 CSV，回傳 `(jobs, skills, trend)` 三個 DataFrame。
  - [database](./database/README.md)：MySQL DDL（`job_analysis` 的 `jobs`、`skills`、`trend`）、兩組連線函式，以及寫入腳本 `write_to_database.py`。

## Invariants
- 每個查資料庫的路由都在請求內用 `get_api_connection()` 開新連線，並在 `finally` 裡 `con.close()` [main.py:get_trend]（其他路由同）。
- SQL 都是固定字串，沒有把參數放進 SQL。查詢參數的篩選全部在 Python 裡、`fetchall()` 之後用 `==` 做精確比對 [main.py:get_trend]、[main.py:get_info]。所以每次請求都會讀整張表或整份統計；比對不到時回傳 `count: 0`、`data: []`，不會報錯。
- `/api/job/skills/salary` 和 `/api/job/salary` 只算 `salary_type = '月薪'` 且 `salary_min`、`salary_max` 都不為 NULL 的職缺。
- `/api/job/skills/city` 和 `/api/job/city` 排除 `city` 為 NULL 或 `'海外'` 的職缺。
- `/api/job/skills` 的 `perc` 是在 `skill` 篩選**之前**算的，代表該技能佔全部的比例，篩選後不會重新計算 [main.py:get_skills]。
- `/api/job/skills/city` 每個縣市的物件只包含有出現的技能，沒出現的技能不會補 0 [main.py:get_skills_and_city]。
- `/api/job/salary` 的區間上限是 100000（`LEAST(..., 100000)`）。`label` 的編號是從 3 開始逐列遞增，不是由 `range_start` 算出來的 [main.py:get_salary]：
  - 它假設區間從 3 萬開始而且中間沒有斷層。
  - 若有低於 3 萬的區間，或中間缺一個區間（例如 3 萬之後直接 5 萬），標籤會錯（5 萬的區間會被標成「4 萬 ~ 5 萬」）。
- `get_api_connection()` 本身失敗（例如 `.env` 缺值、連不到資料庫）時，例外會直接變成 HTTP 500。
- `/api/db/status` 是例外：任一台資料庫連不上仍回 200，由 `data.primary.online`／`data.replica.online` 和 `error` 表示，每台最多等 3 秒。

## Side Effects
- `main.py` 的每個資料庫路由都會開、關一條 MySQL 連線，只執行 `SELECT`，不寫入也不 commit。連線設定來自 `.env` 的 `DB_*` 變數（見 [database](./database/README.md)）。
- 載入 `main.py` 時註冊 `CORSMiddleware`，為允許的來源加上 CORS 回應標頭 [main.py:app]。
- console script `dragon-data-backend` 會印一行文字到 stdout [__init__.py:main]。
- 子目錄的副作用：`crawlers/` 對外發 HTTP 請求並讀 CSV；`database/write_to_database.py` 一被 import 就會爬資料並寫入 MySQL。

## Verification
- Run: `uv run pytest`（在 `backend/` 執行；目前專案裡沒有測試檔）
