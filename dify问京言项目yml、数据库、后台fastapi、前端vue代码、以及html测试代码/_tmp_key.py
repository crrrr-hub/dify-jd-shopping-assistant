#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为导入的 Dify app 创建 API key"""
import base64
import json
import requests

BASE = "http://nginx"
APP_ID = "1683f4e3-d44a-4a41-a033-1275773ddc18"


def login():
    pw_b64 = base64.b64encode(b"cr620719").decode()
    s = requests.Session()
    r = s.post(
        f"{BASE}/console/api/login",
        json={"email": "1471192109@qq.com", "password": pw_b64},
        headers={"Origin": BASE, "Referer": f"{BASE}/signin"},
        timeout=10,
    )
    if r.status_code != 200:
        print("LOGIN FAIL:", r.text[:300]); raise SystemExit(1)
    print("LOGIN OK")
    return s


def get_csrf_headers(s):
    csrf = s.cookies.get("csrf_token", "")
    return {"Origin": BASE, "Referer": f"{BASE}/apps", "X-CSRF-Token": csrf}


def create_api_key(s):
    # 先看现有 keys
    r = s.get(
        f"{BASE}/console/api/apps/{APP_ID}/api-keys",
        headers=get_csrf_headers(s),
        timeout=10,
    )
    print("LIST KEYS status:", r.status_code, "body:", r.text[:300])

    # 创建新 key
    r = s.post(
        f"{BASE}/console/api/apps/{APP_ID}/api-keys",
        json={},
        headers=get_csrf_headers(s),
        timeout=10,
    )
    print("CREATE KEY status:", r.status_code)
    print("CREATE KEY body:", r.text[:500])
    return r.json() if r.status_code in (200, 201) else None


def publish_app(s):
    # 必须发布后才能用
    r = s.post(
        f"{BASE}/console/api/apps/{APP_ID}/publish",
        json={},
        headers=get_csrf_headers(s),
        timeout=30,
    )
    print("PUBLISH status:", r.status_code, "body:", r.text[:300])


def main():
    s = login()
    key_data = create_api_key(s)
    if key_data:
        print("====KEY====")
        # Dify 返回结构通常 {"id": "...", "token": "app-xxx", ...}
        token = key_data.get("token") or key_data.get("data", {}).get("token")
        print(f"API_KEY={token}")
        # 把 token 写到主机挂载的 .env
        if token:
            with open("/mnt/yml/api_key.txt", "w") as f:
                f.write(token)
    # publish_app(s)


if __name__ == "__main__":
    main()