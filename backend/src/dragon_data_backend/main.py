from fastapi import FastAPI
from dragon_data_backend.database.connection import get_api_connection
from dragon_data_backend.database.db_status import get_db_status
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="台灣 Python / AI 工程師職缺與技能需求與產業趨勢",
    description="""
### 資料用途：
用於對台灣 Python/AI 工程師職缺、技能需求與產業趨勢分析。
### 資料來源：
- Yourator 求職平台
- iPAS 人才職缺
- 2022～2025 年勞動部相關產業薪資與人數的統計資料。
### 資料特點與限制：
- 薪資過半為面議，無法太多確切薪資的職缺資料。
- 勞動部的資料為年度，無法細分季度或月度，有可能資料點會過少。
""",
    version="0.1.0"
)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET"],
    allow_headers=["*"]
)

# 根路由
@app.get("/")
def get_root():
    return {
        "message": "歡迎來到台灣工程師職缺技能 API",
        "status": "OK",
    }

# 主從資料庫的在線與同步狀態; 任一台連不上也會回 200, 由 data 裡的 online / error 表示
@app.get("/api/db/status")
def get_status_of_databases():
    return {
        "status": "OK",
        "data": get_db_status()
    }

# 產業趨勢, trend 表直接照搬
@app.get("/api/job/trend")
def get_trend(
    year: int | None = None,   # 用 | None = None 來讓它是可選參數
    industry: str | None = None,
    category: str | None = None
):
    sql = """
        SELECT * FROM trend
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()

        # 第一個查詢參數, 篩選年
        if year is not None:
            rows = [i for i in rows if i["year"] == year]

        # 第二個查詢參數, 篩選產業
        if industry is not None:
            rows = [i for i in rows if i["industry"] == industry]

        # 第三個查詢參數, 篩選職類
        if category is not None:
            rows = [i for i in rows if i["job_cate"] == category]

    finally:
        con.close()

    return {
        "status": "OK",
        "count": len(rows),
        "data": rows
    }

# 技能需求排行
@app.get("/api/job/skills")
def get_skills(
    skill: str | None = None
):
    sql = """
        SELECT skill_demand, COUNT(*) AS amount
        FROM skills
        GROUP BY skill_demand
        ORDER BY amount DESC
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()

        # 新增一對鍵值對來表示比例
        total_amount = 0
        for i in rows:
            total_amount += i["amount"]
        for i in rows:
            i["perc"] = i["amount"] / total_amount
            
        if skill is not None:
            rows = [i for i in rows if i["skill_demand"] == skill]
    finally:
        con.close()

    return {
        "status": "OK",
        "count": len(rows),
        "data": rows
    }

# 工作職缺細項, jobs 表直接照搬
@app.get("/api/job/info")
def get_info(
    city: str | None = None,   # 用 | None = None 來讓它是可選參數
    stype: str | None = None
):
    sql = """
        SELECT * FROM jobs
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()

        # 第一個查詢參數, 篩選地區
        if city is not None:
            rows = [i for i in rows if i["city"] == city]

        # 第二個查詢參數, 篩選薪水類型
        if stype is not None:
            rows = [i for i in rows if i["salary_type"] == stype]
    finally:    
        con.close()

    return {
        "status": "OK",
        "count": len(rows),
        "data": rows
    }

# 平均月薪與技能分析
@app.get("/api/job/skills/salary")
def get_skills_and_salary(
    skill: str | None = None
):
    sql = """
        SELECT skill_demand, AVG(salary_min) AS avg_min, AVG(salary_max) AS avg_max
        FROM skills
        JOIN jobs ON skills.job_id = jobs.job_id
        WHERE salary_type = '月薪' AND salary_min IS NOT NULL AND salary_max IS NOT NULL
        GROUP BY skill_demand
        ORDER BY avg_min DESC
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()

        if skill is not None:
            rows = [i for i in rows if i["skill_demand"] == skill]
    finally:
        con.close()

    return {
        "status": "OK",
        "count": len(rows),
        "data": rows
    }

# 地點與技能分析 (分組長條圖)
@app.get("/api/job/skills/city")
def get_skills_and_city(
    skill: str | None = None
):
    sql = """
        SELECT skill_demand, city, COUNT(*) AS amount
        FROM skills
        JOIN jobs ON skills.job_id = jobs.job_id
        WHERE city IS NOT NULL AND city != '海外'
        GROUP BY city, skill_demand
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()

        if skill is not None:
            rows = [i for i in rows if i["skill_demand"] == skill]
    finally:
        con.close()

    # 整理 rows 成好畫分組長條圖的資料格式
    result = []
    for haha in rows:
        if haha["city"] not in [i["city"] for i in result]:
            item = {
                "city": haha["city"],
                haha["skill_demand"]: haha["amount"]
            }
            result.append(item)
        else:
            for i in result:
                if i["city"] == haha["city"]:
                    i[haha["skill_demand"]] = haha["amount"]

    return {
        "status": "OK",
        "count": len(result),
        "data": result
    }

# 薪資分佈, 以薪資高低平均來算, 每 10000 為一個區間 (只看月薪)
@app.get("/api/job/salary")
def get_salary():
    # FLOOR(): 向下取整數
    # LEAST(): 取兩者中最小的值, 如下跟 100000 比, 因為以 100000 作為分水嶺, 超過 10 萬都歸類於 10 萬這個區間
    # 先除 10000 並向下取整後, 對應到什麼區間, 再乘以 10000 歸回數值 (如 32014.5 即屬於 30000 這個區間)
    sql = """
        SELECT LEAST(FLOOR((salary_min + salary_max) / 2 / 10000) * 10000, 100000) AS range_start, 
               COUNT(*) AS amount
        FROM jobs
        WHERE salary_type = '月薪' AND salary_min IS NOT NULL AND salary_max IS NOT NULL
        GROUP BY range_start
        ORDER BY range_start
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()
    finally:
        con.close()

    # 加上 label, 讓前端可以用來當標籤
    n = 3
    for i in rows:
        if i["range_start"] == 100000:
            i["label"] = f"10 萬以上"
        else:
            i["label"] = f"{n} 萬 ~ {n + 1} 萬"
            n += 1

    return {
        "status": "OK",
        "count": len(rows),
        "data": rows
    }

# 地點與職缺數量
@app.get("/api/job/city")
def get_city(
    city: str | None = None
):
    sql = """
        SELECT city, COUNT(job_id) AS amount
        FROM jobs
        WHERE city IS NOT NULL AND city != '海外'
        GROUP BY city
        ORDER BY amount DESC
    """

    con = get_api_connection()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()

        if city is not None:
            rows = [i for i in rows if i["city"] == city]
    finally:
        con.close()

    return {
        "status": "OK",
        "count": len(rows),
        "data": rows
    }