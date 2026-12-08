"""商品查询服务层：解析 AI 提取参数 → 构建白名单查询 → 返回商品列表。

对应需求文档第四章「查询逻辑需求」。
"""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import Numeric, Select, cast, func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.product import Product
from app.schemas.common import ErrorCode
from app.utils.exceptions import DataParseException
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ------------------------------------------------------------------
# 属性白名单（需求文档 4.3）：只有白名单内的 key 才参与 JSON 匹配
# ------------------------------------------------------------------
ATTR_WHITELIST: frozenset[str] = frozenset(
    {
        "brand",
        "size",
        "refreshRate",
        "ram",
        "rom",
        "os",
        "wirelessCharge",
        "capacity",
        "energyEfficiency",
        "type",
        "width",
        "height",
        "depth",
        "color",
        "material",
        "season",
        "occasion",
        "style",
        "targetGroup",
        "origin",
        "specialFeatures",
        "isNew",
        "soleMaterial",
        "heelHeight",
        "processor",
        "batteryLife",
        "graphicsCard",
        "weight",
        "resolution",
        "stylusSupport",
        "purpose",
    }
)

# brand / price 走独立字段，不参与 JSON 匹配
RESERVED_KEYS: frozenset[str] = frozenset({"brand", "price"})

# 类目关键词 → 分类ID 列表：用于导购大模型输出的自然语言商品名召回
# 分类对照：1手机 2笔记本 3T恤 4鞋 5家电 6文具 7箱包 8食品 9平板电脑 10智能手表 11台式电脑 12衣服
CATEGORY_KEYWORDS: dict[str, list[int]] = {
    # ---- 电脑三大类：导购大模型会把「电脑」拆成 笔记本 / 台式 / 平板 ----
    "笔记本电脑": [2],
    "笔记本": [2],
    "台式电脑": [11],
    "台式机": [11],
    "平板电脑": [9],
    "平板": [9],
    "电脑": [2, 9, 11],
    "一体机": [11],
    # ---- 手机 ----
    "智能手机": [1],
    "手机": [1],
    # ---- 服饰：衣服 / T恤 ----
    "衣服": [12],
    "服装": [12],
    "上衣": [12],
    "外套": [12],
    "大衣": [12],
    "羽绒服": [12],
    "风衣": [12],
    "夹克": [12],
    "卫衣": [12],
    "毛衣": [12],
    "针织衫": [12],
    "衬衫": [12],
    "西服": [12],
    "西装": [12],
    "T恤": [3],
    "t恤": [3],
    "短袖": [3],
    "polo": [3],
    "POLO": [3],
    "背心": [3],
    # ---- 鞋 ----
    "运动鞋": [4],
    "跑鞋": [4],
    "板鞋": [4],
    "帆布鞋": [4],
    "皮鞋": [4],
    "鞋子": [4],
    "鞋": [4],
    # ---- 家电 ----
    "扫地机器人": [5],
    "家电": [5],
    "空调": [5],
    "冰箱": [5],
    "洗衣机": [5],
    "吸尘器": [5],
    "电饭煲": [5],
    "热水器": [5],
    "油烟机": [5],
    # ---- 文具 ----
    "文具": [6],
    "中性笔": [6],
    "笔记本子": [6],
    "马克笔": [6],
    # ---- 箱包 ----
    "拉杆箱": [7],
    "行李箱": [7],
    "双肩包": [7],
    "背包": [7],
    "箱包": [7],
    "手提包": [7],
    # ---- 食品 ----
    "食品": [8],
    "零食": [8],
    "坚果": [8],
    "牛奶": [8],
    # ---- 智能手表 ----
    "智能手表": [10],
    "手表": [10],
    "手环": [10],
}

# JSON 路径 key 安全校验（白名单之外再兜一层，防止路径注入）
_SAFE_KEY_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")

# 尺寸类属性：支持「5寸 / 5英寸 / 5英寸-6英寸」这类带单位的数值与区间匹配
# （导购大模型常把「英寸」写成「寸」，只靠 LIKE 会匹配不到）
NUMERIC_SIZE_KEYS: frozenset[str] = frozenset({"size"})
_SIZE_UNITS: tuple[str, ...] = ("英寸", "吋", "寸", "inch", "in", '"', "'", "＂")
# 单个尺寸的容差：查询「14英寸」可命中 13.5~14.5 英寸的商品
_SIZE_TOLERANCE = 0.5


# ==================================================================
# 参数解析
# ==================================================================
def parse_payload(raw: str | dict[str, Any] | None) -> dict[str, Any]:
    """解析 data 字段。

    支持三种形态：
    1. JSON 字符串：``'{"productName":"手机","attrs":{"ram":"6GB"}}'``
    2. dict（Dify 直接传对象）
    3. 空串 / None → 视为空查询

    返回统一结构 ``{"productName": str, "attrs": dict}``。
    非法 JSON 抛 ``DataParseException``（code=1001）。
    """
    if raw is None:
        return {"productName": "", "attrs": {}}

    if isinstance(raw, dict):
        payload = raw
    else:
        text = str(raw).strip()
        if not text:
            return {"productName": "", "attrs": {}}
        if len(text) > settings.MAX_INPUT_LENGTH:
            raise DataParseException(f"data 长度超过限制（{settings.MAX_INPUT_LENGTH}）")
        try:
            payload = json.loads(text)
        except (json.JSONDecodeError, ValueError) as exc:
            raise DataParseException(f"data 不是合法 JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise DataParseException("data 必须是 JSON 对象")

    product_name = payload.get("productName") or ""
    attrs = payload.get("attrs") or {}

    if not isinstance(attrs, dict):
        attrs = {}

    return {
        "productName": str(product_name).strip(),
        "attrs": attrs,
    }


def _to_float(text: str | None) -> float | None:
    if text is None:
        return None
    text = text.strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_price(raw: Any) -> tuple[float | None, float | None] | None:
    """解析价格条件，返回 ``(low, high)``；无法识别返回 None。

    支持：``"1999"``（上限）、``"3000-4500"``（区间）、``"4500-3000"``（自动交换）、
    ``"3000以上"``、``"4500以下"``、``"abc"``（忽略）。
    """
    if raw is None or isinstance(raw, bool):
        return None

    # 数字类型：视为价格上限
    if isinstance(raw, (int, float)):
        value = float(raw)
        return (None, value) if value > 0 else None

    text = str(raw).strip()
    if not text:
        return None

    # 归一化：全角符号、千分位、单位、波浪号
    for src, dst in (
        ("，", ","),
        ("～", "-"),
        ("~", "-"),
        ("－", "-"),
        ("—", "-"),
        ("–", "-"),
        ("至", "-"),
    ):
        text = text.replace(src, dst)
    for unit in ("元", "人民币", "¥", "￥", ",", " ", "RMB", "rmb"):
        text = text.replace(unit, "")

    # 「以上 / 以下」语义
    if "以上" in text:
        nums = _NUM_RE.findall(text)
        return (float(nums[0]), None) if nums else None
    if "以下" in text or "以内" in text:
        nums = _NUM_RE.findall(text)
        return (None, float(nums[0])) if nums else None

    if "-" in text:
        nums = _NUM_RE.findall(text)
        if not nums:
            return None
        if len(nums) == 1:
            # 「3000-」视为下限，「-4500」视为上限
            is_prefix = text.strip().startswith(nums[0])
            return (float(nums[0]), None) if is_prefix else (None, float(nums[0]))
        low, high = float(nums[0]), float(nums[1])
        if low > high:  # 区间倒置 → 自动交换
            low, high = high, low
        return (low, high)

    nums = _NUM_RE.findall(text)
    if not nums:
        return None
    if len(nums) >= 2:  # 形如 "3000 4500"
        low, high = float(nums[0]), float(nums[1])
        if low > high:
            low, high = high, low
        return (low, high)
    return (None, float(nums[0]))  # 单值 → 价格上限


def split_history(history: str | None) -> list[str]:
    """把 history 拆成关键词列表，仅用于日志/兜底。"""
    if not history:
        return []
    text = str(history).strip()
    if not text:
        return []
    parts = re.split(r"[,，;；、\s]+", text)
    return [p for p in (item.strip() for item in parts) if p]


# ==================================================================
# 查询构建
# ==================================================================
def match_category(text: str) -> tuple[list[int], str]:
    """从自然语言商品名中识别分类。

    返回 ``(分类ID列表, 未识别的剩余文本)``，
    例如 ``"小米手机"`` → ``([1], "小米")``、``"电脑"`` → ``([2, 9, 11], "")``。
    """
    if not text:
        return [], ""
    remaining = str(text)
    ids: list[int] = []
    for keyword in sorted(CATEGORY_KEYWORDS, key=len, reverse=True):
        if keyword in remaining:
            for category_id in CATEGORY_KEYWORDS[keyword]:
                if category_id not in ids:
                    ids.append(category_id)
            remaining = remaining.replace(keyword, "")
    return ids, remaining


def match_category_ids(text: str) -> list[int]:
    """从自然语言商品名中识别分类（如「笔记本电脑」→ 笔记本）。"""
    return match_category(text)[0]


def split_tokens(text: str | None) -> list[str]:
    """把商品名 / 关键词串拆成 token。"""
    if not text:
        return []
    parts = re.split(r"[,，;；、\s/|]+", str(text))
    return [p for p in (item.strip() for item in parts) if p]


def parse_dimension(raw: Any) -> tuple[float, float, bool] | None:
    """解析尺寸类取值。

    返回 ``(low, high, is_single)``：

    - ``"14英寸"`` / ``"5寸"`` → ``(14.0, 14.0, True)``（单值，带容差匹配）
    - ``"5英寸-6英寸"`` / ``"5-6英寸"`` → ``(5.0, 6.0, False)``（区间）
    - ``"L"`` / ``"XL"`` / ``"均码"`` → ``None``（无数字，退回 LIKE 匹配）
    """
    if raw is None or isinstance(raw, bool):
        return None
    text = str(raw).strip()
    if not text:
        return None
    for src, dst in (("，", ","), ("～", "-"), ("~", "-"), ("－", "-"), ("—", "-"), ("–", "-"), ("至", "-")):
        text = text.replace(src, dst)
    for unit in _SIZE_UNITS:
        text = text.replace(unit, "")
    nums = _NUM_RE.findall(text)
    if not nums:
        return None
    if len(nums) >= 2:
        low, high = float(nums[0]), float(nums[1])
        if low > high:
            low, high = high, low
        return low, high, False
    value = float(nums[0])
    return value, value, True


def _numeric_size_expr(key: str):
    """把 ``attrs.size`` 转成数值，用于尺寸的数值比较。

    MySQL 的 ``CAST('字符串' AS DECIMAL)`` 会取字符串的**前导数字**，
    因此 ``"6.7英寸"`` → ``6.70``、``"42"`` → ``42.00``；``"L"`` / ``"均码"`` → ``0``
    （查询尺寸不会用到 0，等价于不匹配）；``attrs`` 里没有该 key 时为 ``NULL``，同样不匹配。

    .. warning::
       不要写成「先用 ``REGEXP_REPLACE`` 清洗再 CAST」—— 实测 MySQL 8.4 对正则结果做
       DECIMAL 转换会**丢掉小数位**（``"5.5"`` → ``5.00``），导致区间过滤失效。
    """
    raw_expr = func.json_unquote(func.json_extract(Product.attrs, f"$.{key}"))
    return cast(raw_expr, Numeric(10, 2))


def build_conditions(data: dict[str, Any], *, relax_title: bool = False) -> list[Any]:
    """根据解析后的 data 构建 SQLAlchemy 过滤条件（AND 组合）。

    ``productName`` 处理规则（适配导购大模型多轮追问后拼出的商品名）：

    1. 命中分类关键词（如「笔记本电脑」「衣服」「电脑」）→
       ``title LIKE`` **OR** ``brand LIKE`` **OR** ``category_id IN (...)``
    2. 剩余文本（如「小米手机」里的「小米」）作为 token 追加 AND 召回
    3. ``relax_title=True`` 时对未命中分类的关键词也走 OR 召回（兜底）

    多个条件之间仍为 AND，单个条件内部才是 OR。
    """
    conditions: list[Any] = [Product.status == 1]

    product_name = (data.get("productName") or "").strip()
    attrs: dict[str, Any] = data.get("attrs") or {}

    # 1) 商品名 → 分类 / 品牌 / 标题
    if product_name:
        category_ids, leftover = match_category(product_name)
        if category_ids or relax_title:
            ors: list[Any] = [
                Product.title.like(f"%{product_name}%"),
                Product.brand.like(f"%{product_name}%"),
            ]
            if category_ids:
                ors.append(Product.category_id.in_(category_ids))
            conditions.append(or_(*ors))

            # 剩余文本（如「小米手机」的「小米」，或「电脑 笔记本电脑 联想 14英寸」的「联想 14英寸」）
            for token in split_tokens(leftover):
                conditions.append(
                    or_(
                        Product.title.like(f"%{token}%"),
                        Product.brand.like(f"%{token}%"),
                        Product.description.like(f"%{token}%"),
                    )
                )
        else:
            conditions.append(Product.title.like(f"%{product_name}%"))

    # 2) 品牌（独立字段）
    brand = attrs.get("brand")
    if brand is not None and str(brand).strip():
        conditions.append(Product.brand.like(f"%{str(brand).strip()}%"))

    # 3) 价格（独立字段）
    price_range = parse_price(attrs.get("price"))
    if price_range is not None:
        low, high = price_range
        if low is not None and high is not None:
            conditions.append(Product.price.between(low, high))
        elif low is not None:
            conditions.append(Product.price >= low)
        elif high is not None:
            conditions.append(Product.price <= high)

    # 4) 动态属性（白名单 + JSON 匹配）
    for key, value in attrs.items():
        if key in RESERVED_KEYS:
            continue
        if key not in ATTR_WHITELIST:
            logger.debug("忽略非白名单属性 key=%s", key)
            continue
        if not _SAFE_KEY_RE.match(str(key)):
            logger.debug("忽略非法属性 key=%s", key)
            continue
        if value is None:
            continue
        value_str = str(value).strip()
        if not value_str:
            continue

        expr = func.json_unquote(func.json_extract(Product.attrs, f"$.{key}"))

        # 尺寸类属性：先尝试按数值匹配（解决「5寸」vs「5.5英寸」等写法差异）
        if key in NUMERIC_SIZE_KEYS:
            dimension = parse_dimension(value_str)
            if dimension is not None:
                low, high, is_single = dimension
                if is_single:
                    low, high = low - _SIZE_TOLERANCE, high + _SIZE_TOLERANCE
                conditions.append(_numeric_size_expr(key).between(low, high))
                continue

        conditions.append(expr.like(f"%{value_str}%"))

    return conditions


def build_query(
    db: Session,
    data: dict[str, Any],
    *,
    page: int = 1,
    page_size: int | None = None,
    history: str | None = None,
) -> tuple[list[Product], int, bool]:
    """执行查询。

    返回 ``(商品列表, 命中总数, 是否为兜底热销)``。

    - 全部条件为空：返回热销商品（sales DESC，最多 QUERY_LIMIT 条）
    - 有条件：AND 组合，sales DESC 排序
    - 只查上架商品（status=1）
    - 严格匹配无结果且存在 productName 时，自动放宽为「标题 OR 品牌 OR 分类」再查一次
    """
    conditions = build_conditions(data)

    is_hot_fallback = len(conditions) == 1  # 仅 status=1

    product_name = (data.get("productName") or "").strip()

    # 可选兜底：data 为空时用 history 关键词做标题 OR 匹配
    if is_hot_fallback and settings.USE_HISTORY_FALLBACK:
        history_keywords = split_history(history)
        if history_keywords:
            ors: list[Any] = []
            for kw in history_keywords:
                ors.append(Product.title.like(f"%{kw}%"))
                ors.append(Product.brand.like(f"%{kw}%"))
            conditions = [Product.status == 1, or_(*ors)]

    limit = page_size or settings.QUERY_LIMIT
    limit = max(1, min(int(limit), settings.MAX_PAGE_SIZE))
    page = max(1, int(page))
    offset = (page - 1) * limit

    def _run(conds: list[Any]) -> tuple[list[Product], int]:
        count_stmt = select(func.count()).select_from(Product).where(*conds)
        hit_total = int(db.scalar(count_stmt) or 0)
        if hit_total == 0:
            return [], 0
        stmt: Select = (
            select(Product)
            .where(*conds)
            .order_by(Product.sales.desc(), Product.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(db.scalars(stmt).unique().all()), hit_total

    rows, total = _run(conditions)

    # 严格匹配无结果且带了 productName → 放宽召回（标题 OR 品牌 OR 分类）
    if total == 0 and product_name and not is_hot_fallback:
        relaxed = build_conditions(data, relax_title=True)
        rows, total = _run(relaxed)
        if total:
            logger.info("严格匹配无结果，已放宽召回 productName=%r 命中=%d", product_name, total)

    logger.info(
        "查询完成 productName=%r attrs=%s 命中=%d 返回=%d page=%d 兜底=%s",
        data.get("productName"),
        data.get("attrs"),
        total,
        len(rows),
        page,
        is_hot_fallback,
    )
    return rows, total, is_hot_fallback


def get_product_detail(db: Session, product_id: int) -> Product | None:
    """按主键查询商品详情。"""
    return db.get(Product, product_id)


def search_products(
    db: Session,
    raw_data: str | dict[str, Any] | None,
    *,
    query: str | None = None,
    history: str | None = None,
    page: int = 1,
    page_size: int | None = None,
) -> tuple[list[Product], int, dict[str, Any]]:
    """对外统一入口：解析 data → 查询。

    返回 ``(商品列表, 命中总数, 解析后的 data)``。
    ``query`` 仅用于日志，不影响查询条件（见需求文档 3.1.2）。
    """
    data = parse_payload(raw_data)
    logger.info("收到查询 query=%r history=%r data=%s", query, history, data)
    rows, total, _ = build_query(
        db, data, page=page, page_size=page_size, history=history
    )
    return rows, total, data


__all__ = [
    "ATTR_WHITELIST",
    "RESERVED_KEYS",
    "CATEGORY_KEYWORDS",
    "NUMERIC_SIZE_KEYS",
    "ErrorCode",
    "parse_payload",
    "parse_price",
    "parse_dimension",
    "split_history",
    "split_tokens",
    "match_category",
    "match_category_ids",
    "build_conditions",
    "build_query",
    "get_product_detail",
    "search_products",
]
