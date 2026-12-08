#!/usr/bin/env python3
import base64, requests
BASE = "http://nginx"
APP_ID = "1683f4e3-d44a-4a41-a033-1275773ddc18"

s = requests.Session()
pw = base64.b64encode(b"cr620719").decode()
s.post(f"{BASE}/console/api/login", json={"email":"1471192109@qq.com","password":pw},
       headers={"Origin":BASE,"Referer":f"{BASE}/signin"})
H = {"Origin":BASE,"Referer":f"{BASE}/apps","X-CSRF-Token":s.cookies.get("csrf_token","")}

# 正确的 publish 路径
r = s.post(f"{BASE}/console/api/apps/{APP_ID}/workflows/publish",
           json={"marked_name":"v1","marked_comment":"auto-import"},
           headers=H, timeout=30)
print("PUBLISH:", r.status_code, r.text[:600])

# 再测 chat
API_KEY = "app-MK4xezTuenaMQ45IM5htnfte"
for mode in ["blocking","streaming"]:
    print(f"\n==== mode={mode} ====")
    url = f"{BASE}/v1/chat-messages"
    payload = {"inputs": {}, "query": "你好", "response_mode": mode, "user":"test-user"}
    try:
        if mode == "blocking":
            r = requests.post(url, json=payload,
                              headers={"Authorization":f"Bearer {API_KEY}"}, timeout=60)
            print("status:", r.status_code)
            print("body:", r.text[:600])
        else:
            r = requests.post(url, json=payload, stream=True,
                              headers={"Authorization":f"Bearer {API_KEY}"}, timeout=30)
            print("status:", r.status_code)
            n=0
            for line in r.iter_lines():
                if line:
                    print(" >", line.decode("utf-8")[:200])
                    n+=1
                    if n>=10: break
    except Exception as e:
        print("ERR:", e)