#!/usr/bin/env python3
import argparse
import json

# 示例限制，不是真实平台官方规则，仅用于演示
PLATFORM_LIMITS = {
    "公众号": 64,
    "小红书": 20,
    "B站": 30,
}


def main():
    parser = argparse.ArgumentParser(description="校验标题长度")
    parser.add_argument("--title", required=True, help="待校验标题")
    parser.add_argument("--platform", default="", help="目标平台")
    args = parser.parse_args()

    limit = PLATFORM_LIMITS.get(args.platform)
    length = len(args.title)
    passed = True if limit is None else length <= limit

    result = {
        "title": args.title,
        "platform": args.platform or "未指定",
        "length": length,
        "limit": limit,
        "passed": passed,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
