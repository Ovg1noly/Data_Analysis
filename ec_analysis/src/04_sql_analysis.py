# -*- coding: utf-8 -*-
"""
04_sql_analysis.py —— 执行 sql/02_analysis.sql 中的多维指标查询，结果导出 CSV
输出: data/results/q01_monthly_trend.csv ... 以及 sql_result_index.json
"""
import json
import os
import re
import sys
import time

import pandas as pd
from sqlalchemy import create_engine

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DB, RES_DIR, SQL_DIR

# ---------------------------------------------------------------- 解析 SQL 分块
sql_text = open(os.path.join(SQL_DIR, "02_analysis.sql"), encoding="utf-8").read()
blocks = re.split(r"--\s*>>>\s*(\w+)", sql_text)
queries = {}
for i in range(1, len(blocks), 2):
    name = blocks[i]
    body = "\n".join(l for l in blocks[i + 1].splitlines()
                     if not l.strip().startswith("--")).strip().rstrip(";")
    if body:
        queries[name] = body

# ---------------------------------------------------------------- 连接
url = (f"mysql+pymysql://{DB['user']}:{DB['password']}@"
       f"{DB['host']}:{DB['port']}/{DB['database']}?charset=utf8mb4")
engine = create_engine(url, pool_pre_ping=True)
print(f"共 {len(queries)} 个查询，开始执行 ...\n", flush=True)

summary = {}
for name, q in queries.items():
    t0 = time.time()
    df = pd.read_sql(q, engine)
    path = os.path.join(RES_DIR, f"{name}.csv")
    df.to_csv(path, index=False, encoding="utf-8-sig")
    cost = time.time() - t0
    summary[name] = {"rows": len(df), "cols": list(df.columns),
                     "file": os.path.basename(path), "seconds": round(cost, 2)}
    print(f"[{name:<28}] {len(df):>4} 行 × {len(df.columns):>2} 列  {cost:>6.2f}s", flush=True)
    with pd.option_context("display.width", 220, "display.max_columns", 30,
                           "display.unicode.east_asian_width", True):
        print(df.head(8).to_string(index=False), flush=True)
    print(flush=True)

with open(os.path.join(RES_DIR, "sql_result_index.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print("[OK] 全部查询结果已导出至 data/results/", flush=True)
