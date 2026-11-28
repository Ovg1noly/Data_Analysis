# -*- coding: utf-8 -*-
"""
03_load_mysql.py —— 建库建表 + 数据入库 + 一致性校验
依赖: config.py
"""
import os
import re
import sys
import time

import pandas as pd
import pymysql
from pymysql.constants import CLIENT

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DB, CLEAN_DIR, RES_DIR, SQL_DIR

t0 = time.time()
log_lines = []
def log(s=""):
    print(s)
    log_lines.append(str(s))

log("=" * 78)
log("MySQL 建库入库")
log("=" * 78)

# ---------------------------------------------------------------- 连接
conn = pymysql.connect(host=DB["host"], port=DB["port"], user=DB["user"],
                       password=DB["password"], charset="utf8mb4",
                       autocommit=True, local_infile=True,
                       client_flag=CLIENT.LOCAL_FILES)
cur = conn.cursor()
cur.execute("SET NAMES utf8mb4")
cur.execute("SET GLOBAL local_infile = 1")
log(f"已连接 MySQL: {DB['host']}:{DB['port']} / {DB['user']}")

# ---------------------------------------------------------------- 建表
schema = open(os.path.join(SQL_DIR, "01_schema.sql"), encoding="utf-8").read()
# 去掉整行注释后再按分号切分语句
schema = "\n".join(l for l in schema.splitlines() if not l.strip().startswith("--"))
stmts = [s.strip() for s in re.split(r";\s*\n", schema) if s.strip()]
for stmt in stmts:
    cur.execute(stmt)
cur.execute("USE ec_retail")
log(f"建表完成，执行 {len(stmts)} 条 DDL")

# ---------------------------------------------------------------- 维度：日期
dates = pd.date_range("2020-01-01", "2020-11-30", freq="D")
wd_cn = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
mn_cn = {1: "1月", 2: "2月", 3: "3月", 4: "4月", 5: "5月", 6: "6月", 7: "7月",
         8: "8月", 9: "9月", 10: "10月", 11: "11月", 12: "12月"}
rows = [(d.date(), d.year, d.month, mn_cn[d.month], d.day, d.isoweekday(),
         wd_cn[d.isoweekday() - 1], 1 if d.isoweekday() >= 6 else 0, d.isocalendar()[1])
        for d in dates]
cur.executemany("INSERT INTO dim_date VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", rows)
log(f"dim_date      {len(rows):>9,} 行")

# ---------------------------------------------------------------- 读清洗结果
log("\n读取清洗结果 ...")
clean = pd.read_csv(
    os.path.join(CLEAN_DIR, "clean_orders.csv"),
    usecols=["order_id", "product_id", "category_id", "category_code", "l1", "l2", "l3",
             "brand", "price", "user_id", "event_time", "date", "hour"],
    dtype={"order_id": "int64", "product_id": "int64", "category_id": "Int64",
           "user_id": "Int64", "hour": "int8"},
    parse_dates=["event_time", "date"],
)
log(f"明细 {len(clean):,} 行")

# ---------------------------------------------------------------- 维度：品类
cat = (clean.dropna(subset=["category_id"])
       .drop_duplicates("category_id")[["category_id", "category_code", "l1", "l2", "l3"]])
cat["category_id"] = cat["category_id"].astype("int64")
cat_rows = [(0, "unknown", "unknown", None, None)] + [
    (int(r.category_id), r.category_code, r.l1,
     r.l2 if isinstance(r.l2, str) and r.l2 else None,
     r.l3 if isinstance(r.l3, str) and r.l3 else None)
    for r in cat.itertuples()]
cur.executemany("INSERT INTO dim_category VALUES (%s,%s,%s,%s,%s)", cat_rows)
log(f"dim_category  {len(cat_rows):>9,} 行（含 unknown 占位）")

# ---------------------------------------------------------------- 维度：商品
dim_p = pd.read_csv(os.path.join(CLEAN_DIR, "dim_product.csv"),
                    dtype={"product_id": "int64", "category_id": "Int64"})
p_rows = []
for r in dim_p.itertuples():
    p_rows.append((
        int(r.product_id),
        int(r.category_id) if pd.notna(r.category_id) else None,
        r.category_code, r.l1,
        r.l2 if isinstance(r.l2, str) and r.l2 else None,
        r.l3 if isinstance(r.l3, str) and r.l3 else None,
        r.brand, int(r.n_records), round(float(r.avg_price), 2),
        pd.to_datetime(r.first_sale).to_pydatetime(),
        pd.to_datetime(r.last_sale).to_pydatetime(),
    ))
cur.executemany(
    "INSERT INTO dim_product VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", p_rows)
log(f"dim_product   {len(p_rows):>9,} 行")

# ---------------------------------------------------------------- 事实表：LOAD DATA
log("\n导出事实表 TSV 并批量装载 ...")
fact = clean[["order_id", "product_id", "category_id", "event_time", "date", "hour", "price", "user_id"]].copy()
fact["event_time"] = fact["event_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
fact["date"] = pd.to_datetime(fact["date"]).dt.strftime("%Y-%m-%d")
fact["price"] = fact["price"].map(lambda x: f"{x:.2f}")
tsv = os.path.join(CLEAN_DIR, "_fact_sales.tsv")
fact.to_csv(tsv, sep="\t", header=False, index=False, na_rep="", encoding="utf-8", lineterminator="\n")
log(f"TSV 文件 {os.path.getsize(tsv)/1024**2:.0f} MB")

cur.execute("SET SESSION sql_mode = ''")
cur.execute("SET autocommit = 0")
cur.execute("SET unique_checks = 0")
cur.execute("SET foreign_key_checks = 0")
t1 = time.time()
cur.execute(f"""
LOAD DATA LOCAL INFILE '{tsv.replace(os.sep, '/')}'
INTO TABLE fact_sales
CHARACTER SET utf8mb4
FIELDS TERMINATED BY '\\t' ESCAPED BY ''
LINES TERMINATED BY '\\n'
(@order_id, @product_id, @category_id, @event_time, @date_key, @hour, @price, @user_id)
SET order_id    = @order_id,
    product_id  = @product_id,
    category_id = NULLIF(@category_id, ''),
    event_time  = @event_time,
    date_key    = @date_key,
    hour        = @hour,
    price       = @price,
    user_id     = NULLIF(@user_id, '')
""")
conn.commit()
log(f"fact_sales    {cur.rowcount:>9,} 行  装载耗时 {time.time()-t1:.1f}s")
cur.execute("SELECT COUNT(*) FROM fact_sales WHERE user_id IS NULL")
log(f"user_id 为空的行: {cur.fetchone()[0]:,}（应为缺失原始值）")
cur.execute("SELECT COUNT(*) FROM fact_sales WHERE category_id IS NULL")
log(f"category_id 为空的行: {cur.fetchone()[0]:,}")

# ---------------------------------------------------------------- 建索引
log("\n创建事实表二级索引 ...")
t2 = time.time()
for idx, col in [("idx_event_time", "event_time"), ("idx_date_key", "date_key"),
                 ("idx_order", "order_id"), ("idx_product", "product_id"),
                 ("idx_cat", "category_id"), ("idx_user", "user_id")]:
    cur.execute(f"ALTER TABLE fact_sales ADD INDEX {idx} ({col})")
log(f"6 个索引创建完成，耗时 {time.time()-t2:.1f}s")
cur.execute("ANALYZE TABLE fact_sales")

# ---------------------------------------------------------------- 校验
log("\n" + "=" * 78)
log("入库一致性校验")
log("=" * 78)
cur.execute("SELECT COUNT(*), COUNT(DISTINCT order_id), COUNT(DISTINCT product_id), SUM(price) FROM fact_sales")
r = cur.fetchone()
log(f"事实表行数      MySQL {r[0]:>12,}   本地 {len(clean):>12,}   差异 {r[0]-len(clean):+,}")
log(f"订单数          MySQL {r[1]:>12,}   本地 {clean.order_id.nunique():>12,}")
log(f"商品数          MySQL {r[2]:>12,}   本地 {clean.product_id.nunique():>12,}")
log(f"GMV(元)         MySQL {float(r[3]):>12,.2f}   本地 {clean.price.sum():>12,.2f}   差异 {float(r[3])-clean.price.sum():+.2f}")
cur.execute("SELECT COUNT(*) FROM v_sales WHERE brand IS NULL OR l1 IS NULL")
log(f"视图关联未命中行: {cur.fetchone()[0]:,}（应为 0）")
cur.execute("""SELECT l1, COUNT(*) c, ROUND(SUM(price),2) gmv FROM v_sales
               GROUP BY l1 ORDER BY gmv DESC LIMIT 6""")
log("\n视图校验 —— 一级品类 Top6：")
for row in cur.fetchall():
    log(f"  {row[0]:<14}{row[1]:>10,} 件  {float(row[2]):>16,.2f} 元")

cur.execute("""SELECT table_name, table_rows, ROUND(data_length/1024/1024,1) mb
               FROM information_schema.tables
               WHERE table_schema='ec_retail' AND table_type='BASE TABLE'""")
log("\n库表信息：")
for row in cur.fetchall():
    log(f"  {row[0]:<14}{row[1]:>10,} 行   {row[2]:>7} MB")

log(f"\n总耗时 {time.time()-t0:.1f}s")
with open(os.path.join(RES_DIR, "load_mysql_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log_lines))
cur.close()
conn.close()
log("[OK] 入库完成")
