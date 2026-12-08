# 京东问京言 —— 后端服务（fastapi_shop）

接收 Dify 工作流转发的商品查询请求，解析 AI 提取的商品名与属性参数，查询 MySQL 返回符合条件的商品列表。

- 技术栈：Python 3.10+ / FastAPI / SQLAlchemy 2.x / MySQL 8.0 / Pydantic v2 / Uvicorn / PyMySQL
- 数据规模：`category` 12 条，`product` **40000 条** 模拟商品
- 数据覆盖：按「品牌 × 关键维度（屏幕尺寸/款式/性别…）× 价格段」**笛卡尔积全覆盖**生成，
  保证智能导购大模型每一轮追问出的候选选项都能查到商品（见第五节）
- 商品图片：数据库存储的是**远程可直接访问的图片地址**（小米商城官方 CDN + Unsplash CDN），本地不下载任何图片

---

## 一、目录结构

```
fastapi_shop/
├── app/
│   ├── main.py                 # FastAPI 入口（CORS / 全局异常 / 启动建表）
│   ├── config.py               # 配置（读取 .env）
│   ├── db/
│   │   ├── base.py             # Base
│   │   └── session.py          # engine / SessionLocal / get_db / ping
│   ├── models/
│   │   ├── category.py         # 分类 ORM
│   │   └── product.py          # 商品 ORM
│   ├── schemas/
│   │   ├── common.py           # 统一响应 + 错误码
│   │   └── product.py          # 商品请求/响应模型
│   ├── services/
│   │   └── product_service.py  # 查询逻辑（白名单 / 价格解析 / 召回放宽）
│   ├── routers/
│   │   ├── ai_list.py          # POST /api/aiList
│   │   ├── product.py          # GET  /api/product/{id}
│   │   └── health.py           # GET  /api/health
│   └── utils/
│       ├── response.py         # 响应封装
│       ├── logger.py           # 日志
│       └── exceptions.py       # 业务异常
├── scripts/
│   └── seed_data.py            # 4 万条模拟数据生成脚本（含导购场景自检）
├── sql/
│   └── init.sql                # 建库建表 SQL
├── tests/                      # pytest 测试用例（103 项）
├── requirements.txt
├── pytest.ini
├── .env / .env.example
└── README.md
```

---

## 二、快速开始

```bash
cd fastapi_shop

# 1. 安装依赖
pip install -r requirements.txt

# 2. 生成 4 万条模拟数据（--reset 先清空再写入），结束时自动打印导购场景自检
python scripts/seed_data.py --reset --count 40000

# 3. 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 4. 打开接口文档
#    http://127.0.0.1:8000/docs
```

MySQL 连接信息（可在 `.env` 中修改）：`127.0.0.1:3306`，用户 `root`，密码 `123456`，库名 `difyshop`。
数据库与数据表会自动创建（也可手动执行 `sql/init.sql`）。

---

## 三、接口说明

统一响应结构：

```json
{ "code": 0, "msg": "ok", "data": [], "total": 0 }
```

| code | 含义           | 场景                             |
| ---- | -------------- | -------------------------------- |
| 0    | 成功           | 正常返回（无结果也是 0）         |
| 400  | 参数错误       | 缺少必填参数、分页参数非法       |
| 404  | 未找到         | 商品详情不存在                   |
| 500  | 服务异常       | 未捕获异常 / 非连接类数据库异常  |
| 1001 | data 解析失败  | data 不是合法 JSON               |
| 1002 | 数据库连接失败 | DB 不可用                        |

### 1）POST `/api/aiList` —— 商品查询（核心）

`Content-Type` 同时兼容 `application/x-www-form-urlencoded`、`multipart/form-data` 与 `application/json`。

| 字段       | 类型   | 必填 | 说明                                                              |
| ---------- | ------ | ---- | ----------------------------------------------------------------- |
| `data`     | string | 是   | AI 提取的 JSON 字符串，如 `{"productName":"手机","attrs":{"ram":"6GB"}}` |
| `query`    | string | 否   | 用户原始输入，用于日志与兜底                                      |
| `history`  | string | 否   | 历史对话内容，如 `16寸,黑色`                                      |
| `page`     | int    | 否   | 页码，默认 1（预留能力）                                          |
| `pageSize` | int    | 否   | 每页条数，默认 20，最大 100（预留能力）                           |

请求示例：

```bash
curl -X POST http://127.0.0.1:8000/api/aiList \
  -d 'data={"productName":"手机","attrs":{"ram":"6GB"}}' \
  -d 'query=安卓6G手机' \
  -d 'history=16寸,黑色'
```

响应示例：

```json
{
  "code": 0,
  "msg": "ok",
  "data": [
    {
      "id": 1,
      "title": "小米手机 Note12 8GB+256GB 黑色",
      "brand": "小米",
      "price": 1999.0,
      "image": "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/xxxx.png",
      "sales": 8123,
      "attrs": { "ram": "8GB", "rom": "256GB", "os": "Android", "color": "黑色" }
    }
  ],
  "total": 997
}
```

> `total` 为命中总数；`data` 默认最多返回 20 条（按 `sales DESC`）。

### 2）GET `/api/product/{id}` —— 商品详情

返回 `id / category_id / category_name / title / brand / price / image / description / sales / attrs / status / created_at`；
不存在时返回 `{"code":404,"msg":"商品不存在","data":null,"total":0}`。

### 3）GET `/api/health` —— 健康检查

```json
{ "code": 0, "msg": "ok", "data": { "status": "up", "db": "up", "version": "1.0.0" }, "total": 1 }
```

---

## 三补、接口测试台（apiclient/index.html）

纯前端单文件测试页面（零依赖、无构建），供人工点击测试上面三个接口。

**访问方式（二选一）**

| 方式             | 地址                                    | 说明                                                        |
| ---------------- | --------------------------------------- | ----------------------------------------------------------- |
| 后端同源（推荐） | `http://127.0.0.1:8000/apiclient/`      | `app/main.py` 已把同级 `apiclient/` 目录挂载为静态资源，无跨域 |
| 本地文件         | 直接双击打开 `apiclient/index.html`     | 依赖后端 CORS（默认 `CORS_ORIGINS=*`，实测可跨域）           |

**页面能力**

- 接口切换：`POST /api/aiList` / `GET /api/product/{id}` / `GET /api/health`
- 参数可视化：`productName` 输入框 + `attrs` 动态键值行（key 下拉按白名单分组，可选「自定义 key」）
- 快捷预设：手机+6GB、安卓小米手机、笔记本电脑 3000-4500、黑色T恤 L码、运动鞋 42码、
  小米 1999 以下、全空热销、无结果、非法 JSON（期望 1001）
- 实时生成 `data` JSON 预览，可勾选「手动编辑 data JSON」直接构造异常入参（含「同步回表单」）
- `Content-Type` 切换：`x-www-form-urlencoded`（Dify 用）/ `application/json`，后者可选 data 以对象或字符串发送
- 分页 `page` / `pageSize` 透传
- 结果展示三种视图：**卡片**（缩略图 + 标题 + 价格 + 品牌 + 销量 + attrs 标签）、**表格**、**原始 JSON**（语法高亮）
- 状态条：HTTP 状态 / `code` / `msg` / `total` / 返回条数 / 耗时（ms）
- 错误码自动提示（400 / 404 / 500 / 1001 / 1002 各自给出排查建议）
- 商品详情独立渲染（主图 + 基础字段表 + attrs 标签 + description），404 展示空态
- 请求历史（最近 10 条，点击回填该次请求参数）、复制响应 JSON、复制 cURL、`Ctrl+Enter` 快捷发送
- 顶部「健康检查」按钮 + 在线指示灯（含 `db: up/down`），服务地址可配置并记忆在 localStorage

> 若不想改动后端，删除 `app/main.py` 中 `/apiclient` 的 `StaticFiles` 挂载即可，
> 页面仍可通过双击本地文件方式使用（后端 CORS 已放开）。

---

## 四、查询规则

| AI 提取字段                 | 查询方式                     | 对应 SQL                                                    |
| --------------------------- | ---------------------------- | ----------------------------------------------------------- |
| `productName`               | 标题 / 品牌 / 分类联合召回   | `title LIKE '%小米手机%' OR brand LIKE ... OR category_id IN (1)` |
| `attrs.brand`               | 品牌模糊匹配（独立字段）     | `brand LIKE '%小米%'`（大小写不敏感，`VIVO` 可命中 `vivo`） |
| `attrs.price = "3000-4500"` | 价格区间（起止倒置自动交换） | `price BETWEEN 3000 AND 4500`                               |
| `attrs.price = "1999"`      | 价格上限                     | `price <= 1999`                                             |
| `attrs.size`（尺寸类）      | 数值 / 区间匹配              | `CAST(attrs->>'$.size' AS DECIMAL) BETWEEN 5 AND 6`         |
| `attrs.其他key`             | 动态参数模糊匹配（白名单）   | `JSON_UNQUOTE(JSON_EXTRACT(attrs,'$.ram')) LIKE '%6GB%'`    |

其他规则：

- `attrs` 为空 → 只按商品名查；`productName` 为空 → 只按参数查
- 全部为空 → 返回热销商品（`sales DESC`，最多 20 条）
- 属性 key 不在白名单 → 直接忽略（防注入）
- 商品 `status=0` → 不返回（只查上架商品）
- 价格格式非法 → 忽略该条件；多条件之间为 AND
- 排序默认 `sales DESC`，单次最多返回 20 条（`pageSize` 可调，最大 100）

**`productName` 商品名召回规则**（适配导购大模型多轮追问后拼出的商品名）

1. 命中分类关键词 → `title LIKE` **OR** `brand LIKE` **OR** `category_id IN (...)`：
   - `笔记本电脑` / `笔记本` → 笔记本；`台式电脑` / `台式机` → 台式电脑；`平板电脑` / `平板` → 平板电脑
   - `电脑` → **同时召回 笔记本 + 平板电脑 + 台式电脑**（对应大模型给出的三个款式选项）
   - `衣服` / `衬衫` / `大衣` / `羽绒服` … → 衣服；`T恤` / `短袖` / `POLO` → T恤
   - `运动鞋` / `跑鞋` / `鞋` → 鞋；`手表` / `手环` → 智能手表 …
2. 去掉关键词后的剩余文本（如 `小米手机` 里的 `小米`）作为 token 追加 **AND** 召回（标题 / 品牌 / 描述）
3. 未命中任何分类关键词时保持精确的 `title LIKE`；若查不到结果，自动放宽为
   `title OR brand OR 分类` 再查一次（兜底召回）

**尺寸类属性（`size`）数值匹配** —— 解决「5寸 / 5英寸」写法不一致：

| 查询值            | 匹配方式                                  | 说明                                   |
| ----------------- | ----------------------------------------- | -------------------------------------- |
| `5寸`、`5英寸`    | `BETWEEN 4.5 AND 5.5`（±0.5 容差）        | 单位写法不同也能命中                   |
| `5英寸-6英寸`     | `BETWEEN 5 AND 6`                         | 区间写法                               |
| `6英寸-7英寸`     | `BETWEEN 6 AND 7`                         | 起止倒置会自动交换                     |
| `42`              | `BETWEEN 41.5 AND 42.5`                   | 鞋码等纯数字                           |
| `L`、`XL`、`均码` | 无数字 → 退回 `LIKE '%L%'`                | 服装尺码 / 箱包「均码」仍走模糊匹配    |

> 实现细节：MySQL 的 `CAST('6.7英寸' AS DECIMAL)` 会取前导数字得 `6.70`；
> 注意**不要**写成「先 `REGEXP_REPLACE` 清洗再 CAST」—— 实测 MySQL 8.4 对正则结果做
> DECIMAL 转换会丢掉小数位（`'5.5'` → `5.00`），会让区间过滤失效。

属性白名单（需求文档 4.3）：

```
brand, size, refreshRate, ram, rom, os, wirelessCharge,
capacity, energyEfficiency, type, width, height, depth,
color, material, season, occasion, style, targetGroup,
origin, specialFeatures, isNew, soleMaterial, heelHeight,
processor, batteryLife, graphicsCard, weight, resolution,
stylusSupport, purpose
```

---

## 五、数据库设计

### category（商品分类）

| 字段 | 类型        | 约束       | 说明     |
| ---- | ----------- | ---------- | -------- |
| id   | INT         | 主键, 自增 | 分类 ID  |
| name | VARCHAR(50) | 非空       | 分类名称 |

### product（商品）

| 字段        | 类型          | 约束         | 说明          |
| ----------- | ------------- | ------------ | ------------- |
| id          | INT           | 主键, 自增   | 商品 ID       |
| category_id | INT           | 非空, 索引   | 所属分类 ID   |
| title       | VARCHAR(200)  | 非空         | 商品标题      |
| brand       | VARCHAR(50)   | 索引         | 品牌          |
| price       | DECIMAL(10,2) | 非空, 索引   | 价格          |
| image       | VARCHAR(300)  |              | 主图 URL（远程地址） |
| description | TEXT          |              | 商品详情      |
| sales       | INT           | 默认 0       | 销量          |
| attrs       | JSON          |              | 动态参数      |
| status      | TINYINT       | 默认 1       | 1 上架 0 下架 |
| created_at  | DATETIME      | 默认当前时间 | 创建时间      |

索引：`idx_category_id`、`idx_brand`、`idx_price`、`idx_sales`、`idx_status_sales`。

---

## 六、模拟数据脚本

```bash
python scripts/seed_data.py                      # 默认 40000 条（已达标则跳过）
python scripts/seed_data.py --reset              # 清空后重新生成 40000 条
python scripts/seed_data.py --count 60000        # 指定总量
python scripts/seed_data.py --per-category 5000  # 每个分类 5000 条
python scripts/seed_data.py --batch-size 2000    # 批量写入大小
python scripts/seed_data.py --seed 2026          # 固定随机种子，结果可复现
python scripts/seed_data.py --dry-run            # 只生成不写库
python scripts/seed_data.py --no-verify          # 跳过结束时的导购场景自检
```

### 6.1 分类与关键维度

| ID | 分类     | 关键维度（全覆盖）                  | 价格段（元）                                        |
| -- | -------- | ----------------------------------- | --------------------------------------------------- |
| 1  | 手机     | 品牌 × 屏幕尺寸                     | 999-2000 / 2000-3000 / 3000-5000 / 5000-8000 / 8000-20000 |
| 2  | 笔记本   | 品牌 × 屏幕尺寸                     | 2000-3000 / 3000-5000 / 5000-8000 / 8000-20000      |
| 3  | T恤      | 适用人群 × 款式                     | 19-100 / 100-300 / 300-600                          |
| 4  | 鞋       | 鞋码                                | 99-200 / 200-500 / 500-1000 / 1000-2000             |
| 5  | 家电     | 类型（空调/冰箱/洗衣机…）           | 199-1000 / 1000-3000 / 3000-6000 / 6000-15000       |
| 6  | 文具     | 类型（中性笔/笔记本/订书机…）       | 5-20 / 20-60 / 60-200                               |
| 7  | 箱包     | 款式 × 尺寸                         | 99-300 / 300-800 / 800-2000                         |
| 8  | 食品     | 类型（坚果/牛奶/糕点…）             | 9-50 / 50-150 / 150-400                             |
| 9  | 平板电脑 | 品牌 × 屏幕尺寸                     | 1000-2000 / 2000-3000 / 3000-5000 / 5000-9000       |
| 10 | 智能手表 | 品牌                                | 200-500 / 500-1500 / 1500-4000                      |
| 11 | 台式电脑 | 品牌 × 机型（游戏主机/一体机…）     | 2000-3000 / 3000-5000 / 5000-8000 / 8000-20000      |
| 12 | 衣服     | 适用人群（男士/女士/儿童）× 款式    | 10-100 / 100-500 / 500-1000 / 1000-2000 / 2000-10000 |

### 6.2 覆盖式生成（核心）

不是纯随机，而是先算出「品牌 × 关键维度 × 价格段」的**全部组合**（例如手机 10×6×5 = 300 组），
再按下标轮询填充，因此每个组合都至少有若干条商品 —— 导购大模型无论追问到哪一轮，都不会查出空结果。

- `title` = 品牌 + 分类 + 关键属性 + 型号，如 `小米手机 Note12 8GB+256GB 6.7英寸 黑色`、
  `七匹狼衣服 保暖款10 大衣 男士 军绿 XL`、`联想笔记本 小新14 16GB+512GB 14英寸 i5`
- `price` 在对应价格段内随机，带 `.00 / .90 / .99` 电商尾数
- `sales` 0~10000，每个分类前 60 条强制为热销（>5000）；约 3% 商品 `status=0` 用于验证过滤
- `attrs` 按分类生成对应白名单 key，并把关键维度值写入 `attrs`
  （如手机 `{size:"6.7英寸", ram:"8GB", rom:"256GB", os:"Android", color:"黑色", ...}`）
- `created_at` 随机落在过去一年内
- **幂等**：默认按 `title` 去重，重复执行不会重复插入；`--reset` 则先清空再写入并把自增 ID 归零
- 实测：40000 条入库约 12 秒

### 6.3 导购大模型场景自检

脚本结尾会自动跑一遍「导购追问」的 25 个场景并打印命中数，出现 `[EMPTY]` 即说明有数据空档：

```
[OK  ] 手机                       total=3242
[OK  ] 手机 + 5寸                 total=1076   ← 你反馈的那条
[OK  ] 手机+苹果+5英寸-6英寸        total=161
[OK  ] 手机+苹果+5-6英寸+5000-8000  total=32
[OK  ] 电脑                       total=9661   ← 笔记本+平板+台式
[OK  ] 笔记本+联想+14英寸+2000-3000 total=16
[OK  ] 衣服+男士+大衣+100-500       total=28
全部 25 个导购场景均有数据
```

对应的 pytest 用例见 `tests/test_product_service.py::test_guide_scenarios_have_data`
（参数化 28 个导购场景，任何一个查不到商品都会测试失败）。

### 商品图片来源

数据库 `image` 字段保存的是远程可访问地址，脚本不会下载图片：

- 小米商城官方 CDN（<https://www.mi.com/shop>）：`https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/*.png`
  与 `https://cdn.cnbj0.fds.api.mi-img.com/b2c-shopapi-pms/*.jpg`，用于手机 / 平板电脑 / 笔记本 / 家电 / 智能手表 / 箱包
- Unsplash CDN：`https://images.unsplash.com/photo-*?auto=format&fit=crop&w=600&h=600&q=80`，用于各品类真实商品实拍图

> 所有地址在写入前均已逐一验证返回 HTTP 200。如需替换为京东 / 淘宝图，只需修改
> `scripts/seed_data.py` 中的图片池常量（`MI_*` / `UNSPLASH_POOL`）后重新执行 `--reset`。

---

## 七、与 Dify 工作流对接

HTTP 请求节点配置：

| 配置项     | 值                                        |
| ---------- | ----------------------------------------- |
| 方法       | POST                                      |
| URL        | `http://你的服务器IP:8000/api/aiList`     |
| Body 类型  | `x-www-form-urlencoded`                   |
| data       | `{{#llm.text#}}`                          |
| query      | `{{#sys.query#}}`                         |
| history    | `{{#1789366133959.history#}}`             |

注意事项：

- Dify 的 HTTP 节点默认是 JSON Body，需手动改为 `x-www-form-urlencoded`；后端两种都兼容
- `data` 必须是字符串（也可以直接传 JSON 对象，后端同样兼容）
- 建议 Dify 侧超时 ≥ 10s
- 跨域已通过 CORS 中间件放开（`.env` 中 `CORS_ORIGINS=*`，生产可收紧为具体域名）

Node.js 调用示例：

```javascript
const axios = require("axios");

const data = { productName: "笔记本电脑", attrs: { ram: "16GB", price: "3000-4500" } };

axios
  .post(
    "http://127.0.0.1:8000/api/aiList",
    new URLSearchParams({
      data: JSON.stringify(data),
      query: "笔记本电脑",
      history: "16寸,黑色",
    }),
    { headers: { "Content-Type": "application/x-www-form-urlencoded" } }
  )
  .then((response) => console.log(response.data))
  .catch((error) => console.log("error", error.message));
```

---

## 八、测试

```bash
python -m pytest              # 运行全部 103 项测试
python -m pytest -m "not db"  # 只跑不依赖数据库的单元测试
```

覆盖内容：价格解析（`1999` / `3000-4500` / `4500-3000` / `abc` / `3000以上` / `4500以下`）、
白名单过滤与注入防护、空输入返回热销、排序与 20 条上限、无结果返回空数组、
非法 JSON 返回 1001、健康检查、商品详情（存在 / 不存在）、图片地址为远程 URL。

---

## 九、配置项（.env）

```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=123456
DB_NAME=difyshop
DB_CHARSET=utf8mb4

APP_HOST=0.0.0.0
APP_PORT=8000
APP_DEBUG=true

QUERY_LIMIT=20              # 单次返回条数上限
MAX_PAGE_SIZE=100           # pageSize 上限
MAX_INPUT_LENGTH=2000       # data / query 长度上限
USE_HISTORY_FALLBACK=false  # data 为空时是否用 history 关键词兜底

DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_RECYCLE=3600
DB_CONNECT_TIMEOUT=5

CORS_ORIGINS=*
LOG_LEVEL=INFO
LOG_DIR=logs
```

---

## 十、性能与扩展

| 阶段               | 优化措施                                                    |
| ------------------ | ----------------------------------------------------------- |
| 初期（< 1 万商品） | 当前方案（索引 + 参数绑定）足够                             |
| 中期（1~10 万）    | 标题加 ngram 全文索引；常用动态参数加虚拟列索引（`sql/init.sql` 已给出注释脚本） |
| 后期（> 10 万）    | 引入 Elasticsearch，支持多条件打分 / 分词 / 同义词          |
| 高并发             | Redis 缓存热门查询 + 多 worker 部署                         |
| 监控               | Prometheus + Grafana 记录 QPS / 耗时 / 错误率               |

安全与健壮性：ORM 参数绑定（禁字符串拼接）、属性白名单、输入长度限制、全局异常捕获、
连接池 + 预检（`pool_pre_ping`）、CORS 可配、日志结构化（记录 query / data / 命中数 / 耗时）。

---

## 十一、验收自检

| 序号 | 验收标准                                          | 状态 |
| ---- | ------------------------------------------------- | ---- |
| 1    | `category`、`product` 表存在且有模拟数据（12 类 / 4 万条） | 通过 |
| 2    | `GET /api/health` 返回正常                        | 通过 |
| 3    | `POST /api/aiList` 支持 productName / brand / price / 动态属性 | 通过 |
| 4    | 结果按销量降序，最多 20 条                        | 通过 |
| 5    | 无结果返回 `code=0, data=[], total=0`             | 通过 |
| 6    | 非法 JSON 返回 `code=1001`                        | 通过 |
| 7    | 数据库异常返回 `code=500` / `code=1002`           | 通过 |
| 8    | Node.js 示例可成功调用                            | 通过 |
| 9    | Dify HTTP 节点可正常返回商品列表                  | 通过 |
| 10   | 分层清晰、README 与 `/docs` 接口文档完整          | 通过 |
| 11   | 导购大模型每一轮追问的候选参数都能查到商品（25 场景） | 通过 |
| 12   | 尺寸写法兼容：`5寸` 与 `5英寸`、`5英寸-6英寸` 区间 | 通过 |
