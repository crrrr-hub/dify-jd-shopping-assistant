#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 Dify api 容器内运行：使用 JSON body 导入 yml (Dify 1.14 是 JSON)"""
import base64
import json
import sys
import requests

BASE = "http://nginx"
YML_PATH = "/mnt/yml/dify_jingdong_v2.yml"


def login():
    pw_b64 = base64.b64encode(b"cr620719").decode()
    s = requests.Session()
    r = s.post(
        f"{BASE}/console/api/login",
        json={"email": "1471192109@qq.com", "password": pw_b64},
        headers={"Origin": BASE, "Referer": f"{BASE}/signin"},
        timeout=10,
    )
    print("LOGIN status:", r.status_code)
    if r.status_code != 200:
        print("LOGIN body:", r.text[:500])
        sys.exit(1)
    print("Cookies:", {c.name: (c.value[:20] + "...") for c in s.cookies})
    return s


def list_apps(s):
    r = s.get(
        f"{BASE}/console/api/apps",
        params={"page": 1, "limit": 50},
        headers={"Origin": BASE},
        timeout=10,
    )
    print("LIST status:", r.status_code)
    if r.status_code != 200:
        print("LIST body:", r.text[:500])
        return []
    data = r.json()
    apps = data.get("data") or []
    print("Existing apps count:", len(apps))
    for a in apps[:20]:
        print(f"  - {a.get('id')} | {a.get('name')} | mode={a.get('mode')} | type={a.get('mode', a.get('app_mode'))}")
    return apps


def import_yml(s):
    with open(YML_PATH, "r", encoding="utf-8") as f:
        yaml_text = f.read()
    payload = {
        "mode": "yaml-content",
        "yaml_content": yaml_text,
    }
    csrf = s.cookies.get("csrf_token", "")
    headers = {"Origin": BASE, "Referer": f"{BASE}/apps", "Content-Type": "application/json"}
    if csrf:
        headers["X-CSRF-Token"] = csrf
    r = s.post(
        f"{BASE}/console/api/apps/imports",
        data=json.dumps(payload),
        headers=headers,
        timeout=60,
    )
    print("IMPORT status:", r.status_code)
    print("IMPORT body:", r.text[:2000])
    if r.status_code in (200, 201, 202):
        try:
            return r.json()
        except Exception:
            return None
    return None


def main():
    s = login()
    print("=== List before ===")
    list_apps(s)
    print("=== Import ===")
    result = import_yml(s)
    print("=== List after ===")
    apps = list_apps(s)


if __name__ == "__main__":
    main()