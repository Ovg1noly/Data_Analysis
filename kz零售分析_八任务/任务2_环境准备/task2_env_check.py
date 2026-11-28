# -*- coding: utf-8 -*-
"""
任务2　环境准备
检查 Python 版本、依赖库、数据文件、输出目录权限、中文字体，结果写入 环境检查报告.txt
运行： python task2_env_check.py
"""
import os
import platform
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
lines = []


def w(s=""):
    print(s)
    lines.append(str(s))


w("=" * 62)
w("任务2　分析环境检查报告")
w("=" * 62)
w(f"检查时间       : {__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S}")
w(f"操作系统       : {platform.system()} {platform.release()} ({platform.machine()})")
w(f"Python 版本    : {sys.version.split()[0]}   ({sys.executable})")

# ---------------- 1. 依赖库 ----------------
w("\n[1] 依赖库版本")
need = [
    ("pandas", "数据处理核心库，负责读取、清洗、分组聚合"),
    ("numpy", "数值计算"),
    ("matplotlib", "绘制分析图表"),
    ("openpyxl", "读写 Excel（任务 8 的汇总表）"),
    ("docx", "生成 Word 分析报告（python-docx）"),
]
missing = []
for mod, why in need:
    try:
        m = __import__(mod)
        ver = getattr(m, "__version__", "-")
        w(f"  [OK]  {mod:<12} {ver:<10}  {why}")
    except ImportError:
        missing.append(mod)
        w(f"  [NO]  {mod:<12} {'未安装':<10}  {why}")

if missing:
    w("\n  安装命令： pip install " + " ".join(
        "python-docx" if x == "docx" else x for x in missing))

# ---------------- 2. 数据文件 ----------------
w("\n[2] 数据文件")
src = os.path.join(os.path.dirname(ROOT), "kz.csv")
if os.path.exists(src):
    size = os.path.getsize(src) / 1024 ** 2
    with open(src, "r", encoding="utf-8", errors="replace") as f:
        head = f.readline().strip()
        n = sum(1 for _ in f)
    w(f"  [OK]  {src}")
    w(f"        大小 {size:.0f} MB | 数据行 {n:,} | 表头 {head}")
else:
    w(f"  [NO]  未找到 {src}，请把 kz.csv 放到 D:/项目/ 下")

# ---------------- 3. 目录与写入权限 ----------------
w("\n[3] 各任务目录写入测试")
for d in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, d)
    if not os.path.isdir(p) or not d.startswith("任务"):
        continue
    try:
        t = os.path.join(p, ".write_test")
        open(t, "w").close()
        os.remove(t)
        w(f"  [OK]  {d}")
    except Exception as e:
        w(f"  [NO]  {d} -> {e}")

# ---------------- 4. 中文字体 ----------------
w("\n[4] 中文字体")
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager

avail = {f.name for f in font_manager.fontManager.ttflist}
hit = [n for n in ["Microsoft YaHei", "DengXian", "SimHei", "SimSun"] if n in avail]
w(f"  可用中文字体: {hit if hit else '无（图表中文会显示为方框）'}")

w("\n" + "=" * 62)
w("结论：" + ("环境就绪，可以进入任务 3。" if not missing else f"缺少 {len(missing)} 个库，请先安装。"))
w("=" * 62)

with open(os.path.join(OUT_DIR, "环境检查报告.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\n报告已保存 -> 环境检查报告.txt")
