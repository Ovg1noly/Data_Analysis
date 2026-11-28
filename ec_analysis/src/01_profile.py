# -*- coding: utf-8 -*-
"""
01_profile.py —— 原始数据探查与质量体检
输入: kz.csv
输出: data/results/profile_report.txt / profile_metrics.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(BASE), "kz.csv")
OUT_DIR = os.path.join(BASE, "data", "results")
os.makedirs(OUT_DIR, exist_ok=True)

COLS = ["event_time", "order_id", "product_id", "category_id",
        "category_code", "brand", "price", "user_id"]

lines = []
def log(s=""):
    print(s)
    lines.append(str(s))


log("=" * 78)
log("原始数据集质量体检报告  (kz.csv)")
log("=" * 78)
log(f"文件大小: {os.path.getsize(SRC) / 1024 / 1024:.1f} MB")

# ---------- 1. 字段结构校验（检测脏行/串列） ----------
log("\n[1] 字段结构校验")
bad_rows = 0
total = 0
with open(SRC, "r", encoding="utf-8", errors="replace") as f:
    header = f.readline().strip()
    n_col = len(header.split(","))
    for line in f:
        total += 1
        if line.count(",") + 1 != n_col:
            bad_rows += 1
log(f"表头: {header}")
log(f"字段数: {n_col}")
log(f"数据行数: {total:,}")
log(f"字段数异常行: {bad_rows:,}  ({bad_rows / max(total,1) * 100:.4f}%)")

# ---------- 2. 读取 ----------
log("\n[2] 载入数据")
df = pd.read_csv(
    SRC,
    header=0,
    names=COLS,
    dtype={"order_id": "str", "product_id": "str", "category_id": "str",
           "user_id": "str", "category_code": "object", "brand": "object"},
    engine="c",
)
log(f"读取成功: {df.shape[0]:,} 行 × {df.shape[1]} 列")
log(f"内存占用: {df.memory_usage(deep=True).sum() / 1024**2:.0f} MB")

# ---------- 3. 字段类型与缺失 ----------
log("\n[3] 字段概览与缺失情况")
log(f"{'字段':<16}{'非空数':>12}{'缺失数':>12}{'缺失率':>10}  示例")
for c in COLS:
    n_null = int(df[c].isna().sum())
    sample = str(df[c].dropna().iloc[0])[:26] if df[c].notna().any() else "-"
    log(f"{c:<16}{len(df)-n_null:>12,}{n_null:>12,}{n_null/len(df)*100:>9.2f}%  {sample}")

# ---------- 4. 重复情况 ----------
log("\n[4] 重复记录")
dup_exact = int(df.duplicated().sum())
dup_key = int(df.duplicated(subset=["order_id", "product_id", "event_time"]).sum())
dup_oid = int(df.duplicated(subset=["order_id", "product_id"]).sum())
log(f"完全重复行          : {dup_exact:,}  ({dup_exact/len(df)*100:.2f}%)")
log(f"order+product+时间重复: {dup_key:,}  ({dup_key/len(df)*100:.2f}%)")
log(f"order+product 重复   : {dup_oid:,}  ({dup_oid/len(df)*100:.2f}%)")
log(f"去重后剩余行数      : {len(df)-dup_exact:,}")

# ---------- 5. 时间范围 ----------
log("\n[5] 时间维度")
t = pd.to_datetime(df["event_time"], format="%Y-%m-%d %H:%M:%S UTC", errors="coerce")
log(f"时间解析失败行: {int(t.isna().sum()):,}")
log(f"时间范围(UTC): {t.min()}  ~  {t.max()}")
log(f"覆盖天数: {(t.max() - t.min()).days + 1}")
log("按月分布(UTC):")
mc = t.dt.to_period("M").value_counts().sort_index()
for k, v in mc.items():
    log(f"  {k}  {v:>10,}")
log("按星期分布(UTC): " + ", ".join(
    f"{k}{v:,}" for k, v in t.dt.dayofweek.value_counts().sort_index().items()))

# ---------- 6. 价格分布与异常 ----------
log("\n[6] 价格分布")
p = pd.to_numeric(df["price"], errors="coerce")
log(f"价格解析失败: {int(p.isna().sum()):,}")
log(f"price <= 0    : {int((p <= 0).sum()):,}")
qs = [0, .001, .01, .25, .5, .75, .99, .999, .9999, 1]
for q in qs:
    log(f"  P{q*100:<7.3f} = {p.quantile(q):>12,.2f}")
log(f"均值={p.mean():.2f}  标准差={p.std():.2f}  偏度={p.skew():.2f}")
log(f">5000 的记录: {int((p>5000).sum()):,}   >10000: {int((p>10000).sum()):,}")
log("价格最高的 5 条记录:")
log(df.assign(price=p).nlargest(5, "price")[["event_time", "brand", "category_code", "price"]].to_string(index=False))

# ---------- 7. 维度基数 ----------
log("\n[7] 维度基数")
for c in ["order_id", "product_id", "user_id", "category_id", "category_code", "brand"]:
    log(f"{c:<16} 唯一值 {df[c].nunique():>10,}")

# ---------- 8. 分类与品牌缺失结构 ----------
log("\n[8] 分类层级")
cc = df["category_code"].dropna()
log(f"category_code 缺失: {len(df)-len(cc):,} ({(len(df)-len(cc))/len(df)*100:.2f}%)")
lvl = cc.str.count(r"\.") + 1
log("层级深度分布: " + ", ".join(f"{int(k)}级:{int(v):,}" for k, v in lvl.value_counts().sort_index().items()))
l1 = cc.str.split(".").str[0]
log("一级品类 Top10:")
for k, v in l1.value_counts().head(10).items():
    log(f"  {k:<14}{v:>10,}")
log(f"\nbrand 缺失: {int(df['brand'].isna().sum()):,} ({df['brand'].isna().mean()*100:.2f}%)")
log("品牌 Top10:")
for k, v in df["brand"].value_counts().head(10).items():
    log(f"  {k:<14}{v:>10,}")

# ---------- 9. 单行订单占比（判断是否购物车数据缺失） ----------
log("\n[9] 订单结构")
g = df.drop_duplicates(["order_id", "product_id"]).groupby("order_id").size()
log(f"订单总数: {g.size:,}")
log(f"单行订单(仅1件商品): {int((g==1).sum()):,} ({(g==1).mean()*100:.2f}%)")
log(f"每单商品数: 均值={g.mean():.2f} 中位={g.median():.0f} 最大={g.max()}")
log(f"同一订单跨品牌数>1 的订单: {int((df.drop_duplicates(['order_id','brand']).groupby('order_id').size()>1).sum()):,}")

with open(os.path.join(OUT_DIR, "profile_report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

metrics = {
    "raw_rows": int(total),
    "bad_field_rows": int(bad_rows),
    "dup_exact": dup_exact,
    "dup_key": dup_key,
    "dup_order_product": dup_oid,
    "null_category_code": int(df["category_code"].isna().sum()),
    "null_brand": int(df["brand"].isna().sum()),
    "price_le0": int((p <= 0).sum()),
    "price_gt10000": int((p > 10000).sum()),
    "time_min": str(t.min()),
    "time_max": str(t.max()),
    "orders": int(g.size),
    "users": int(df["user_id"].nunique()),
    "products": int(df["product_id"].nunique()),
    "brands": int(df["brand"].nunique()),
    "gmv_raw": float((p * 0).sum() + p.sum()),
    "single_item_order_ratio": float((g == 1).mean()),
    "p999": float(p.quantile(0.999)),
    "p9999": float(p.quantile(0.9999)),
    "p50": float(p.median()),
    "mean_price": float(p.mean()),
}
with open(os.path.join(OUT_DIR, "profile_metrics.json"), "w", encoding="utf-8") as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)
log("\n[OK] 报告已保存 data/results/profile_report.txt")
