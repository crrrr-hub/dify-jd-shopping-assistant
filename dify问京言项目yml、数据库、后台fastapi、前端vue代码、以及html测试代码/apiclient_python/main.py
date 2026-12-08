import requests
import json

url = "http://localhost/v1/chat-messages"

headers = {
    "Authorization": "Bearer app-dBB2cODpmWeFwYCD65zrNWJW",
    "Content-Type": "application/json"
}

data = {
    "inputs": {},
    "query": "想买一个手机 8GB",
    "response_mode": "streaming",
    "conversation_id": "",
    "user": "abc-123",
    "files": [
        {
            "type": "image",
            "transfer_method": "remote_url",
            "url": "https://cloud.dify.ai/logo/logo-site.png"
        }
    ]
}

# streaming 模式，设置 stream=True
response = requests.post(url, headers=headers, json=data, stream=True)

# 逐行读取并解析 SSE 流式响应
for line in response.iter_lines():
    if line:
        decoded_line = line.decode("utf-8")
        if decoded_line.startswith("data:"):
            json_str = decoded_line[len("data:"):].strip()
            if json_str and json_str != "[DONE]":
                try:
                    event_data = json.loads(json_str)
                    # 打印完整事件
                    print(event_data)

                    # 如果只想看模型输出的文本片段，可以用下面这行
                    # if event_data.get("event") == "message":
                    #     print(event_data.get("answer", ""), end="", flush=True)
                except json.JSONDecodeError:
                    pass
