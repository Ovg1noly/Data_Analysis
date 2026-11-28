# -*- coding: utf-8 -*-
"""_style.py —— 全项目共用的绘图样式与路径工具，避免每个任务重复写一遍。"""
import os
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 统一配色（浅色主题，适合打印与放进报告）
C = dict(
    navy="#173F5F", blue="#20639B", sky="#3CAEA3", teal="#2E8B8B",
    orange="#ED553B", yellow="#F2C14E", gray="#8C9BAA", ink="#22303C",
    pale="#D6E4EF", light="#EEF3F8",
)

ROOT = os.path.dirname(os.path.abspath(__file__))

# 各任务文件夹
T3 = os.path.join(ROOT, "任务3_数据读取与预处理")
T4 = os.path.join(ROOT, "任务4_月度消费趋势")
T5 = os.path.join(ROOT, "任务5_品牌消费分析")
T6 = os.path.join(ROOT, "任务6_用户个体消费分析")
T7 = os.path.join(ROOT, "任务7_用户消费行为分析")
T8 = os.path.join(ROOT, "任务8_项目报告")

CLEAN_CSV = os.path.join(T3, "clean_orders.csv")
RAW_CSV = os.path.join(os.path.dirname(ROOT), "kz.csv")


def setup():
    """设置中文字体与基础样式。"""
    avail = {f.name for f in font_manager.fontManager.ttflist}
    for name in ["Microsoft YaHei", "DengXian", "SimHei", "SimSun"]:
        if name in avail:
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams.update({
        "axes.unicode_minus": False,
        "figure.dpi": 160,
        "savefig.dpi": 160,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#B9C6D2",
        "axes.linewidth": 0.9,
        "axes.labelcolor": C["ink"],
        "text.color": C["ink"],
        "xtick.color": C["ink"],
        "ytick.color": C["ink"],
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "axes.titlesize": 12,
        "axes.labelsize": 9.5,
        "axes.grid": True,
        "grid.color": "#E7ECF1",
        "grid.linewidth": 0.9,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "font.size": 10,
    })


def tidy(ax, grid_axis="y"):
    """去掉上右边框，只留一个方向的网格。"""
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis)
    return ax


def title(ax, text, sub=None):
    ax.set_title(text, loc="left", pad=16 if sub else 10, fontweight="bold", fontsize=11.5)
    if sub:
        ax.text(0, 1.022, sub, transform=ax.transAxes, fontsize=8.6, color=C["gray"])


def note(fig, text):
    fig.text(0.012, -0.10, text, fontsize=7.8, color=C["gray"], ha="left")


def save(fig, path, note_text=None):
    if note_text:
        note(fig, note_text)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"   图已保存 -> {os.path.basename(path)}")


def fmt_wan(v, _=None):
    """元 → 万元"""
    return f"{v / 1e4:,.0f}"


def pct(v, _=None):
    return f"{v:.0f}%"
