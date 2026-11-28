# -*- coding: utf-8 -*-
"""
任务3　数据读取与数据预处理
输入: ../kz.csv           （上一级目录的原始数据）
输出: clean_orders.csv    清洗后可用的分析明细
      清洗日志.txt         每一步删了多少行、为什么删
      fig/                 数据质量图 3 张
运行： python task3_clean.py
"""
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from _style import C, setup, tidy, title, save  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(OUT, "fig")
SRC = os.path.join(os.path.dirname(ROOT), "kz.csv")
os.makedirs(FIG, exist_ok=True)
setup()

log_lines = []


def log(s=""):
    print(s)
    log_lines.append(str(s))


t0 = time.time()
log("=" * 70)
log("任务3　数据读取与预处理")
log("=" * 70)

# ================================================================ 1 读取
log("\n[1] 读取原始文件")
log(f"    路径 {SRC}  （{os.path.getsize(SRC) / 1024 ** 2:.0f} MB）")

# ---- 关键一步：先修结构，再交给 pandas ----
# 原始文件里有一部分行"少两个逗号"：category_id / category_code / brand 三个字段为空，
# 连在一起的三个逗号被写成了一个，于是整行从 price 开始整体左移一格。
# pandas 按列名读不会报错，只会把 price 读进 category_code、user_id 读进 brand，
# 看起来就像"43 万行价格缺失"——这是假象，直接删会丢掉 16% 的样本。
TMP = os.path.join(OUT, "_kz_fixed.csv")
n_raw = n_bad = 0
with open(SRC, "r", encoding="utf-8", errors="replace") as fin, \
        open(TMP, "w", encoding="utf-8", newline="") as fout:
    fout.write(fin.readline())
    for line in fin:
        n_raw += 1
        if line.count(",") == 5:                     # 本该 7 个逗号
            f = line.rstrip("\r\n").split(",")
            f = f[:3] + ["", "", ""] + f[4:]         # 按位置补回三个空字段
            fout.write(",".join(f) + "\n")
            n_bad += 1
        else:
            fout.write(line)
log(f"    原始 {n_raw:,} 行，其中 {n_bad:,} 行（{n_bad / n_raw * 100:.1f}%）存在字段塌陷 -> 已补齐")

df = pd.read_csv(TMP, dtype={"order_id": "int64", "product_id": "int64",
                             "category_id": "Int64", "user_id": "Int64",
                             "category_code": "object", "brand": "object"},
                 na_values=[""], keep_default_na=True)
df["price"] = pd.to_numeric(df["price"], errors="coerce")
steps = [("原始记录", n_raw)]
log(f"    读入 {len(df):,} 行 × {df.shape[1]} 列，内存 {df.memory_usage(deep=True).sum() / 1024 ** 2:.0f} MB")

# ================================================================ 2 时间
log("\n[2] 时间字段清洗")
df["dt"] = pd.to_datetime(df["event_time"], format="%Y-%m-%d %H:%M:%S UTC", errors="coerce")
bad = df["dt"].isna() | (df["dt"].dt.year != 2020)
log(f"    1970-01-01 占位值 / 无法解析: {int(bad.sum()):,} 行 -> 剔除")
df = df[~bad].copy()
df["dt"] = df["dt"] + pd.Timedelta(hours=8)          # UTC -> 北京时间
log(f"    时间范围（北京）: {df['dt'].min()} ~ {df['dt'].max()}")
steps.append(("剔除异常时间", len(df)))

# ================================================================ 3 价格
log("\n[3] 价格字段清洗")
n0 = len(df)
df = df[df["price"].notna() & (df["price"] > 0)]
log(f"    空价格 / <=0: {n0 - len(df):,} 行 -> 剔除")

cc = df["category_code"].fillna("unknown")
q1, q3 = df.groupby(cc)["price"].transform(lambda s: s.quantile(.25)), \
         df.groupby(cc)["price"].transform(lambda s: s.quantile(.75))
out_iqr = (df["price"] > q3 + 3 * (q3 - q1)) & (df["price"] > 2000)
out_abs = df["price"] >= 10000
out = out_iqr | out_abs
log(f"    品类内 IQR 越界且 >2000 元: {int(out_iqr.sum()):,} 行")
log(f"    单价 >=10000 元: {int(out_abs.sum()):,} 行")
log(f"    合计剔除 {int(out.sum()):,} 行（最高单价 {df.loc[out, 'price'].max():,.2f} 元）")
df = df[~out].copy()
steps.append(("剔除价格异常", len(df)))

# ================================================================ 4 重复
log("\n[4] 重复记录")
d1 = int(df.duplicated().sum())
df = df.drop_duplicates()
d2 = int(df.duplicated(subset=["order_id", "product_id", "dt"]).sum())
log(f"    8 字段完全重复: {d1:,} 行 -> 去重")
log(f"    订单+商品+时间 重复: {d2:,} 行")
steps.append(("去重", len(df)))

# ================================================================ 5 缺失
log("\n[5] 缺失值处理")
m_cc = int(df["category_code"].isna().sum())
m_br = int(df["brand"].isna().sum())
m_us = int(df["user_id"].isna().sum())
log(f"    category_code 缺失 {m_cc:,} 行（{m_cc / len(df) * 100:.1f}%）-> 记为 unknown（未分类），不删")
log(f"    brand        缺失 {m_br:,} 行（{m_br / len(df) * 100:.1f}%）-> 记为 unknown")
log(f"    user_id      缺失 {m_us:,} 行（{m_us / len(df) * 100:.1f}%）-> 保留，仅影响用户级指标")
df["category_code"] = df["category_code"].fillna("unknown").str.strip().str.lower()
df["brand"] = df["brand"].fillna("unknown").str.strip().str.lower()
df.loc[df["brand"].isin(["", "nan"]), "brand"] = "unknown"

# ================================================================ 6 派生
log("\n[6] 派生分析字段")
df["l1"] = df["category_code"].str.split(".").str[0]
df["l2"] = df["category_code"].str.split(".").str[1].fillna("")
df["l3"] = df["category_code"].str.split(".").str[2].fillna("")
df.loc[df["category_code"] == "unknown", ["l1", "l2", "l3"]] = "unknown"
df["date"] = df["dt"].dt.normalize()
df["month"] = df["dt"].dt.strftime("%Y-%m")
df["hour"] = df["dt"].dt.hour.astype("int8")
df["weekday"] = df["dt"].dt.dayofweek.astype("int8")           # 0=周一
df["is_weekend"] = (df["weekday"] >= 5).astype("int8")
df["price_band"] = pd.cut(df["price"], [-np.inf, 50, 100, 300, 500, 1000, 2000, np.inf],
                          labels=["<50", "50-100", "100-300", "300-500",
                                  "500-1000", "1000-2000", ">2000"],
                          right=False).astype(str)
df["is_4_11"] = df["dt"].between("2020-04-01", "2020-11-30 23:59:59").astype("int8")
log("    month / date / hour / weekday / is_weekend / price_band / l1-l3 / is_4_11")

# ================================================================ 7 输出
cols = ["order_id", "product_id", "dt", "category_id", "category_code", "l1", "l2", "l3",
        "brand", "price", "user_id", "date", "month", "hour", "weekday", "is_weekend",
        "price_band", "is_4_11"]
clean = df[cols].sort_values(["dt", "order_id"]).rename(columns={"dt": "event_time"})
path = os.path.join(OUT, "clean_orders.csv")
clean.to_csv(path, index=False, encoding="utf-8-sig")
steps.append(("最终有效记录", len(clean)))
log(f"\n[7] 输出 {path}")
log(f"    {len(clean):,} 行 × {len(cols)} 列，{os.path.getsize(path) / 1024 ** 2:.0f} MB")

# ================================================================ 概览
gmv = clean["price"].sum()
orders = clean["order_id"].nunique()
log("\n" + "=" * 70)
log("清洗漏斗")
log("=" * 70)
prev = None
for name, n in steps:
    log(f"  {name:<16}{n:>12,}" + ("" if prev is None else f"   {n - prev:+,}"))
    prev = n
log(f"  保留率 {len(clean) / n_raw * 100:.2f}%")

log("\n数据集概览")
log(f"  记录 {len(clean):,} 件 | 订单 {orders:,} 单 | SKU {clean['product_id'].nunique():,} "
    f"| 品牌 {clean['brand'].nunique():,} | 有ID用户 {clean['user_id'].nunique():,}")
log(f"  GMV {gmv / 1e8:.2f} 亿元 | 客单价 {gmv / orders:,.0f} 元 | 件单价 {clean['price'].mean():.0f} 元")
log(f"  4-11 月区间: {int(clean.is_4_11.sum()):,} 行, GMV {clean.loc[clean.is_4_11 == 1, 'price'].sum() / 1e8:.2f} 亿元")

# ================================================================ 图
log("\n[8] 数据质量图")

# 图 3-1 清洗漏斗
fig, ax = plt.subplots(figsize=(7.2, 3.4))
names = [s[0] for s in steps][::-1]
vals = [s[1] for s in steps][::-1]
y = np.arange(len(names))
bars = ax.barh(y, vals, color=[C["pale"]] * (len(vals) - 1) + [C["blue"]], height=0.58, zorder=3)
ax.set_yticks(y)
ax.set_yticklabels(names)
ax.set_xlim(0, n_raw * 1.18)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: f"{v / 1e4:,.0f}万"))
for b, v in zip(bars, vals):
    ax.text(v + n_raw * 0.012, b.get_y() + b.get_height() / 2, f"{v:,}",
            va="center", fontsize=8.6, color=C["ink"])
tidy(ax, "x")
title(ax, "清洗漏斗：260 万条记录中仅剔除不到 1%",
      f"原始 {n_raw:,} 行 → 有效 {len(clean):,} 行，保留率 {len(clean) / n_raw * 100:.2f}%")
save(fig, os.path.join(FIG, "fig3_1_clean_funnel.png"),
     "注：字段塌陷的 43 万行为结构修复而非删除，故不出现在减少量中")

# 图 3-2 价格分布
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.2, 3.4), gridspec_kw={"width_ratios": [1.45, 1]})
px = clean["price"]
a1.hist(px, bins=np.logspace(0, np.log10(px.max() * 1.1), 55),
        color=C["blue"], alpha=0.88, zorder=3)
a1.set_xscale("log")
a1.set_xlabel("单件成交价（元，对数刻度）")
a1.set_ylabel("记录数")
a1.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: f"{v / 1e4:,.0f}万"))
for q, txt in [(px.median(), "中位数")]:
    a1.axvline(q, color=C["orange"], ls="--", lw=1.3)
    a1.text(q * 1.08, a1.get_ylim()[1] * 0.9, f"{txt} {q:.0f} 元", color=C["orange"], fontsize=8.5)
tidy(a1)
title(a1, "价格分布：中位成交价不足 40 元，长尾拖至高价位")

s = px.sort_values()
cum = np.arange(1, len(s) + 1) / len(s) * 100
a2.plot(s.values, cum, color=C["navy"], lw=1.8)
a2.set_xscale("log")
a2.set_xlim(1, px.max() * 1.6)
a2.set_ylim(0, 104)
a2.set_xlabel("单件成交价（元）")
a2.set_ylabel("累计记录占比（%）")
for v, cl, dx, dy, ha in [(100, C["sky"], 8, -14, "left"),
                          (500, C["yellow"], -8, 12, "right"),
                          (2000, C["orange"], -8, -16, "right")]:
    share = (s < v).mean() * 100
    a2.axvline(v, color=cl, ls=":", lw=1.2)
    a2.scatter([v], [share], color=cl, s=22, zorder=5)
    a2.annotate(f"{share:.0f}% 低于 {v:,} 元", (v, share), textcoords="offset points",
                xytext=(dx, dy), fontsize=8, color=cl, ha=ha)
tidy(a2, "both")
title(a2, "累计分布：半数商品不足 40 元")
save(fig, os.path.join(FIG, "fig3_2_price_dist.png"),
     "注：已剔除单价 >=1 万元及品类内极端高价记录，剩余最高单价 2,437 元")

# 图 3-3 缺失率
fig, ax = plt.subplots(figsize=(6.6, 2.9))
items = ["category_code\n(商品分类)", "brand\n(品牌)", "user_id\n(用户ID)", "order_id /\nproduct_id / price"]
rates = [m_cc / len(clean) * 100, m_br / len(clean) * 100, m_us / len(clean) * 100, 0.0]
bars = ax.bar(range(len(items)), rates, color=[C["orange"], C["orange"], C["yellow"], C["pale"]],
              width=0.5, zorder=3)
ax.set_xticks(range(len(items)))
ax.set_xticklabels(items, fontsize=8.6)
ax.set_ylabel("缺失率（%）")
ax.set_ylim(0, 48)
for b, v in zip(bars, rates):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}%", ha="center", fontsize=9,
            color=C["ink"], fontweight="bold")
tidy(ax)
title(ax, "缺失集中在分类与品牌，订单与价格字段完整",
      "分类缺失记为 unknown、用户缺失保留为空，均不删除记录")
save(fig, os.path.join(FIG, "fig3_3_missing.png"),
     "注：缺失率按清洗后 260.8 万条记录计算")

with open(os.path.join(OUT, "清洗日志.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log_lines))
os.remove(TMP)
log(f"\n完成，耗时 {time.time() - t0:.0f}s")
