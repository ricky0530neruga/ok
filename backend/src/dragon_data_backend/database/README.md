# database

## Overview
MySQL 這一層：建表的 DDL、兩組連線函式（爬蟲寫入用、API 讀取用），以及把爬蟲結果寫進資料庫的腳本。

## Interface
- `schema.sql`：建立資料庫 `job_analysis`（`utf8mb4` / `utf8mb4_unicode_ci`）和三張表 [schema.sql:CREATE DATABASE]。

  | 表 | 欄位 | 主鍵 | 外鍵 |
  |---|---|---|---|
  | `jobs` [schema.sql:jobs] | `job_id VARCHAR(100)`, `job_title VARCHAR(255)`, `city VARCHAR(10)`, `salary_type VARCHAR(10)`, `salary_min INT`, `salary_max INT` | `job_id` | 無 |
  | `skills` [schema.sql:skills] | `job_id VARCHAR(100)`, `skill_demand VARCHAR(30)` | `(job_id, skill_demand)` | `job_id` → `jobs(job_id)`，沒有宣告 ON DELETE／ON UPDATE |
  | `trend` [schema.sql:trend] | `year INT`, `industry VARCHAR(50)`, `job_cate VARCHAR(50)`, `people INT`, `salary_month INT`, `salary_year INT` | `(year, industry, job_cate)` | 無 |

- `get_write_connection()` [connection.py:get_write_connection]：回傳新的 `mysql.connector` 連線，給爬蟲寫入用。讀 `.env` 的 `CONNECT_HOST`、`CONNECT_PORT`、`CONNECT_USER`、`CONNECT_PWD`、`CONNECT_DATABASE`。
- `get_api_connection()` [connection.py:get_api_connection]：回傳新的 `mysql.connector` 連線，給 `../main.py` 的 API 用。讀 `.env` 的 `DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PWD`、`DB_DATABASE`。
- `get_db_status()` [db_status.py:get_db_status]：同時（兩個執行緒）檢查主庫（`DB_HOST`/`DB_PORT`）與從庫（`REPLICA_HOST`/`REPLICA_PORT`），回傳 `{checked_at, primary, replica, in_sync}`。
  - 每台的欄位 [db_status.py:check_node]：`role, host, port, online, latency_ms, server_id, version, read_only, gtid, replication, error`。主庫的 `gtid` 是 `@@gtid_binlog_pos`，從庫是 `@@gtid_slave_pos`。
  - 從庫另有 `replication` [db_status.py:_replication_status]：來自 `SHOW SLAVE STATUS`，含 `configured, healthy, io_running, sql_running, seconds_behind, last_io_error, last_sql_error`。
  - `in_sync`：兩台都在線且都有 GTID 時，比對兩者是否相同；否則為 `null`。
  - 帳號：有 `MONITOR_USER`/`MONITOR_PWD` 就用它，否則退回 `DB_USER`/`DB_PWD` [db_status.py:_credentials]。讀從庫的 `SHOW SLAVE STATUS` 需要 `SLAVE MONITOR` 權限，`api_reader` 沒有這個權限，這時 `replication.healthy` 會是 `null`。
- `write_to_database.py` [write_to_database.py:imports]：沒有定義函式，也沒有 `if __name__ == "__main__"`；整支腳本在模組層執行。它呼叫 `crawlers.run_all_crawler.main()` 取得 `jobs`、`skills`、`trend` 三個 DataFrame 並寫入。

## Invariants
- `skills.job_id` 必須已存在於 `jobs.job_id` [schema.sql:skills]。所以寫入順序必須是 `jobs` 先 commit，再寫 `skills`；腳本的順序是 jobs → trend → skills [write_to_database.py:insert order]。
- 資料是用 `df.values.tolist()` 依位置傳入，DataFrame 欄位順序必須和 INSERT 的欄位清單完全一致 [write_to_database.py:sql_jobs/sql_trend/sql_skills]：
  - jobs：`job_id, job_title, city, salary_type, salary_min, salary_max`
  - trend：`year, industry, job_cate, people, salary_month, salary_year`
  - skills：`job_id, skill_demand`
- 只有 `jobs` 會把 pandas 的 `<NA>` 轉成 `None`（寫成 SQL NULL）[write_to_database.py:jobs.astype(object).where]；`trend` 的 `people`、`salary_month`、`salary_year` 會轉成 `int`，遇到 NaN 會直接報錯 [write_to_database.py:trend astype(int)]。
- `.env` 是用 `dotenv_values(".env")` 讀的相對路徑，取決於啟動程式時的工作目錄；它不會讀系統環境變數 [connection.py:config]。缺少任何一個 key 會丟 `KeyError`，`*_PORT` 不是數字會丟 `ValueError`。
- `schema.sql` 和專案根目錄的 `../../../../schema.sql` 內容相同（只差換行字元 LF／CRLF）。程式碼裡沒有任何機制讓兩份保持同步，改其中一份時要手動同步另一份。

## Side Effects
- **import 就會執行**：只要 import `write_to_database`，就會跑完所有爬蟲（對外發網路請求）並寫入資料庫 [write_to_database.py:module-level]。
- 模組載入時從磁碟讀 `.env` [connection.py:config]。
- `jobs`：`INSERT ... ON DUPLICATE KEY UPDATE`，主鍵重複時更新其餘欄位 [write_to_database.py:sql_jobs]。
- `trend`：`INSERT ... ON DUPLICATE KEY UPDATE`，更新 `people`、`salary_month`、`salary_year` [write_to_database.py:sql_trend]。
- `skills`：`INSERT IGNORE`，重複的跳過。`INSERT IGNORE` 也會把外鍵錯誤降為警告，`jobs` 裡沒有的 `job_id` 會被默默略過 [write_to_database.py:sql_skills]。
- 三張表各自 commit，整個流程不是原子操作：後面的步驟失敗時，前面的表已經寫進去了 [write_to_database.py:con.commit]。
- `con.close()` 只在最後呼叫，沒有 `try/finally`；中途出錯時連線不會關閉 [write_to_database.py:con.close]。
- 兩個連線函式每次呼叫都開新連線，沒有連線池，關閉連線是呼叫端的責任 [connection.py:get_write_connection/get_api_connection]。
- `get_db_status()` 每次呼叫對主庫、從庫各開一條連線（逾時 3 秒），只執行唯讀查詢，用完即關 [db_status.py:check_node]。
- 執行 `schema.sql` 會在資料庫不存在時建立它，並建立不存在的表；已存在的資料庫和表維持原樣，不會修改欄位 [schema.sql:CREATE DATABASE]。

## Verification
- Run: `uv run pytest`（在 `backend/` 執行；目前專案裡沒有測試檔）
