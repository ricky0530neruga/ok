import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import mysql.connector

from dragon_data_backend.database.connection import config

# 每台資料庫最多等幾秒；離線的那台不會拖住整個請求太久
CONNECT_TIMEOUT = 3


# 監控帳號：有設 MONITOR_USER 就用它（需要 SLAVE MONITOR 權限才能讀複寫狀態），
# 沒設就退回 API 的唯讀帳號，這時仍能判斷在線與否，但讀不到從庫的複寫細節
def _credentials():
    if config.get("MONITOR_USER"):
        return config["MONITOR_USER"], config.get("MONITOR_PWD", "")
    return config.get("DB_USER"), config.get("DB_PWD")


# mysql-connector 對 SHOW 指令有時會回傳 bytes，統一轉成字串
def _text(value):
    if isinstance(value, (bytes, bytearray)):
        return value.decode()
    return value


# 讀從庫的複寫狀態（SHOW SLAVE STATUS）
def _replication_status(cur):
    try:
        cur.execute("SHOW SLAVE STATUS")
        row = cur.fetchone()
    except mysql.connector.Error as e:
        return {"configured": None, "healthy": None, "error": f"無法讀取複寫狀態：{e.msg}"}

    # 查不到任何一列，代表這台沒有設定要跟誰同步
    if not row:
        return {"configured": False, "healthy": False, "error": "這台資料庫沒有設定複寫"}

    io_running = _text(row["Slave_IO_Running"])
    sql_running = _text(row["Slave_SQL_Running"])
    return {
        "configured": True,
        "healthy": io_running == "Yes" and sql_running == "Yes",
        "io_running": io_running,
        "sql_running": sql_running,
        "seconds_behind": row["Seconds_Behind_Master"],
        "last_io_error": _text(row["Last_IO_Error"]) or None,
        "last_sql_error": _text(row["Last_SQL_Error"]) or None,
        "error": None,
    }


# 檢查單一台資料庫：連得上就算在線，並讀出版本、server_id、GTID 等資訊
def check_node(role, host, port):
    node = {
        "role": role,
        "host": host,
        "port": int(port) if port else None,
        "online": False,
        "latency_ms": None,
        "server_id": None,
        "version": None,
        "read_only": None,
        "gtid": None,
        "replication": None,
        "error": None,
    }
    if not host:
        node["error"] = "沒有設定主機位址（請在 .env 設定）"
        return node

    user, password = _credentials()
    start = time.perf_counter()
    try:
        con = mysql.connector.connect(
            host=host,
            port=node["port"],
            user=user,
            password=password,
            connection_timeout=CONNECT_TIMEOUT,
        )
    except mysql.connector.Error as e:
        node["error"] = e.msg or str(e)
        return node

    try:
        cur = con.cursor(dictionary=True)
        cur.execute(
            "SELECT @@server_id AS server_id, @@version AS version, @@read_only AS read_only, "
            "@@gtid_binlog_pos AS gtid_binlog_pos, @@gtid_slave_pos AS gtid_slave_pos"
        )
        row = cur.fetchone()
        # 回應時間 = 建立連線 + 一次查詢
        node["latency_ms"] = round((time.perf_counter() - start) * 1000)
        node["online"] = True
        node["server_id"] = row["server_id"]
        node["version"] = _text(row["version"])
        node["read_only"] = bool(row["read_only"])
        # 主庫看自己寫到哪（binlog），從庫看自己套用到哪（slave pos）
        gtid = row["gtid_slave_pos"] if role == "replica" else row["gtid_binlog_pos"]
        node["gtid"] = _text(gtid) or None
        if role == "replica":
            node["replication"] = _replication_status(cur)
    except mysql.connector.Error as e:
        node["error"] = e.msg or str(e)
    finally:
        con.close()

    return node


# 同時檢查主庫與從庫，並比對兩邊 GTID 判斷是否同步
def get_db_status():
    targets = [
        ("primary", config.get("DB_HOST"), config.get("DB_PORT", "3306")),
        ("replica", config.get("REPLICA_HOST"), config.get("REPLICA_PORT", "3306")),
    ]
    with ThreadPoolExecutor(max_workers=len(targets)) as pool:
        primary, replica = pool.map(lambda t: check_node(*t), targets)

    in_sync = None
    if primary["online"] and replica["online"] and primary["gtid"] and replica["gtid"]:
        in_sync = primary["gtid"] == replica["gtid"]

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "primary": primary,
        "replica": replica,
        "in_sync": in_sync,
    }
