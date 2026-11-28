# -*- coding: utf-8 -*-
"""
02_clean.py —— 数据清洗 + 维度派生
输入: kz.csv
输出: data/clean/clean_orders.csv     清洗后事实明细
      data/clean/dim_product.csv      商品维度
      data/results/cleaning_log.txt   清洗漏斗与规则日志
      data/results/cleaning_stats.json
"""
import json
import os
import time

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(BASE), "kz.csv")
CLEAN_DIR = os.path.join(BASE, "data", "clean")
RES_DIR = os.path.join(BASE, "data", "results")
TMP = os.path.join(CLEAN_DIR, "_normalized.csv")
os.makedirs(CLEAN_DIR, exist_ok=True)
os.makedirs(RES_DIR, exist_ok=True)

COLS = ["event_time", "order_id", "product_id", "category_id",
        "category_code", "brand", "price", "user_id"]

log_lines = []
def log(s=""):
    print(s)
    log_lines.append(str(s))

# 研究区间：任务书为 2020-04~11，实测数据覆盖 2020-01-05 ~ 2020-11-21
# 主分析区间取全量有效记录（2020-01-01 ~ 2020-11-30），4-11 月单列对比
START = pd.Timestamp("2020-01-01")
END = pd.Timestamp("2020-12-01")

t0 = time.time()
log("=" * 80)
log("数据清洗流程日志")
log("=" * 80)

# ---------------------------------------------------------------- 步骤 1
log("\n[步骤 1] 结构修复：补齐缺失逗号导致的列塌陷")
n_in = 0
n_fixed = 0
with open(SRC, "r", encoding="utf-8", errors="replace") as fin, \
        open(TMP, "w", encoding="utf-8", newline="") as fout:
    header = fin.readline()
    fout.write(header)
    for line in fin:
        n_in += 1
        if line.count(",") == 5:          # 6 字段 → 8 字段
            f = line.rstrip("\r\n").split(",")
            f = f[:3] + ["", "", ""] + f[4:]   # 补 category_id/category_code/brand
            fout.write(",".join(f) + "\n")
            n_fixed += 1
        else:
            fout.write(line)
log(f"原始记录 {n_in:,} 行，其中 6 字段错位行 {n_fixed:,} 行已完成结构补齐")
log(f"临时规范化文件: {TMP}  ({os.path.getsize(TMP)/1024**2:.0f} MB)")

# ---------------------------------------------------------------- 步骤 2
log("\n[步骤 2] 载入并统一数据类型")
df = pd.read_csv(
    TMP,
    dtype={"order_id": "int64", "product_id": "int64", "category_id": "Int64",
           "category_code": "object", "brand": "object", "user_id": "Int64"},
    na_values=[""], keep_default_na=True,
)
df["price"] = pd.to_numeric(df["price"], errors="coerce").astype("float64")
n0 = len(df)
log(f"载入 {n0:,} 行 × {df.shape[1]} 列；内存 {df.memory_usage(deep=True).sum()/1024**2:.0f} MB")

steps = [("原始记录", n0)]

# ---------------------------------------------------------------- 步骤 3
log("\n[步骤 3] 时间字段解析与异常时间剔除")
df["event_time_utc"] = pd.to_datetime(df["event_time"], format="%Y-%m-%d %H:%M:%S UTC", errors="coerce")
bad_time = df["event_time_utc"].isna() | (df["event_time_utc"].dt.year != 2020)
n_bad_time = int(bad_time.sum())
log(f"时间解析失败或非 2020 年（1970-01-01 占位脏值）: {n_bad_time:,} 行 → 剔除")
df = df[~bad_time].copy()
log(f"时间范围(UTC): {df['event_time_utc'].min()} ~ {df['event_time_utc'].max()}")
steps.append(("剔除异常时间", len(df)))

# 订单表无事件类型字段，本数据集已为"购买"事件；每条明细即 1 件商品
# 时区统一：原始为 UTC，零售经营分析需按北京时间(UTC+8)考察下单时段
df["event_time"] = df["event_time_utc"] + pd.Timedelta(hours=8)

# ---------------------------------------------------------------- 步骤 4
log("\n[步骤 4] 价格异常值处理")
n_le0 = int((df["price"].isna() | (df["price"] <= 0)).sum())
log(f"价格为空或 <=0: {n_le0:,} 行 → 剔除")
df = df[df["price"].notna() & (df["price"] > 0)].copy()
steps.append(("剔除空价/非正价格", len(df)))

# 品类内 IQR 极端值（要求同时 >2000 元，避免误伤正常高端商品）
cc2 = df["category_code"].fillna("unknown")
grp = df.groupby(cc2)["price"]
q1, q3 = grp.transform(lambda s: s.quantile(.25)), grp.transform(lambda s: s.quantile(.75))
upper = q3 + 3 * (q3 - q1)
out_iqr = (df["price"] > upper) & (df["price"] > 2000)
out_abs = df["price"] >= 10000
out = out_iqr | out_abs
log(f"品类内 IQR 上限(>2000元) 越界: {int(out_iqr.sum()):,} 行")
log(f"绝对阈值 >=10000 元: {int(out_abs.sum()):,} 行")
log(f"合计判定价格异常: {int(out.sum()):,} 行 → 剔除（最高单价 {df.loc[out,'price'].max():,.2f} 元）")
log("异常价格样例:")
for _, r in df.loc[out].nlargest(5, "price")[["event_time", "brand", "category_code", "price"]].iterrows():
    log(f"   {r.event_time} | {str(r.brand):<10} | {str(r.category_code):<34} | {r.price:>10,.2f}")
df = df[~out].copy()
steps.append(("剔除价格异常", len(df)))

# ---------------------------------------------------------------- 步骤 5
log("\n[步骤 5] 重复记录去重")
dup_all = int(df.duplicated().sum())
df = df.drop_duplicates()
log(f"完全重复行（8 个字段全相同）: {dup_all:,} 行 → 保留首条")
# 同一订单同一商品在完全相同时间戳重复（业务上的重复写入）
dup_key = int(df.duplicated(subset=["order_id", "product_id", "event_time_utc"]).sum())
log(f"订单+商品+时间三键重复: {dup_key:,} 行")
steps.append(("去重", len(df)))
log(f"去重后订单数: {df['order_id'].nunique():,}")

# ---------------------------------------------------------------- 步骤 6
log("\n[步骤 6] 缺失值处理")
miss_cc = int(df["category_code"].isna().sum())
miss_brand = int(df["brand"].isna().sum())
miss_user = int(df["user_id"].isna().sum())
log(f"category_code 缺失 {miss_cc:,} ({miss_cc/len(df)*100:.2f}%) → 填充 'unknown'，品类分析中单列为'未分类'")
log(f"brand 缺失 {miss_brand:,} ({miss_brand/len(df)*100:.2f}%) → 填充 'unknown'")
log(f"user_id 缺失 {miss_user:,} ({miss_user/len(df)*100:.2f}%) → 保留（不影响订单级/商品级指标，"
    f"用户级指标基于有 user_id 的 {len(df)-miss_user:,} 行子样本计算）")
df["category_code"] = df["category_code"].fillna("unknown").str.strip().str.lower()
df["brand"] = df["brand"].fillna("unknown").str.strip().str.lower()
df.loc[df["brand"].isin(["", "nan"]), "brand"] = "unknown"

# ---------------------------------------------------------------- 步骤 7
log("\n[步骤 7] 派生分析维度")
df["l1"] = df["category_code"].str.split(".").str[0]
df["l2"] = df["category_code"].str.split(".").str[1].fillna("")
df["l3"] = df["category_code"].str.split(".").str[2].fillna("")
df.loc[df["category_code"] == "unknown", ["l1", "l2", "l3"]] = "unknown"
df["date"] = df["event_time"].dt.normalize()
df["month"] = df["event_time"].dt.strftime("%Y-%m")
df["hour"] = df["event_time"].dt.hour.astype("int8")
df["weekday"] = df["event_time"].dt.dayofweek.astype("int8")
df["is_weekend"] = (df["weekday"] >= 5).astype("int8")
df["year_month_day"] = df["date"]

bands = [-np.inf, 50, 100, 300, 500, 1000, 2000, 5000, np.inf]
labels = ["<50", "50-100", "100-300", "300-500", "500-1000", "1000-2000", "2000-5000", ">5000"]
df["price_band"] = pd.cut(df["price"], bins=bands, labels=labels, right=False).astype(str)
df["is_4_11"] = df["event_time"].between("2020-04-01", "2020-11-30 23:59:59").astype("int8")
log("派生字段: l1/l2/l3 品类层级、date/month/hour/weekday/is_weekend、price_band 价格带、is_4_11 研究区间标记")

# ---------------------------------------------------------------- 输出
log("\n[步骤 8] 结果输出")
out_cols = ["order_id", "product_id", "event_time_utc", "event_time", "category_id",
            "category_code", "l1", "l2", "l3", "brand", "price", "user_id",
            "date", "month", "hour", "weekday", "is_weekend", "price_band", "is_4_11"]
clean = df[out_cols].sort_values(["event_time_utc", "order_id"])
clean_path = os.path.join(CLEAN_DIR, "clean_orders.csv")
clean.to_csv(clean_path, index=False, encoding="utf-8-sig")
log(f"清洗明细: {clean_path}  {len(clean):,} 行  {os.path.getsize(clean_path)/1024**2:.0f} MB")

dim_p = (clean.groupby("product_id")
         .agg(category_id=("category_id", "first"),
              category_code=("category_code", lambda s: s.mode().iat[0]),
              l1=("l1", lambda s: s.mode().iat[0]),
              l2=("l2", lambda s: s.mode().iat[0]),
              l3=("l3", lambda s: s.mode().iat[0]),
              brand=("brand", lambda s: s.mode().iat[0]),
              n_records=("price", "size"),
              avg_price=("price", "mean"),
              first_sale=("event_time", "min"),
              last_sale=("event_time", "max"))
         .reset_index())
dim_p.to_csv(os.path.join(CLEAN_DIR, "dim_product.csv"), index=False, encoding="utf-8-sig")
log(f"商品维度: dim_product.csv  {len(dim_p):,} 个 SKU")

steps.append(("最终有效记录", len(clean)))

# ---------------------------------------------------------------- 汇总
log("\n" + "=" * 80)
log("清洗漏斗（记录级）")
log("=" * 80)
prev = None
for name, n in steps:
    delta = "" if prev is None else f"  ({n - prev:+,})"
    log(f"{name:<22}{n:>12,}{delta}")
    prev = n
log(f"清洗保留率: {len(clean)/n_in*100:.2f}%")

log(f"\n最终数据集概览")
log(f"  记录数 {len(clean):,} | 订单数 {clean['order_id'].nunique():,} | SKU {clean['product_id'].nunique():,} "
    f"| 品牌 {clean['brand'].nunique():,} | 有ID用户 {clean['user_id'].nunique():,}")
log(f"  GMV {clean['price'].sum():,.2f} 元 | 客单价 {clean['price'].sum()/clean['order_id'].nunique():,.2f} 元 "
    f"| 件单价 {clean['price'].mean():,.2f} 元")
log(f"  时间跨度 {clean['event_time'].min()} ~ {clean['event_time'].max()}（北京时间）")
gmv411 = clean.loc[clean.is_4_11 == 1, "price"].sum()
log(f"  4-11 月区间: {int(clean.is_4_11.sum()):,} 行, GMV {gmv411:,.2f} 元, "
    f"订单 {clean.loc[clean.is_4_11==1,'order_id'].nunique():,}")
log(f"耗时 {time.time()-t0:.1f}s")

with open(os.path.join(RES_DIR, "cleaning_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log_lines))

stats = {
    "raw_rows": int(n_in),
    "struct_fixed_rows": int(n_fixed),
    "dropped_bad_time": int(n_bad_time),
    "dropped_price_null_or_le0": int(n_le0),
    "dropped_price_outlier_iqr": int(out_iqr.sum()),
    "dropped_price_outlier_abs": int(out_abs.sum()),
    "dropped_duplicates": int(dup_all),
    "final_rows": int(len(clean)),
    "final_orders": int(clean["order_id"].nunique()),
    "final_products": int(clean["product_id"].nunique()),
    "final_brands": int(clean["brand"].nunique()),
    "final_users": int(clean["user_id"].nunique()),
    "final_gmv": float(clean["price"].sum()),
    "final_avg_order_value": float(clean["price"].sum() / clean["order_id"].nunique()),
    "final_avg_item_price": float(clean["price"].mean()),
    "rows_4_11": int(clean.is_4_11.sum()),
    "gmv_4_11": float(gmv411),
    "time_min": str(clean["event_time"].min()),
    "time_max": str(clean["event_time"].max()),
    "keep_rate": float(len(clean) / n_in),
    "missing_user_ratio": float(miss_user / len(df)),
    "missing_cc_ratio": float(miss_cc / len(df)),
    "missing_brand_ratio": float(miss_brand / len(df)),
    "funnel": steps,
}
with open(os.path.join(RES_DIR, "cleaning_stats.json"), "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)
log("[OK] 清洗统计已保存")
