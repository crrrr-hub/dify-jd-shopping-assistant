---
name: title-polish
description: 当用户想润色标题、让标题更有吸引力时使用本技能。它会分析原标题，给出 3 个不同风格的改写方案。
---

# 标题润色

## 什么时候用
用户说“帮我改个标题”“标题不够吸引人”时。

## 读取 references 的时机

- 生成方案前，先读 `references/title-style-guide.md`。
- 如果用户指定平台，再读 `references/platform-rules.md`。
- 如果用户没指定平台，不要读 `platform-rules.md`。

## 怎么做

1. 读 `references/title-style-guide.md`，了解标题风格规范。
2. 读原文，判断受众。
3. 如果用户指定平台，读 `references/platform-rules.md`。
4. 给出 3 个方案：简洁有力、制造悬念、用数字。
5. 每个方案附一句“为什么这么改”。
6. 最后让用户挑一个，不要擅自替换。

## 能力边界

- 不擅自替换标题。
- 不编造数据。
- 用户没指定平台时，不强行套用平台规则。