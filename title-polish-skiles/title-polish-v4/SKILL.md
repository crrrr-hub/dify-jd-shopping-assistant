---
name: title-polish
description: 当用户想润色标题、让标题更有吸引力时使用本技能。它会分析原标题，给出 3 个不同风格的改写方案；用户指定平台时，会读取平台规则并校验标题长度，最后按统一模板输出。
---

# 标题润色

> 版本：v4 = references + scripts + assets 版（在 v3 的基础上，把最终输出的格式也沉淀成模板）。

## 什么时候用

用户说“帮我改个标题”“标题不够吸引人”时。

## 读取 references 的时机

- 生成方案前，先读 `references/title-style-guide.md`。
- 如果用户指定平台，再读 `references/platform-rules.md`。
- 如果用户没指定平台，不要读 `platform-rules.md`。

## 使用 scripts 的时机

- 当用户指定平台时，生成 3 个方案后，运行 `scripts/check_title_length.py` 校验每个方案。
- 脚本只做长度校验，不替代文案判断。
- 在 Skill 根目录运行，命令示例：
  `python scripts/check_title_length.py --title "方案标题" --platform "小红书"`

## 使用 assets 的时机

- 最终回复用户时，按 `assets/title-output-template.md` 组织内容。
- 模板是输出格式，不要原样输出占位符，要替换成实际内容。

## 怎么做

1. 读 `references/title-style-guide.md`，了解标题风格规范。
2. 读原文，判断受众。
3. 如果用户指定平台，读 `references/platform-rules.md`。
4. 给出 3 个方案：简洁有力、制造悬念、用数字。
5. 每个方案附一句“为什么这么改”。
6. 如果用户指定平台，对每个方案运行 `scripts/check_title_length.py`，把结果标注在方案里。
7. 按 `assets/title-output-template.md` 整理最终输出。
8. 最后让用户挑一个，不要擅自替换。

## 能力边界

- 不擅自替换标题。
- 不编造数据。
- 用户没指定平台时，不强行套用平台规则，也不运行平台长度校验（模板中长度校验填“未校验”）。
- 脚本只做长度校验，不作为文案好坏的唯一标准。
