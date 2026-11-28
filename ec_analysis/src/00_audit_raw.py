# -*- coding: utf-8 -*-
"""00_audit_raw.py —— 原始文本层面的结构审计，定位列错位与脏值形态"""
import os, re, collections

SRC = r"D:\项目\kz.csv"
cnt = collections.Counter()
bad_samples = collections.defaultdict(list)
month = collections.Counter()
last_empty = 0
cat_empty = 0
brand_empty = 0
numeric_cc = 0
maxf = 0

with open(SRC, "r", encoding="utf-8", errors="replace") as f:
    f.readline()
    for line in f:
        s = line.rstrip("\r\n")
        parts = s.count(",") + 1
        cnt[parts] += 1
        maxf = max(maxf, parts)
        if parts == 6:
            # time,order,product,(empty),price,user  -> 塌陷了 2 个空字段
            if len(bad_samples[6]) < 3:
                bad_samples[6].append(s)
            continue
        if parts != 8:
            if len(bad_samples[parts]) < 5:
                bad_samples[parts].append(s)
            continue
        fs = s.split(",")
        if fs[7] == "":
            last_empty += 1
            if len(bad_samples["userempty"]) < 3:
                bad_samples["userempty"].append(s)
        if fs[4] == "":
            cat_empty += 1
        if fs[5] == "":
            brand_empty += 1
            if len(bad_samples["brandempty"]) < 3:
                bad_samples["brandempty"].append(s)
        if fs[4] and re.fullmatch(r"\d+", fs[4]):
            numeric_cc += 1
            if len(bad_samples["numcc"]) < 3:
                bad_samples["numcc"].append(s)
        month[fs[0][:7]] += 1

print("字段数分布:", dict(cnt), " max:", maxf)
print("8字段行中 user 为空:", f"{last_empty:,}")
print("8字段行中 category_code 为空:", f"{cat_empty:,}")
print("8字段行中 brand 为空:", f"{brand_empty:,}")
print("8字段行中 category_code 是纯数字:", f"{numeric_cc:,}")
print("\n月份分布(原始文本):")
for k, v in sorted(month.items()):
    print(f"  {k} {v:>10,}")
print("\n样例:")
for k, v in bad_samples.items():
    print(f"-- {k}")
    for s in v[:3]:
        print("   " + s)
