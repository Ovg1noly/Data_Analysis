# -*- coding: utf-8 -*-
"""
任务6　用户个体消费数据分析
输入: ../任务3_数据读取与预处理/clean_orders.csv
输出: 用户汇总.csv、用户分层.csv、fig/ 3 张图
运行： python task6_user.py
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
                 usecols=["order_id", "brand", "l1", "price", "user_id", "date"],
                 dtype={"order_id": "Int64", "user_id": "Int64"}, encoding="utf-8-sig")
u = df[df["user_id"].notna()].copy()
print("=" * 78)
print("任务6　用户个体消费数据分析")
print("=" * 78)
print(f"全部记录 {len(df):,} 条，其中有 user_id {len(u):,} 条（{len(u) / len(df) * 100:.1f}%），"
      f"可识别用户 {u.user_id.nunique():,} 人")
print("无 user_id 的记录多为未登录浏览下单，不参与用户级指标，但仍计入全站 GMV")

# ---------------- 用户级汇总 ----------------
g = u.groupby("user_id")
us = pd.DataFrame({
    "消费额": g["price"].sum(),
    "件数": g.size(),
    "订单数": g["order_id"].nunique(),
    "活跃天数": g["date"].nunique(),
    "首购日": g["date"].min(),
    "末购日": g["date"].max(),
})
us["客单价"] = us["消费额"] / us["订单数"]
us["偏好品类"] = g["l1"].agg(lambda s: s.mode().iat[0])
us = us.sort_values("消费额", ascending=False).reset_index()
us.to_csv(os.path.join(OUT, "用户汇总.csv"), index=False, encoding="utf-8-sig")

nb = len(us)
tot = us.消费额.sum()
print(f"\n样本内 {nb:,} 位用户合计消费 {tot / 1e4:,.0f} 万元")
print(f"人均消费 {us.消费额.mean():,.0f} 元 | 中位数 {us.消费额.median():,.0f} 元 "
      f"| 众数区间 {us.消费额.mode().iat[0]:,.0f} 元")
print(f"分位数：P25 {us.消费额.quantile(.25):,.0f} | P50 {us.消费额.quantile(.5):,.0f} "
      f"| P75 {us.消费额.quantile(.75):,.0f} | P90 {us.消费额.quantile(.9):,.0f} "
      f"| P99 {us.消费额.quantile(.99):,.0f} | Max {us.消费额.max():,.0f}")
print(f"人均订单 {us.订单数.mean():.2f} 单 | 人均件数 {us.件数.mean():.1f} 件")

# ---------------- 消费额分层 ----------------
bins = [0, 100, 500, 1000, 5000, 10000, np.inf]
labels = ["<100 元", "100–500 元", "500–1000 元", "1000–5000 元", "5000–1 万", ">1 万"]
us["消费分层"] = pd.cut(us.消费额, bins, labels=labels, right=False)
seg = us.groupby("消费分层", observed=False).agg(用户数=("user_id", "size"),
                                                 消费额=("消费额", "sum"))
seg["人数占比%"] = seg.用户数 / nb * 100
seg["GMV占比%"] = seg.消费额 / tot * 100
seg["人均消费"] = seg.消费额 / seg.用户数
seg = seg.round(2).reset_index()
seg.to_csv(os.path.join(OUT, "用户分层.csv"), index=False, encoding="utf-8-sig")
print("\n用户消费额分层")
print(seg[["消费分层", "用户数", "人数占比%", "GMV占比%", "人均消费"]].to_string(index=False))

pareto = us.sort_values("消费额", ascending=False)
for k in (0.01, 0.05, 0.10, 0.20, 0.50):
    n = max(int(nb * k), 1)
    print(f"消费额前 {k * 100:>4.0f}% 的用户（{n:,} 人）贡献 {pareto.消费额.head(n).sum() / tot * 100:5.1f}% 的 GMV")

print("\n消费额 TOP10 用户")
print(us.head(10)[["user_id", "消费额", "件数", "订单数", "活跃天数", "偏好品类"]]
      .to_string(index=False))

# ---------------- 图 6-1 消费额分布 ----------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.4, 3.5), gridspec_kw={"width_ratios": [1.3, 1]})
v = us.消费额
a1.hist(v[v > 0], bins=np.logspace(0, np.log10(v.max() * 1.1), 45),
        color=C["blue"], alpha=0.88, zorder=3)
a1.set_xscale("log")
a1.set_xlabel("用户累计消费额（元，对数刻度）")
a1.set_ylabel("用户数")
a1.axvline(v.median(), color=C["orange"], ls="--", lw=1.3)
a1.set_ylim(0, a1.get_ylim()[1] * 1.18)
a1.text(v.median() * 0.82, a1.get_ylim()[1] * 0.90, f"中位数 {v.median():,.0f} 元",
        color=C["orange"], fontsize=8.4, ha="right")
tidy(a1)
title(a1, "用户消费额分布：典型用户只花了两三百元")

s = np.sort(v.values)[::-1]                    # 按消费额从高到低排序
cum = np.cumsum(s) / s.sum() * 100
a2.plot(np.arange(1, nb + 1) / nb * 100, cum, color=C["navy"], lw=1.9)
a2.plot([0, 100], [0, 100], color=C["gray"], ls=":", lw=1.1)
a2.set_xlabel("用户累计占比（%，按消费额降序）")
a2.set_ylabel("GMV 累计占比（%）")
a2.set_xlim(0, 100)
a2.set_ylim(0, 104)
txt = []
for q in (10, 20):
    idx = int(nb * q / 100)
    a2.scatter([q], [cum[idx]], color=C["orange"], s=26, zorder=5)
    txt.append(f"前 {q}% 用户 → {cum[idx]:.0f}%")
a2.text(40, 30, "\n".join(txt), fontsize=8.6, color=C["orange"], va="top", linespacing=1.7)
tidy(a2, "both")
title(a2, "消费高度集中：两成用户贡献七成 GMV")
save(fig, os.path.join(FIG, "fig6_1_user_spend_dist.png"),
     "注：仅统计有 user_id 的 23.4 万位用户；虚线为 45° 均等线，曲线越上凸说明集中度越高")

# ---------------- 图 6-2 分层对比 ----------------
fig, ax = plt.subplots(figsize=(8.4, 3.6))
x = np.arange(len(seg))
w = 0.38
b1 = ax.bar(x - w / 2, seg["人数占比%"], w, color=C["pale"], edgecolor=C["blue"],
            linewidth=0.8, label="人数占比", zorder=3)
b2 = ax.bar(x + w / 2, seg["GMV占比%"], w, color=C["blue"], label="GMV 占比", zorder=3)
ax.set_xticks(x)
ax.set_xticklabels(seg.消费分层, fontsize=8.6)
ax.set_ylabel("占比（%）")
ax.set_ylim(0, max(seg["人数占比%"].max(), seg["GMV占比%"].max()) * 1.28)
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.0,
                f"{b.get_height():.0f}", ha="center", fontsize=8.4, color=C["ink"])
ax.legend(loc="upper right", ncol=2, fontsize=8.6)
tidy(ax)
title(ax, "人数占比与 GMV 占比的错位：高消费层人数极少但贡献大",
      f"共 {nb:,} 位用户，分层按样本期累计消费额划分")
save(fig, os.path.join(FIG, "fig6_2_user_tier.png"),
     "注：两端差异最大的是 >1 万元档——人数不足 1% 却贡献了可观 GMV，属重点维护客户")

# ---------------- 图 6-3 人均消费 × 订单数 ----------------
fig, ax = plt.subplots(figsize=(7.4, 3.8))
d = us.groupby("订单数").agg(用户数=("user_id", "size"), 人均消费=("消费额", "mean")).reset_index()
d = d[d.订单数 <= 15]
ax.bar(d.订单数, d.用户数, color=C["pale"], width=0.66, zorder=3, label="用户数（左轴）")
ax.set_xlabel("样本期内下单次数")
ax.set_ylabel("用户数")
ax.set_xticks(d.订单数)
tidy(ax)
ax2 = ax.twinx()
ax2.plot(d.订单数, d.人均消费, color=C["orange"], marker="o", ms=4, lw=1.7, label="人均消费（右轴）")
ax2.set_ylabel("人均消费额（元）")
ax2.grid(False)
ax2.spines["top"].set_visible(False)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper center", ncol=2, fontsize=8.4)
title(ax, "下单次数越多，人均消费额越高",
      "下单 1 次的用户占多数，其人均消费明显低于多次购买者")
save(fig, os.path.join(FIG, "fig6_3_orders_vs_spend.png"),
     "注：横轴截断至 15 次，更高频次的用户数极少；人均消费为该下单次数分组的平均值")
