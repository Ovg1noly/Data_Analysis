# -*- coding: utf-8 -*-
"""
任务5　品牌消费数据分析
输入: ../任务3_数据读取与预处理/clean_orders.csv
输出: 品牌汇总.csv、品牌TOP20.csv、fig/ 3 张图
运行： python task5_brand.py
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
                 usecols=["order_id", "product_id", "brand", "l1", "price", "price_band"],
                 dtype={"order_id": "Int64", "product_id": "Int64"}, encoding="utf-8-sig")
df["brand"] = df["brand"].str.strip()
valid = df[df["brand"] != "unknown"].copy()

print("=" * 78)
print("任务5　品牌消费数据分析")
print("=" * 78)
print(f"总记录 {len(df):,} 条，其中有品牌标识 {len(valid):,} 条（{len(valid) / len(df) * 100:.1f}%），"
      f"无品牌 {len(df) - len(valid):,} 条")
print(f"品牌数（含 unknown）: {df.brand.nunique():,}；有效品牌: {valid.brand.nunique():,}")

# ---------------- 品牌汇总 ----------------
g = valid.groupby("brand")
b = pd.DataFrame({
    "GMV": g["price"].sum(),
    "件数": g.size(),
    "订单数": g["order_id"].nunique(),
    "SKU数": g["product_id"].nunique(),
    "均价": g["price"].mean(),
    "主营品类": g["l1"].agg(lambda s: s.mode().iat[0]),
})
b["GMV份额%"] = b["GMV"] / valid["price"].sum() * 100
b = b.sort_values("GMV", ascending=False).reset_index()
b.to_csv(os.path.join(OUT, "品牌汇总.csv"), index=False, encoding="utf-8-sig")
top20 = b.head(20).copy()
top20.to_csv(os.path.join(OUT, "品牌TOP20.csv"), index=False, encoding="utf-8-sig")

pd.set_option("display.width", 170)
show = top20.copy()
show["GMV(万元)"] = (show.GMV / 1e4).round(0)
show["均价"] = show.均价.round(0)
print("\n品牌 GMV TOP20")
print(show[["brand", "主营品类", "GMV(万元)", "GMV份额%", "件数", "SKU数", "均价"]]
      .rename(columns={"brand": "品牌"}).to_string(index=False))

# ---------------- 集中度 ----------------
tot = b.GMV.sum()
cr = {f"CR{n}": b.GMV.head(n).sum() / tot * 100 for n in (5, 10, 20, 50)}
long_tail = 100 - cr["CR20"]
print(f"\n品牌集中度：CR5 = {cr['CR5']:.1f}%  CR10 = {cr['CR10']:.1f}%  "
      f"CR20 = {cr['CR20']:.1f}%  CR50 = {cr['CR50']:.1f}%")
print(f"前 2 品牌合计 {b.GMV.head(2).sum() / tot * 100:.1f}%："
      f"{b.brand[0]} {b.GMV[0] / tot * 100:.1f}% + {b.brand[1]} {b.GMV[1] / tot * 100:.1f}%")
print(f"第 21 名之后 {len(b) - 20:,} 个品牌合计仅占 {long_tail:.1f}%")
print(f"品牌均价跨度：{b.均价.min():.2f} ~ {b.均价.max():,.0f} 元")

# ---------------- 图 5-1 TOP20 ----------------
t = top20.iloc[::-1]
fig, ax = plt.subplots(figsize=(8.4, 5.6))
colors = [C["orange"] if i >= len(t) - 3 else C["blue"] for i in range(len(t))]
bars = ax.barh(np.arange(len(t)), t.GMV / 1e4, color=colors, height=0.66, zorder=3)
ax.set_yticks(np.arange(len(t)))
ax.set_yticklabels(t.brand, fontsize=8.8)
ax.set_xlabel("GMV（万元）")
ax.set_xlim(0, (t.GMV / 1e4).max() * 1.24)
for i, (v, s, p) in enumerate(zip(t.GMV / 1e4, t["GMV份额%"], t.均价)):
    ax.text(v + (t.GMV / 1e4).max() * 0.012, i, f"{v:,.0f} 万｜{s:.1f}%｜均价 {p:,.0f} 元",
            va="center", fontsize=8, color=C["ink"])
tidy(ax, "x")
title(ax, "品牌 GMV 前 20：三星一家独占 27%，橙色为前三",
      f"口径：{len(valid):,} 条有品牌标识的记录，合计 GMV {tot / 1e8:.2f} 亿元")
save(fig, os.path.join(FIG, "fig5_1_brand_top20.png"),
     "注：末列为该品牌单件成交均价，用于区分“高价少量”与“低价走量”两类品牌")

# ---------------- 图 5-2 帕累托 ----------------
share = b["GMV份额%"].values
cum = np.cumsum(share)
fig, ax = plt.subplots(figsize=(8.4, 3.8))
n = min(len(cum), 120)
ax.bar(np.arange(1, n + 1), share[:n], color=C["pale"], width=0.86, zorder=3, label="单品牌份额")
ax.set_xlabel("品牌排名（按 GMV 降序）")
ax.set_ylabel("单品牌 GMV 份额（%）")
ax.set_xlim(0, n + 2)
ax2 = ax.twinx()
ax2.plot(np.arange(1, n + 1), cum[:n], color=C["navy"], lw=2.0, zorder=5, label="累计份额")
ax2.set_ylabel("累计份额（%）")
ax2.set_ylim(0, 104)
ax2.grid(False)
for s in ("top",):
    ax2.spines[s].set_visible(False)
for k, cl in [(5, C["orange"]), (10, C["yellow"]), (20, C["sky"])]:
    ax2.axvline(k, color=cl, ls=":", lw=1.2)
    ax2.scatter([k], [cum[k - 1]], color=cl, s=26, zorder=6)
    ax2.annotate(f"CR{k} {cum[k - 1]:.0f}%", (k, cum[k - 1]), textcoords="offset points",
                 xytext=(6, -11), fontsize=8.4, color=cl, fontweight="bold")
ax2.axhline(cum[min(len(cum), 100) - 1], color=C["gray"], ls="--", lw=0.9, alpha=0.7)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="lower right", fontsize=8.4)
tidy(ax)
title(ax, "品牌集中度：前 10 个品牌拿走 7 成销售额，长尾极长",
      f"共 {len(b):,} 个有效品牌，第 21 名之后合计仅占 {long_tail:.1f}%")
save(fig, os.path.join(FIG, "fig5_2_brand_pareto.png"),
     "注：横轴仅显示前 120 名，其余品牌份额过小未绘制；口径同图 5-1")

# ---------------- 图 5-3 品牌 × 价格带 ----------------
bands = ["<50", "50-100", "100-300", "300-500", "500-1000", "1000-2000", ">2000"]
sub = valid[valid.brand.isin(top20.brand.head(10))]
mat = (sub.groupby(["brand", "price_band"])["price"].sum()
       .unstack(fill_value=0).reindex(index=top20.brand.head(10), columns=bands, fill_value=0))
mat = mat.div(mat.sum(axis=1), axis=0) * 100

fig, ax = plt.subplots(figsize=(8.2, 4.4))
im = ax.imshow(mat.values, aspect="auto", cmap="Blues", vmin=0, vmax=70)
ax.set_xticks(range(len(bands)))
ax.set_xticklabels([b.replace("-", "–") for b in bands], fontsize=8.6)
ax.set_yticks(range(len(mat.index)))
ax.set_yticklabels(mat.index, fontsize=9)
ax.set_xlabel("单件价格带（元）")
ax.grid(False)
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = mat.values[i, j]
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8,
                color="white" if v > 42 else C["ink"])
cb = fig.colorbar(im, ax=ax, pad=0.012, fraction=0.026)
cb.set_label("品牌内 GMV 占比（%）", fontsize=8)
cb.ax.tick_params(labelsize=7.5)
cb.outline.set_visible(False)
title(ax, "主力品牌的价格结构：三星靠 100–300 元走量，苹果 8 成收入来自 500 元以上",
      "行为品牌、列为价格带，数值为该品牌 GMV 在自身各价格带的分布占比（按行合计 100%）")
save(fig, os.path.join(FIG, "fig5_3_brand_price.png"),
     "注：仅取 GMV 前 10 的品牌；可据此判断品牌是“低价走量型”还是“高客单型”")

print("\n前 10 品牌的价格重心：")
for bd in mat.index:
    r = mat.loc[bd]
    print(f"  {bd:<12} 主力价格带 {r.idxmax():>9}（{r.max():.0f}%）  500 元以上占比 {r[['500-1000', '1000-2000', '>2000']].sum():.0f}%")
