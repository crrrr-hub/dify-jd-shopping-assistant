#!/usr/bin/env python3
import requests

API_KEY = "app-MK4xezTuenaMQ45IM5htnfte"
BASE = "http://nginx"  # 容器内走 docker 网络

for mode in ["blocking", "streaming"]:
    print(f"\n==== mode={mode} ====")
    url = f"{BASE}/v1/chat-messages"
    payload = {"inputs": {}, "query": "你好", "response_mode": mode, "user": "test-user"}
    try:
        if mode == "blocking":
            r = requests.post(url, json=payload,
                              headers={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/json"},
                              timeout=60)
            print("status:", r.status_code)
            print("body:", r.text[:1000])
        else:
            r = requests.post(url, json=payload, stream=True,
                              headers={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/json"},
                              timeout=30)
            print("status:", r.status_code)
            count = 0
            for line in r.iter_lines():
                if line:
                    print(" >", line.decode("utf-8")[:300])
                    count += 1
                    if count >= 10: break
    except Exception as e:
        print("ERR:", e)