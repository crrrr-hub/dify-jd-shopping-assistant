#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""修复 difyshop.sql 中的 DEFAULT 'now()' 问题。"""
import os
SRC = r'd:\cr\916\dify问京言项目yml、数据库、后台fastapi、前端vue代码、以及html测试代码\difyshop.sql'
DST = r'd:\cr\916\dify问京言项目yml、数据库、后台fastapi、前端vue代码、以及html测试代码\difyshop_fixed.sql'

with open(SRC, 'r', encoding='utf-8') as f:
    s = f.read()
n1 = s.count("DEFAULT 'now()'")
s = s.replace("DEFAULT 'now()'", 'DEFAULT CURRENT_TIMESTAMP')
with open(DST, 'w', encoding='utf-8') as f:
    f.write(s)
print(f'替换 {n1} 处 DEFAULT now() -> CURRENT_TIMESTAMP')
print(f'写入 {DST}')