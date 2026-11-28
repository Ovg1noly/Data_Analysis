# -*- coding: utf-8 -*-
"""
任务4　商店每月的消费趋势分析
输入: ../任务3_数据读取与预处理/clean_orders.csv
输出: 月度汇总.csv、fig/ 2 张图
运行： python task4_monthly.py
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from _style import C, CLEAN_CSV, setup, tidy, title, save  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(OUT, "fig")
os.makedirs(FIG, exist_ok=True)
setup()

df = pd.read_csv(CLEAN_CSV,
                 usecols=["order_id", "price", "month", "date", "hour", "weekday"],
                 dtype={"order_id": "Int64"}, encoding="utf-8-sig")
df["date"] = pd.to_datetime(df["date"])

# ---------------- 月度汇总 ----------------
g = df.groupby("month")
m = pd.DataFrame({
    "订单数": g["order_id"].nunique(),
    "件数": g.size(),
    "GMV": g["price"].sum(),
    "活跃天数": g["date"].nunique(),
})
m["客单价"] = m["GMV"] / m["订单数"]
m["件单价"] = m["GMV"] / m["件数"]
m["日均GMV"] = m["GMV"] / m["活跃天数"]
m = m.round(2).reset_index().rename(columns={"month": "月份"})
m.to_csv(os.path.join(OUT, "月度汇总.csv"), index=False, encoding="utf-8-sig")

pd.set_option("display.width", 160)
print("=" * 78)
print("任务4　月度消费趋势")
print("=" * 78)
show = m.copy()
show["GMV(万元)"] = (show["GMV"] / 1e4).round(0)
show["日均GMV(万元)"] = (show["日均GMV"] / 1e4).round(1)
print(show[["月份", "订单数", "件数", "GMV(万元)", "日均GMV(万元)", "活跃天数",
            "客单价", "件单价"]].to_string(index=False))

print(f"\n全年 GMV {m.GMV.sum() / 1e8:.2f} 亿元，订单 {m.订单数.sum():,} 单")
print(f"日均 GMV 最高月：{m.loc[m.日均GMV.idxmax(), '月份']}"
      f"（{m.日均GMV.max() / 1e4:.0f} 万元/天）；最低：{m.loc[m.日均GMV.idxmin(), '月份']}"
      f"（{m.日均GMV.min() / 1e4:.0f} 万元/天），相差 {m.日均GMV.max() / m.日均GMV.min():.1f} 倍")
print(f"客单价区间：{m.客单价.min():.0f} ~ {m.客单价.max():.0f} 元")
print(f"各月活跃天数：{dict(zip(m.月份, m.活跃天数))}  ← 差异大，说明各月记录密度不同")

# ---------------- 图 4-1 月度趋势 ----------------
x = np.arange(len(m))
fig, ax = plt.subplots(figsize=(8.6, 3.9))
bars = ax.bar(x, m["日均GMV"] / 1e4, width=0.56, color=C["blue"], zorder=3,
              label="日均 GMV（万元，左轴）")
for i, b in enumerate(bars):
    if m.loc[i, "日均GMV"] >= m["日均GMV"].nlargest(3).min():
        b.set_color(C["orange"])
ax.set_xticks(x)
ax.set_xticklabels([f"{int(s[5:7])}月" for s in m.月份])
ax.set_ylabel("日均 GMV（万元）")
ax.set_xlabel("月份（2020 年）")
ax.set_ylim(0, (m["日均GMV"] / 1e4).max() * 1.45)
for xi, v in zip(x, m["日均GMV"] / 1e4):
    ax.text(xi, v + 3, f"{v:,.0f}", ha="center", fontsize=8.4, color=C["ink"])
tidy(ax)

ax2 = ax.twinx()
ax2.plot(x, m["客单价"], color=C["navy"], marker="o", ms=4.2, lw=1.7, zorder=5,
         label="客单价（元，右轴）")
ax2.set_ylabel("客单价（元）")
ax2.set_ylim(m["客单价"].min() * 0.72, m["客单价"].max() * 1.18)
ax2.grid(False)
for s in ("top",):
    ax2.spines[s].set_visible(False)

h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2, fontsize=8.4)
title(ax, "月度消费趋势：8—9 月为全年最好月份",
      "柱形为日均 GMV（消除各月天数与记录密度差异）；橙色为日均 GMV 前三")
save(fig, os.path.join(FIG, "fig4_1_monthly_trend.png"),
     "注：1—3 月与 11 月活跃天数偏少，故用日均口径比较；客单价 = 当月 GMV ÷ 当月订单数")

# ---------------- 图 4-2 日 GMV 与 7 日移动平均 ----------------
d = df.groupby("date").agg(GMV=("price", "sum"), 订单=("order_id", "nunique")).reset_index()
d["ma7"] = d["GMV"].rolling(7, min_periods=1).mean()
fig, ax = plt.subplots(figsize=(9.4, 3.7))
ax.fill_between(d["date"], d["GMV"] / 1e4, color=C["pale"], alpha=0.9, label="日 GMV")
ax.plot(d["date"], d["ma7"] / 1e4, color=C["navy"], lw=1.9, label="7 日移动平均")
top = d.nlargest(1, "GMV").iloc[0]
ax.annotate(f"峰值 {top['date']:%m-%d}\n{top['GMV'] / 1e4:.0f} 万元",
            (top["date"], top["GMV"] / 1e4), textcoords="offset points",
            xytext=(-8, 14), fontsize=8.4, color=C["orange"], ha="center", fontweight="bold")
for day, lab in [("2020-06-18", "618"), ("2020-09-09", "9.9"), ("2020-11-11", "双11")]:
    t = pd.Timestamp(day)
    if d["date"].min() <= t <= d["date"].max():
        ax.axvline(t, color=C["gray"], ls="--", lw=1.0, alpha=0.75)
        ax.text(t, ax.get_ylim()[1] * 0.94, lab, fontsize=8, color=C["gray"], ha="center")
ax.set_ylabel("日 GMV（万元）")
ax.set_xlabel("日期")
ax.set_ylim(0, (d["GMV"] / 1e4).max() * 1.28)
ax.legend(loc="upper left", ncol=2, fontsize=8.4)
ax.margins(x=0.015)
tidy(ax)
title(ax, "日 GMV 走势：波动剧烈，峰值出现在 8 月中旬",
      "阴影为每日 GMV，深色线为 7 日移动平均，虚线为三个大促日")
save(fig, os.path.join(FIG, "fig4_2_daily_trend.png"),
     "注：单日记录数在 361～12,655 条之间波动（见任务8 数据说明），故日度曲线只能看趋势节奏，不能直接比绝对规模")

print("\n日订单数统计：最小 {:,} / 中位 {:,} / 最大 {:,}".format(
    int(d.订单.min()), int(d.订单.median()), int(d.订单.max())))
print("峰值日  ", top["date"].date(), f"GMV {top['GMV'] / 1e4:.0f} 万元")
print("\n图已输出到 fig/")
