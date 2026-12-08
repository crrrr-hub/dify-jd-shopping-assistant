# 京东问京言 · Dify 智能导购助手

基于 **Dify（Agent + RAG + Chatflow）+ FastAPI + Vue 3** 的电商导购问答系统。用户用自然语言提问商品问题，Dify 工作流完成意图识别、知识库检索与工具调用，后端负责鉴权、历史会话与商品数据查询，前端提供对话界面。

## 技术栈

- **Dify**：Chatflow 编排、知识库 RAG、Agent 工具调用（`dify京东问京言V2.yml` 可直接导入 Dify）
- **后端**：FastAPI + SQLAlchemy + MySQL
- **前端**：Vue 3 + Vite，Dify 嵌入式聊天组件 + 自定义商品页
- **数据**：`difyshop.sql`（MySQL 建表与样例数据）

## 目录结构

```
.
├── dify京东问京言V2.yml        # Dify 应用 DSL，导入后即可使用
├── difyshop.sql               # 数据库脚本
├── 京东问京言 —— 后端需求设计文档 .md
├── fastapi问京言模糊提示词.md  # 意图识别提示词
├── fastapi_shop/              # 后端服务
│   ├── .env.example
│   └── app/                   # 路由、模型、服务层
├── vue_front/                 # 前端
│   └── .env.example
└── apiclient_python/          # Dify API 调用示例
└── apiclient_html以及nodejs文件/  # 网页版嵌入示例
```

## 快速开始

1. 在 Dify 中导入 `dify京东问京言V2.yml`，发布应用并取得 API Key。
2. 导入数据库：`mysql -uroot -p < difyshop.sql`
3. 启动后端：

```bash
cd fastapi_shop
cp .env.example .env     # 填写数据库与 Dify 配置
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

4. 启动前端：

```bash
cd vue_front
cp .env.example .env     # 填写 DIFY_API_KEY 与后端地址
npm install
npm run dev
```

## 说明

`.env` 内含真实的 Dify API Key 与数据库口令，已排除在版本库外。
