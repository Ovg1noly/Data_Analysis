# -*- coding: utf-8 -*-
"""config.py —— 全局配置（数据库连接、路径、中文字体）"""
import os

DB = dict(host="127.0.0.1", port=3306, user="root", password="123456",
          database="ec_retail", charset="utf8mb4")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE, "data", "clean")
RES_DIR = os.path.join(BASE, "data", "results")
FIG_DIR = os.path.join(BASE, "report", "figures")
SQL_DIR = os.path.join(BASE, "sql")
EXCEL_DIR = os.path.join(BASE, "excel")

CN_FONT = "Microsoft YaHei"

WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
