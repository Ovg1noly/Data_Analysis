# -*- coding: utf-8 -*-
"""
任务7　用户消费行为分析
输入: ../任务3_数据读取与预处理/clean_orders.csv
输出: 行为指标.csv、频次分布.csv、品类偏好.csv、fig/ 3 张图
运行： python task7_behavior.py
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
                 usecols=["order_id", "user_id", "price", "l1", "date", "month", "hour", "weekday"],
                 dtype={"order_id": "Int64", "user_id": "Int64"}, encoding="utf-8-sig")
print("=" * 78)
print("任务7　用户消费行为分析")
print("=" * 78)

u = df[df.user_id.notna()].copy()
nb = u.user_id.nunique()

# ---------------- 1 购买频次与复购 ----------------
freq = u.groupby("user_id").agg(订单数=("order_id", "nunique"), 消费额=("price", "sum"))
rep = (freq.订单数 >= 2).sum()
once = (freq.订单数 == 1).sum()
print(f"可识别用户 {nb:,} 人")
print(f" 只买过 1 次: {once:,} 人（{once / nb * 100:.1f}%）")
print(f" 买过 2 次及以上: {rep:,} 人 -> 复购率 {rep / nb * 100:.1f}%")
print(f" 人均订单 {freq.订单数.mean():.2f} 单 | 人均消费 {freq.消费额.mean():,.0f} 元")
print(f" 复购用户人均订单 {freq.loc[freq.订单数 >= 2, '订单数'].mean():.2f} 单 "
      f"| 单次用户人均消费 {freq.loc[freq.订单数 == 1, '消费额'].mean():,.0f} 元 "
      f"| 复购用户人均消费 {freq.loc[freq.订单数 >= 2, '消费额'].mean():,.0f} 元")

bins = [1, 2, 3, 4, 5, 6, 11, 21, np.inf]
labels = ["1 次", "2 次", "3 次", "4 次", "5 次", "6–10 次", "11–20 次", "20 次以上"]
freq["频次分层"] = pd.cut(freq.订单数, bins, labels=labels, right=False)
fd = freq.groupby("频次分层", observed=False).agg(用户数=("订单数", "size"),
                                                  消费额=("消费额", "sum")).reset_index()
fd["人数占比%"] = (fd.用户数 / nb * 100).round(2)
fd["GMV占比%"] = (fd.消费额 / freq.消费额.sum() * 100).round(2)
fd["人均消费"] = (fd.消费额 / fd.用户数).round(0)
fd.to_csv(os.path.join(OUT, "频次分布.csv"), index=False, encoding="utf-8-sig")
print("\n购买频次分布")
print(fd[["频次分层", "用户数", "人数占比%", "GMV占比%", "人均消费"]].to_string(index=False))

# ---------------- 2 时段行为 ----------------
wd = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
heat = df.groupby(["weekday", "hour"])["price"].sum().unstack(fill_value=0).reindex(
    index=range(7), columns=range(24), fill_value=0)
heat = heat.div(heat.sum(axis=1), axis=0) * 100      # 每一行归一化，行内合计 100%
by_hour = df.groupby("hour")["price"].sum()
by_hour = by_hour / by_hour.sum() * 100
core = by_hour.loc[12:19].sum()
peak = int(by_hour.idxmax())
print(f"\n时段：GMV 占比最高的时点是 {peak} 时（{by_hour.max():.1f}%），"
      f"12–19 时合计 {core:.1f}%")
print(f"  周末（周六+周日）GMV 占比 {df.loc[df.weekday >= 5, 'price'].sum() / df.price.sum() * 100:.1f}%")

# ---------------- 3 月度活跃与新客 ----------------
first = u.groupby("user_id")["date"].min().rename("首购日")
u2 = u.join(first, on="user_id")
u2["是否新客"] = (u2["date"] == u2["首购日"]).astype(int)
act = u2.groupby("month").agg(活跃用户=("user_id", "nunique"), 件数=("price", "size"),
                              GMV=("price", "sum"))
new = u2[u2.是否新客 == 1].groupby("month")["user_id"].nunique().rename("新增用户")
act = act.join(new).fillna(0)
act["老客"] = act.活跃用户 - act.新增用户
act["新客占比%"] = (act.新增用户 / act.活跃用户 * 100).round(1)
act.to_csv(os.path.join(OUT, "月度用户.csv"), encoding="utf-8-sig")
print("\n月度活跃用户（有 user_id 的记录）")
print(act.round(0).to_string())

# ---------------- 4 品类偏好 ----------------
pref = u.groupby("user_id")["l1"].agg(lambda s: s.mode().iat[0]).value_counts()
pref = pref.rename_axis("偏好品类").reset_index(name="用户数")
pref["用户占比%"] = (pref.用户数 / nb * 100).round(2)
pref.to_csv(os.path.join(OUT, "品类偏好.csv"), index=False, encoding="utf-8-sig")
print("\n用户偏好品类（按其出现最多的品类计）")
print(pref.head(8).to_string(index=False))

# 指标汇总
pd.DataFrame([
    ("可识别用户数", f"{nb:,}"),
    ("复购率", f"{rep / nb * 100:.1f}%"),
    ("人均订单数", f"{freq.订单数.mean():.2f}"),
    ("人均消费额", f"{freq.消费额.mean():,.0f}"),
    ("GMV 高峰时点", f"{peak} 时"),
    ("12–19 时 GMV 占比", f"{core:.1f}%"),
    ("周末 GMV 占比", f"{df.loc[df.weekday >= 5, 'price'].sum() / df.price.sum() * 100:.1f}%"),
]).to_csv(os.path.join(OUT, "行为指标.csv"), index=False, header=["指标", "数值"], encoding="utf-8-sig")

# ================================================================ 图 7-1
fig, ax = plt.subplots(figsize=(8.4, 3.6))
x = np.arange(len(fd))
bars = ax.bar(x, fd["人数占比%"], width=0.58, color=C["blue"], zorder=3, label="人数占比")
bars[0].set_color(C["orange"])
ax.set_xticks(x)
ax.set_xticklabels(fd.频次分层, fontsize=8.6)
ax.set_ylabel("用户占比（%）")
ax.set_ylim(0, fd["人数占比%"].max() * 1.28)
for b, v in zip(bars, fd["人数占比%"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.0f}", ha="center", fontsize=8.6)
tidy(ax)
title(ax, f"购买频次：{fd.loc[0, '人数占比%']:.0f}% 的用户只买一次，复购率 {rep / nb * 100:.1f}%",
      f"{nb:,} 位有 ID 用户，橙色为只买过一次的比例")
save(fig, os.path.join(FIG, "fig7_1_freq.png"),
     "注：频次按样本期内去重订单数统计；复购用户 = 下单 2 次及以上的用户")

# ================================================================ 图 7-2
fig, ax = plt.subplots(figsize=(9.2, 3.4))
im = ax.imshow(heat.values, aspect="auto", cmap="Blues", vmin=0, vmax=heat.values.max())
ax.set_yticks(range(7))
ax.set_yticklabels(wd, fontsize=9)
ax.set_xticks(range(0, 24, 2))
ax.set_xticklabels([f"{h}" for h in range(0, 24, 2)], fontsize=8.4)
ax.set_xlabel("小时（北京时间）")
ax.grid(False)
cb = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.022)
cb.set_label("该小时占当天的 GMV 比重（%）", fontsize=7.6)
cb.ax.tick_params(labelsize=7)
cb.outline.set_visible(False)
ax.axvline(11.5, color=C["orange"], ls="--", lw=1.0, alpha=0.8)
ax.axvline(19.5, color=C["orange"], ls="--", lw=1.0, alpha=0.8)
title(ax, "星期 × 小时的下单分布：中午 12 点到晚上 7 点是共同高峰",
      "颜色越深表示该小时越重要；每行合计为 100%，橙色虚线为 12–19 时核心带")
save(fig, os.path.join(FIG, "fig7_2_hour_weekday.png"),
     "注：按星期逐行归一化，表示该星期内各小时的 GMV 分布；使用全量 260.8 万条记录计算")

# ================================================================ 图 7-3
fig, ax = plt.subplots(figsize=(8.6, 3.5))
mx = [f"{int(m[5:7])}月" for m in act.index]
x = np.arange(len(act))
ax.bar(x, act.老客, width=0.6, color=C["blue"], label="老客（此前已购买）", zorder=3)
ax.bar(x, act.新增用户, width=0.6, bottom=act.老客, color=C["pale"],
       edgecolor=C["blue"], linewidth=0.6, label="新客（首次购买）", zorder=3)
ax.set_xticks(x)
ax.set_xticklabels(mx, fontsize=8.6)
ax.set_ylabel("活跃用户数")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: f"{v / 1e4:.1f}万"))
ax.set_ylim(0, act.活跃用户.max() * 1.3)
for xi, (n, t) in enumerate(zip(act.新增用户, act.活跃用户)):
    ax.text(xi, t + act.活跃用户.max() * 0.025, f"{n / t * 100:.0f}%", ha="center",
            fontsize=8.2, color=C["orange"])
ax.legend(loc="upper left", ncol=2, fontsize=8.4)
tidy(ax)
title(ax, "月度活跃用户：新客始终占 7 成以上，复购盘仍是少数",
      "每根柱子是当月活跃用户，浅色为其中首次购买的新客，柱顶百分比为新客占比")
save(fig, os.path.join(FIG, "fig7_3_active_user.png"),
     "注：仅统计有 user_id 的记录；11 月数据截至 11-21 故活跃用户偏低；1 月因无历史数据，新客占比为 100%")

print("\n图已输出到 fig/")
