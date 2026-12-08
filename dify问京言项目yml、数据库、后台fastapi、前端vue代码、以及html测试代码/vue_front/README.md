# 京东问京言 · AI 智能导购前端

对话式 AI 导购界面（Vue 3 + Vite）。用户在对话框里用一句话描述想买的商品，
工作流会先做「意图识别 → 需求理解 → 商品检索 → 导购策略」，再返回**导购话术 + 候选商品卡片**；
用户可以点选话术给出的候选值继续追问，逐步收敛到目标商品。

- 对接 **Dify** `advanced-chat` 应用：`POST {difyBase}/v1/chat-messages`（SSE 流式）
- 对接 **fastapi_shop** 商品服务：`/api/aiList`、`/api/product/{id}`、`/api/health`

---

## 一、快速开始

```bash
cd vue_front
npm install
npm run dev          # http://localhost:5173
```

前置条件（三者都开好即可直接用默认配置）：

| 服务       | 默认地址                 | 说明                                   |
| ---------- | ------------------------ | -------------------------------------- |
| Dify       | `http://localhost`       | docker-nginx 暴露的 80 端口            |
| 商品服务   | `http://127.0.0.1:8000`  | `fastapi_shop`，见同级目录 README      |

默认已内置一个可用的 Dify 应用 API Key，也可以在页面右上角 **设置 → 服务连接** 里改成自己的 Key，
配置会保存在浏览器 localStorage。

其它命令：

```bash
npm run build        # 产物输出到 dist/
npm run preview      # 预览构建产物（4173 端口）
```

### 走同源代理（可选）

两个后端都已放开 CORS，默认直连即可。若部署在 https 下或需要隐藏后端地址，
复制 `.env.example` 为 `.env`，再把页面「服务地址」改成 `/dify-api` 与 `/shop-api`：

```
VITE_DIFY_TARGET=http://localhost
VITE_SHOP_TARGET=http://127.0.0.1:8000
```

---

## 二、界面能力

**首屏**

- 品牌问候 + 能力标签 + 居中输入框（DeepSeek 风格的双态输入区）
- 按「手机 / 电脑 / 服饰」三类给出 12 条推荐问法，点击即发起真实对话
- 底部实时显示商品服务健康状态（含数据库状态）

**对话**

- 用户消息为品牌色气泡，助手消息为头像 + 内容流
- **思考过程**：折叠面板，展示 `接收问题 → 意图识别 → 需求理解 → 商品检索 → 导购策略 → 结果组装` 的
  实时节点进度与耗时；运行中显示「正在思考 · 已用时 x 秒」并自动展开，完成后收起为
  「已深度思考 · 用时 x 秒」
- 回复区自上而下的顺序为：**思考过程 → 商品卡片墙 → 导购建议**（导购建议紧贴输入框，
  方便直接点选继续追问）
- **商品卡片墙**：主图、TOP 角标、价格、品牌、销量、参数标签；支持网格/列表切换、
  综合/销量/价格排序、命中总数与价格区间概览、复制商品 JSON
- **导购话术卡**：展示追问话术，并把话术末尾的候选值解析成**可点击的快捷选项**
  （如「苹果 / 小米 / 华为 / VIVO / 三星 / OPPO」），点一下即发送，天然完成多轮收敛
- **商品详情弹窗**：按 id 回查 `/api/product/{id}`，展示主图、基础字段、全部结构化参数与描述；
  404 时降级为基础信息并给出提示
- 每条回复可复制原始返回、重新生成；请求失败给出可执行的排查建议并可一键重试
- 多轮上下文：自动携带 `conversation_id`，并把最近几轮问答整理成工作流的 `history` 输入

**精准检索面板**（顶栏漏斗图标，默认收起）

绕过 Dify 直接请求 `/api/aiList`，用可视化表单拼 `data`（`productName` + 白名单 `attrs`），
用于核对「导购每一轮给出的候选值是否都能查到商品」。内置 6 个场景预设。

**设置面板**

| 页签     | 内容                                                                                     |
| -------- | ---------------------------------------------------------------------------------------- |
| 服务连接 | Dify 地址 / API Key / user / 响应模式（流式·阻塞），内置「测试对话」自检；商品服务地址与健康检查 |
| 交互偏好 | 是否展示思考过程、是否默认展开精准检索面板；清空本地会话数据                               |
| 高级     | 工作流输入变量 `inputs` 的 JSON 编辑、接口备忘速查                                          |

其它：深浅色主题切换（跟随系统偏好）、会话重命名/删除/搜索、刷新后恢复会话与商品卡片。

**侧栏（历史对话）可展开 / 收起**

| 操作                       | 说明                                                             |
| -------------------------- | ---------------------------------------------------------------- |
| 顶栏最左侧的按钮           | 桌面端收起为 0 宽度（带 300ms 缓动），收起后顶栏补一个迷你品牌角标 |
| 侧栏标题右侧的折叠按钮     | 同上；移动端此位置换成关闭用的 `×`                                |
| `Ctrl/⌘ + B`               | 键盘切换侧栏                                                     |
| 顶栏 `+` 按钮              | 随时新建对话，不用先展开侧栏                                     |

桌面端的展开/收起会记进 `jdwjy.settings.v1`，刷新后保持；移动端（≤860px）改为固定抽屉，
默认收起，点遮罩 / `×` / `Esc` 关闭，选中会话或新建后自动收起。收起状态下侧栏会加 `inert`，
避免 Tab 键落到看不见的元素上。

**快捷键**

| 快捷键        | 动作                   |
| ------------- | ---------------------- |
| `Enter`       | 发送                   |
| `Shift+Enter` | 输入换行               |
| `Ctrl/⌘ + B`  | 展开 / 收起侧栏        |
| `Ctrl/⌘ + K`  | 新建对话               |
| `Ctrl/⌘ + ,`  | 打开 / 关闭设置        |
| `Esc`         | 关闭当前弹窗或移动端抽屉 |

---

## 三、目录结构

```
vue_front/
├── index.html
├── vite.config.js          # 别名 @ → src；/dify-api、/shop-api 可选代理
├── .env.example
└── src/
    ├── main.js
    ├── App.vue             # 应用外壳：顶栏 / 首屏与对话双态 / 弹窗编排
    ├── styles/global.css   # 设计系统（CSS 变量 + 深浅色主题 + 通用组件样式）
    ├── config/index.js     # 默认配置、节点名映射、属性白名单、推荐问法、检索预设
    ├── api/
    │   ├── dify.js         # chat-messages SSE 客户端（流式/阻塞、错误翻译、AbortController）
    │   └── shop.js         # aiList / product / health 客户端
    ├── utils/
    │   ├── answerParser.js # ★ 容错解析 Dify 返回（详见第四节）
    │   ├── markdown.js     # 轻量 Markdown 渲染（输出已转义）
    │   ├── format.js       # 金额/销量/时间格式化
    │   └── storage.js      # localStorage 安全读写
    ├── composables/
    │   ├── useSettings.js  # 配置持久化、主题、商品服务健康轮询
    │   ├── useChat.js      # 会话与消息、流式发送、节点进度、重新生成
    │   └── useToast.js     # 轻提示
    └── components/         # 14 个组件（图标、侧栏、首屏、消息、导购卡、商品卡、
                            # 商品墙、详情弹窗、思考过程、输入框、设置、检索面板…）
```

---

## 四、Dify 返回的解析（最容易踩坑的地方）

工作流最后是「模板转换 + 直接回复」，拼出来的文本形如：

```
{
    "productList":{"code":0,"msg":"ok","data":[…],"total":3242},
    "shoppingAdvice":你正在寻找手机，您是想买什么品牌的手机？
苹果，小米，华为，VIVO、三星、OPPO,
     "answer":None
}
```

这**不是合法 JSON**：

1. 变量为空时 Dify 渲染成 Python 字面量 `None`（不是 `null`）；
2. `shoppingAdvice` / `answer` 在模板里没加引号，正文中的逗号、冒号、引号、换行都会破坏 JSON；
3. 字段之间多出尾逗号。

因此 `src/utils/answerParser.js` 不用 `JSON.parse` 一把梭，而是：

1. 先按标准 JSON 解析（模板日后补上引号即可直接命中）；
2. 不成就**按字段名定位**，按出现顺序切成三段（值区间 = 本字段冒号之后 ~ 下一字段名之前），
   正文里出现 `}`、`,`、换行都不会错位；
3. `productList` 段用括号配平扫描出完整 JSON 值后解析；`None` 视为空；
4. `shoppingAdvice` / `answer` 段去掉两端空白、尾部多余逗号与模板最外侧的 `}`；
5. 最后从话术里抽取候选选项（仅当最后一行能切出 2~12 个短词时才认定为选项，
   避免把普通句子拆碎）。

另一个细节：Dify 的 `node_finished.elapsed_time` 单位是**秒**（浮点），不是毫秒。

---

## 五、请求与数据

**对话（流式）**

```
POST {difyBase}/v1/chat-messages
Authorization: Bearer {apiKey}
{ "inputs": { "history": "用户：…\n问京言：…" }, "query": "…",
  "response_mode": "streaming", "conversation_id": "…", "user": "web-xxxx" }
```

监听事件：`node_started` / `node_finished`（渲染思考过程）、`message`（正文）、
`message_end`（token 用量）、`workflow_finished`（总耗时）、`error`。

**商品检索**

```
POST {shopBase}/api/aiList        Content-Type: x-www-form-urlencoded
data={"productName":"手机","attrs":{"brand":"苹果","size":"5英寸-6英寸"}}

→ { "code": 0, "msg": "ok", "data": [...], "total": 3242 }
```

错误码：`1001` data 非合法 JSON、`1002` 数据库连接失败、`400` 参数错误、`404` 商品不存在。
前端对每个错误码都给了对应的排查提示。

---

## 六、本地数据

| localStorage key           | 内容                           |
| -------------------------- | ------------------------------ |
| `jdwjy.settings.v1`        | 服务地址、API Key、主题、偏好  |
| `jdwjy.conversations.v1`   | 会话与消息（最多保留 40 个会话）|
| `jdwjy.activeConversation.v1` | 当前会话 id                 |

不会上传到任何第三方服务器。可在「设置 → 交互偏好」里一键清空。
