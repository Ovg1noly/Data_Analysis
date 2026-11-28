# -*- coding: utf-8 -*-
"""
05_visual.py —— 可视化图表生成（matplotlib）
输入: data/results/q*.csv
输出: report/figures/fig01_*.png ... fig12_*.png + kpi.json
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CN_FONT, FIG_DIR, RES_DIR

os.makedirs(FIG_DIR, exist_ok=True)

# ---------------------------------------------------------------- 全局样式
plt.rcParams.update({
    "font.sans-serif": [CN_FONT, "SimHei", "Arial Unicode MS"],
    "font.family": "sans-serif",
    "axes.unicode_minus": False,
    "figure.dpi": 160,
    "savefig.dpi": 160,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#D8DEE6",
    "axes.linewidth": 0.8,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlecolor": "#1F2A37",
    "axes.labelsize": 10,
    "axes.labelcolor": "#4A5568",
    "xtick.color": "#5A6675",
    "ytick.color": "#5A6675",
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "grid.color": "#E6EAF0",
    "grid.linewidth": 0.7,
    "legend.frameon": False,
    "legend.fontsize": 9,
})

C = {
    "navy": "#1F3A5F", "blue": "#2E6DA4", "sky": "#7BA7C7", "pale": "#C9D9E6",
    "orange": "#E8833A", "gold": "#F2B544", "red": "#C0392B", "teal": "#3E8E7E",
    "gray": "#8A94A6", "ink": "#1F2A37",
}
PALETTE = [C["navy"], C["blue"], C["sky"], C["orange"], C["teal"],
           C["gold"], C["gray"], C["pale"], "#9B7EBD", "#B85C5C", "#6C8E3E"]


def load(name):
    return pd.read_csv(os.path.join(RES_DIR, f"{name}.csv"))


def wan(x, _=None):
    """把元换算成万元标签"""
    if abs(x) >= 1e8:
        return f"{x/1e8:.1f}亿"
    return f"{x/1e4:.0f}万"


def style_ax(ax, ygrid=True, xgrid=False):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#D8DEE6")
    ax.spines["bottom"].set_color("#D8DEE6")
    if ygrid:
        ax.yaxis.grid(True, zorder=0)
    if xgrid:
        ax.xaxis.grid(True, zorder=0)
    ax.set_axisbelow(True)


def note(fig, text):
    fig.text(0.01, -0.02, text, fontsize=7.5, color="#8A94A6", ha="left")


def save(fig, name):
    path = os.path.join(FIG_DIR, name)
    fig.savefig(path)
    plt.close(fig)
    print("  ->", name)


print("开始生成图表 ...")

# ================================================================ F1 月度趋势
q1 = load("q01_monthly_trend")
fig, ax = plt.subplots(figsize=(9.6, 4.6))
x = np.arange(len(q1))
bars = ax.bar(x, q1["日均GMV"], width=0.55, color=C["blue"], zorder=3, label="日均 GMV（万元）")
for i, (b, v) in enumerate(zip(bars, q1["日均GMV"])):
    if i in (7, 8):                          # 8、9 月高亮
        b.set_color(C["orange"])
ax.set_xticks(x)
ax.set_xticklabels(q1["月份"])
ax.set_ylabel("日均 GMV（万元）")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{v/1e4:,.0f}"))
ax.set_ylim(0, q1["日均GMV"].max() * 1.34)
for xi, v in zip(x, q1["日均GMV"]):
    ax.text(xi, v + q1["日均GMV"].max() * 0.02, f"{v/1e4:,.0f}", ha="center",
            fontsize=8.2, color=C["ink"])
ax2 = ax.twinx()
ax2.plot(x, q1["客单价"], color=C["navy"], marker="o", ms=4.5, lw=1.8,
         zorder=4, label="客单价（元）")
ax2.set_ylabel("客单价（元）")
ax2.set_ylim(q1["客单价"].min() * 0.75, q1["客单价"].max() * 1.2)
ax2.spines["top"].set_visible(False)
ax2.tick_params(colors="#5A6675", labelsize=9)
ax.set_title("月度日均 GMV 与客单价：8–9 月为样本期最佳月份", loc="left", pad=14)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.02))
style_ax(ax)
note(fig, "采用日均口径以消除各月记录密度差异（4 月、11 月记录稀疏）；客单价=月度 GMV/月度订单数")
save(fig, "fig01_monthly_trend.png")

# ================================================================ F2 日趋势 + 大促
q2 = load("q02_daily_trend")
q2["日期"] = pd.to_datetime(q2["日期"])
q2["ma7"] = q2["GMV"].rolling(7, min_periods=1).mean()
fig, ax = plt.subplots(figsize=(10, 4.4))
ax.fill_between(q2["日期"], q2["GMV"], color=C["pale"], alpha=0.55, zorder=2)
ax.plot(q2["日期"], q2["GMV"], color=C["sky"], lw=1.0, zorder=3, label="日 GMV")
ax.plot(q2["日期"], q2["ma7"], color=C["navy"], lw=2.0, zorder=4, label="7 日移动平均")
promos = [("2020-06-18", "6.18"), ("2020-09-09", "9.9"), ("2020-11-11", "双11")]
for d, lab in promos:
    d = pd.Timestamp(d)
    if d <= q2["日期"].max():
        y = q2.loc[q2["日期"] == d, "GMV"]
        if len(y):
            ax.axvline(d, color=C["orange"], ls="--", lw=1, alpha=0.8, zorder=1)
            ax.scatter([d], y.values, color=C["orange"], s=45, zorder=5)
            off = (-34, 12) if d > q2["日期"].max() - pd.Timedelta(days=20) else (4, 9)
            ax.annotate(lab, (d, y.values[0]), textcoords="offset points", xytext=off,
                        fontsize=8.5, color=C["orange"], fontweight="bold")
ax.set_ylabel("GMV（万元）")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{v/1e4:,.0f}"))
ax.set_title("日 GMV 走势：样本波动剧烈，8 月中下旬为峰值区间", loc="left", pad=12)
ax.legend(loc="upper left", ncol=2)
ax.margins(x=0.025)
style_ax(ax)
note(fig, "阴影为日 GMV，深色线为 7 日移动平均；虚线为大促日参考位；11 月数据截至 11-21 且记录稀疏")
save(fig, "fig02_daily_trend.png")

# ================================================================ F3 一级品类占比
q3 = load("q03_category_l1")
q3 = q3.sort_values("GMV", ascending=False)
top = q3.head(6).copy()
other = q3.iloc[6:]["GMV"].sum()
if other > 0:
    top = pd.concat([top, pd.DataFrame([{"一级品类": "其他品类", "GMV": other,
                                        "GMV占比百分比": q3.iloc[6:]["GMV占比百分比"].sum()}])])
fig, ax = plt.subplots(figsize=(8.4, 4.4))
colors = [C["navy"], C["blue"], C["gray"], C["sky"], C["orange"], C["pale"], "#B8C4D0"]
wedges, _, autot = ax.pie(
    top["GMV"], colors=colors[:len(top)], startangle=90, counterclock=False,
    autopct=lambda p: f"{p:.1f}%" if p > 2.5 else "",
    pctdistance=0.78, wedgeprops=dict(width=0.42, edgecolor="white", linewidth=1.6),
    textprops=dict(fontsize=9, color="white", fontweight="bold"))
ax.text(0, 0.10, "GMV 合计", ha="center", fontsize=9, color="#6B7684")
ax.text(0, -0.12, f"{q3['GMV'].sum()/1e8:.2f} 亿元", ha="center", fontsize=15,
        fontweight="bold", color=C["ink"])
ax.legend(wedges, [f"{n}  {v/1e4:,.0f}万" for n, v in zip(top["一级品类"], top["GMV"])],
          loc="center left", bbox_to_anchor=(0.96, 0.5), fontsize=9)
ax.set_title("一级品类 GMV 结构：电子与家电双核，合计逾七成", loc="left", pad=12)
note(fig, "“未分类”为源数据 category_code 缺失（占 39.5% 记录）无法归类的部分，已单列不参与品类结论")
save(fig, "fig03_category_pie.png")

# ================================================================ F4 二级品类 Top10
q4 = load("q04_category_l2").head(10).sort_values("GMV")
fig, ax = plt.subplots(figsize=(8.8, 4.6))
bars = ax.barh(q4["二级品类"], q4["GMV"], color=C["blue"], height=0.62, zorder=3)
bars[-1].set_color(C["orange"])
for b, v, p in zip(bars, q4["GMV"], q4["GMV占比百分比"]):
    ax.text(v + q4["GMV"].max() * 0.012, b.get_y() + b.get_height() / 2,
            f"{v/1e4:,.0f} 万 ({p:.1f}%)", va="center", fontsize=8.5, color=C["ink"])
ax.set_xlabel("GMV（万元）")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{v/1e4:,.0f}"))
ax.set_xlim(0, q4["GMV"].max() * 1.30)
ax.set_title("二级品类 GMV Top10：智能手机是绝对第一大细分市场", loc="left", pad=12)
style_ax(ax, ygrid=False, xgrid=True)
note(fig, "括号内为占全部有效 GMV 的比重；已剔除“未分类”记录")
save(fig, "fig04_category_l2.png")

# ================================================================ F5 品牌帕累托
q5 = load("q05_brand_top").head(15).sort_values("GMV", ascending=True)
fig, ax = plt.subplots(figsize=(8.8, 5.0))
bars = ax.barh(q5["品牌"], q5["GMV"], color=C["pale"], height=0.66, zorder=3)
for i, b in enumerate(bars):
    b.set_color(C["navy"] if i >= len(bars) - 3 else C["blue"])
for b, v, p in zip(bars, q5["GMV"], q5["GMV占比百分比"]):
    ax.text(v + q5["GMV"].max() * 0.012, b.get_y() + b.get_height() / 2,
            f"{v/1e4:,.0f}万 · {p:.1f}%", va="center", fontsize=8.2, color=C["ink"])
ax.set_xlabel("GMV（万元）")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{v/1e4:,.0f}"))
ax.set_xlim(0, q5["GMV"].max() * 1.35)
ax.set_title("品牌 GMV Top15：三星、苹果构成第一梯队，头部集中度高", loc="left", pad=12)
style_ax(ax, ygrid=False, xgrid=True)
note(fig, "品牌口径来自 dim_product.brand；CR5=55.8%、CR10=69.6%，长尾品牌（第 21 名及以后）仅占 17.4%")
save(fig, "fig05_brand_top.png")

# ================================================================ F6 价格带
q7 = load("q07_price_band")
fig, ax = plt.subplots(figsize=(9.2, 4.5))
x = np.arange(len(q7))
w = 0.38
b1 = ax.bar(x - w / 2, q7["件数占比百分比"], w, color=C["pale"], label="销量件数占比", zorder=3)
b2 = ax.bar(x + w / 2, q7["GMV占比百分比"], w, color=C["blue"], label="GMV 占比", zorder=3)
for bars in (b1, b2):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.6, f"{h:.1f}", ha="center",
                fontsize=8, color=C["ink"])
ax.set_xticks(x)
ax.set_xticklabels([s.split(". ")[1] for s in q7["价格带"]], rotation=0)
ax.set_ylabel("占比（%）")
ax.set_title("价格带结构：50 元以下贡献 54% 销量却仅 7% 销售额", loc="left", pad=12)
ax.legend(loc="upper right")
style_ax(ax)
note(fig, "左侧为件数占比，右侧为 GMV 占比；价格带按单件成交价划分")
save(fig, "fig06_price_band.png")

# ================================================================ F7 时段分布
q8 = load("q08_hourly")
fig, ax = plt.subplots(figsize=(9.2, 4.3))
colors = [C["orange"] if h in (12, 13, 14, 15, 16, 17, 18, 19, 20, 21) else C["sky"]
          for h in q8["小时"]]
bars = ax.bar(q8["小时"], q8["订单数"], color=colors, width=0.72, zorder=3)
peak = q8.loc[q8["订单数"].idxmax()]
ax.annotate(f"峰值 {int(peak['小时'])}:00\n{int(peak['订单数']):,} 单",
            (peak["小时"], peak["订单数"]), textcoords="offset points", xytext=(-6, 12),
            ha="center", fontsize=8.5, color=C["orange"], fontweight="bold")
ax.set_xticks(range(0, 24))
ax.set_xlabel("下单小时（北京时间）")
ax.set_ylabel("订单数")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{v/1e4:.0f}万" if v >= 1e4 else f"{v:,.0f}"))
ax.set_title("下单时段分布：12–19 时为成交主战场，凌晨为明显低谷", loc="left", pad=12)
style_ax(ax)
note(fig, "原始时间为 UTC，已统一 +8 小时换算为北京时间；橙色柱为 12–21 时核心时段")
save(fig, "fig07_hourly.png")

# ================================================================ F8 热力图
q9 = load("q09_weekday_hour")
pivot = q9.pivot_table(index="星期", columns="小时", values="订单数", aggfunc="sum")
pivot = pivot.reindex(["周一", "周二", "周三", "周四", "周五", "周六", "周日"])
fig, ax = plt.subplots(figsize=(10, 3.9))
data = pivot.values
im = ax.imshow(data, aspect="auto", cmap="YlGnBu", interpolation="nearest")
ax.set_xticks(range(24))
ax.set_xticklabels(range(24), fontsize=8)
ax.set_yticks(range(7))
ax.set_yticklabels(pivot.index, fontsize=9)
ax.set_xlabel("下单小时（北京时间）")
thr = np.nanpercentile(data, 72)
for i in range(data.shape[0]):
    for j in range(data.shape[1]):
        v = data[i, j]
        if v >= thr:
            ax.text(j, i, f"{v/1000:.1f}k" if v >= 1000 else f"{v:.0f}", ha="center",
                    va="center", fontsize=6.4, color="white", fontweight="bold")
cb = fig.colorbar(im, ax=ax, pad=0.015, fraction=0.028)
cb.set_label("订单数", fontsize=8)
cb.ax.tick_params(labelsize=7)
ax.set_title("星期 × 小时下单热力：工作日与周末形态一致，12–19 时为共同高峰", loc="left", pad=12)
note(fig, "色深代表订单量，仅标注高于 72 分位的格子便于阅读")
save(fig, "fig08_heatmap.png")

# ================================================================ F9 订单金额分档
q14 = load("q14_order_value_dist")
fig, ax = plt.subplots(figsize=(8.6, 4.3))
x = np.arange(len(q14))
bars = ax.bar(x, q14["订单数"], color=C["sky"], width=0.6, zorder=3)
bars[1].set_color(C["blue"])
for b, v, p in zip(bars, q14["订单数"], q14["订单占比百分比"]):
    lab = f"{v/1e4:.1f}万\n{p:.1f}%" if v >= 10000 else f"{v:,.0f}\n{p:.1f}%"
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + q14["订单数"].max() * 0.02,
            lab, ha="center", fontsize=8, color=C["ink"])
ax.set_xticks(x)
ax.set_xticklabels([s.split(". ")[1] for s in q14["订单金额档"]], fontsize=8.5)
ax.set_ylabel("订单数")
ax.set_ylim(0, q14["订单数"].max() * 1.25)
ax.set_title("订单金额分布：近半数订单不足 100 元，500 元以上仅占 14%", loc="left", pad=12)
style_ax(ax)
note(fig, "订单金额 = 同一 order_id 下所有明细金额之和")
save(fig, "fig09_order_value.png")

# ================================================================ F10 复购分布
q15 = load("q15_user_repeat")
q15 = q15[q15["购买订单数"] <= 10]
fig, ax = plt.subplots(figsize=(8.4, 4.3))
bars = ax.bar(q15["购买订单数"].astype(str), q15["用户占比百分比"], color=C["blue"],
              width=0.62, zorder=3)
bars[0].set_color(C["orange"])
for b, v in zip(bars, q15["用户占比百分比"]):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{v:.1f}%",
            ha="center", fontsize=8.3, color=C["ink"])
ax.set_xlabel("用户购买订单数（单）")
ax.set_ylabel("用户占比（%）")
ax.set_title("用户复购结构：68% 用户仅下单 1 次，复购率 31.9%", loc="left", pad=12)
style_ax(ax)
note(fig, "样本为含 user_id 的 59.9 万条记录、23.4 万用户；缺失 user_id 的记录不参与用户级指标")
save(fig, "fig10_user_repeat.png")

# ================================================================ F11 品类月度结构
q11 = load("q11_category_month_matrix")
pivot = q11.pivot_table(index="月份", columns="一级品类", values="GMV", aggfunc="sum").fillna(0)
pivot = pivot.drop(columns=[c for c in ["unknown"] if c in pivot.columns])
order = pivot.sum().sort_values(ascending=False).index
pivot = pivot[order]
keep = list(order[:4]) + ["其他"]
pivot["其他"] = pivot[[c for c in order[4:]]].sum(axis=1)
share = pivot.div(pivot.sum(axis=1), axis=0) * 100
fig, ax = plt.subplots(figsize=(9.4, 4.7))
cols = [C["navy"], C["blue"], C["sky"], C["teal"], C["pale"]]
ax.stackplot(share.index, [share[c] for c in keep], labels=keep, colors=cols[:len(keep)],
             alpha=0.96, edgecolor="white", linewidth=0.9)
ax.set_xlim(1, 11)
ax.set_ylim(0, 100)
ax.set_xticks(range(1, 12))
ax.set_xticklabels([f"{m}月" for m in range(1, 12)], fontsize=8.5)
ax.set_ylabel("GMV 结构占比（%）")
ax.set_xlabel("月份")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.30), ncol=5, fontsize=8.5,
          handlelength=1.4, columnspacing=1.6)
ax.set_title("品类结构：家电份额 5–6 月冲高，电子与电脑 8 月后回升", loc="left", pad=12)
style_ax(ax)
note(fig, "按一级品类 GMV 占当月有效 GMV 的比重绘制；已剔除“未分类”记录（占记录 39.5%）后归一化")
save(fig, "fig11_category_mix.png")

# ================================================================ F12 品类价格结构
q21 = load("q21_category_price_matrix")
mat = q21.pivot_table(index="一级品类", columns="价格带", values="品类内占比百分比", aggfunc="sum")
order = ["appliances", "electronics", "computers", "furniture", "stationery",
         "unknown", "sport", "apparel", "kids", "medicine", "auto",
         "construction", "accessories", "country_yard"]
order = [o for o in order if o in mat.index]
mat = mat.loc[order]
fig, ax = plt.subplots(figsize=(9.4, 4.8))
im = ax.imshow(mat.values, aspect="auto", cmap="Blues", vmin=0, vmax=100)
ax.set_xticks(range(len(mat.columns)))
ax.set_xticklabels([c.split(". ")[1] for c in mat.columns], fontsize=8.5)
ax.set_yticks(range(len(mat.index)))
ax.set_yticklabels(mat.index, fontsize=9)
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = mat.values[i, j]
        if np.isnan(v):
            continue
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.6,
                color="white" if v > 55 else "#34495E")
ax.set_xlabel("单件价格带（元）")
cb = fig.colorbar(im, ax=ax, pad=0.012, fraction=0.025)
cb.set_label("品类内 GMV 占比（%）", fontsize=8)
cb.ax.tick_params(labelsize=7)
ax.set_title("品类价格结构：家电走 100–500 元主力价位，电脑 57% 收入来自 500 元以上", loc="left", pad=12)
note(fig, "数值为该品类 GMV 在自身各价格带的分布占比，按行加总为 100%")
save(fig, "fig12_category_price.png")

# ================================================================ KPI 汇总
q16 = load("q16_user_summary").iloc[0]
q6 = load("q06_brand_concentration").iloc[0]
q3 = load("q03_category_l1")
q13 = load("q13_order_size")
cls = json.load(open(os.path.join(RES_DIR, "cleaning_stats.json"), encoding="utf-8"))
kpi = {
    "rows": int(cls["final_rows"]), "orders": int(cls["final_orders"]),
    "gmv": round(float(cls["final_gmv"]), 2),
    "aov": round(float(cls["final_avg_order_value"]), 2),
    "item_price": round(float(cls["final_avg_item_price"]), 2),
    "brands": int(cls["final_brands"]), "products": int(cls["final_products"]),
    "users": int(q16["有ID用户数"]), "repurchase": float(q16["复购率百分比"]),
    "arpu": float(q16["人均消费额"]), "orders_per_user": float(q16["人均订单数"]),
    "cr5": float(q6["CR5"]), "cr10": float(q6["CR10"]), "cr20": float(q6["CR20"]),
    "top1_brand": "samsung", "top1_brand_share": 27.08,
    "top1_cat": q3.iloc[0]["一级品类"], "top1_cat_share": float(q3.iloc[0]["GMV占比百分比"]),
    "cat2_share": float(q3.iloc[1]["GMV占比百分比"]),
    "unknown_share": float(q3[q3["一级品类"] == "unknown"]["GMV占比百分比"].iloc[0]),
    "single_item_order": float(q13[q13["订单件数"] == 1]["订单占比百分比"].iloc[0]),
    "keep_rate": round(float(cls["keep_rate"]) * 100, 2),
    "peak_month": "9", "gmv_peak_month": float(q1["GMV"].max()),
    "time_min": cls["time_min"], "time_max": cls["time_max"],
}
json.dump(kpi, open(os.path.join(RES_DIR, "kpi.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("  -> kpi.json")
print("图表全部生成完毕 ->", FIG_DIR)
