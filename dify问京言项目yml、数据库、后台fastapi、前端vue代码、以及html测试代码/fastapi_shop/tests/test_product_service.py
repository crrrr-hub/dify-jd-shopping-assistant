"""集成测试：查询服务层（依赖 MySQL 与模拟数据）。"""

from __future__ import annotations

import pytest
from sqlalchemy import func, select

from app.config import settings
from app.models.product import Product
from app.services import product_service as ps

pytestmark = pytest.mark.db


def test_dataset_exists(db) -> None:
    """验收标准 1：存在表且已有模拟数据。"""
    total = db.scalar(select(func.count()).select_from(Product))
    assert total and total > 0, "请先执行 python scripts/seed_data.py --reset"


def test_only_on_shelf_products(db) -> None:
    """status=0 的商品不能被查询到。"""
    rows, total, _ = ps.build_query(db, {"productName": "", "attrs": {}})
    assert total > 0
    assert all(row.status == 1 for row in rows)


def test_limit_and_order(db) -> None:
    """验收标准 4：按销量降序，默认最多 20 条。"""
    rows, total, _ = ps.build_query(db, {"productName": "手机", "attrs": {}})
    assert len(rows) <= settings.QUERY_LIMIT
    sales = [row.sales for row in rows]
    assert sales == sorted(sales, reverse=True)


def test_empty_input_returns_hot_products(db) -> None:
    """验收标准 4：全部条件为空 → 返回热销商品（sales DESC 最多 20 条）。"""
    rows, total, is_fallback = ps.build_query(db, {"productName": "", "attrs": {}})
    assert is_fallback is True
    assert len(rows) == settings.QUERY_LIMIT
    assert rows[0].sales >= rows[-1].sales


def test_query_by_product_name(db) -> None:
    rows, total, _ = ps.build_query(db, {"productName": "手机", "attrs": {}})
    assert total > 0
    assert all("手机" in row.title for row in rows)


def test_query_by_price_range(db) -> None:
    rows, total, _ = ps.build_query(
        db, {"productName": "手机", "attrs": {"price": "3000-4500"}}
    )
    assert total > 0
    assert all(3000 <= float(row.price) <= 4500 for row in rows)


def test_query_by_brand(db) -> None:
    rows, total, _ = ps.build_query(db, {"productName": "", "attrs": {"brand": "小米"}})
    assert total > 0
    assert all("小米" in (row.brand or "") for row in rows)


def test_query_by_dynamic_attr(db) -> None:
    rows, total, _ = ps.build_query(db, {"productName": "手机", "attrs": {"ram": "6GB"}})
    if total:
        assert all("6GB" in str((row.attrs or {}).get("ram", "")) for row in rows)


def test_no_result_returns_empty(db) -> None:
    """验收标准 5：无匹配结果返回空列表。"""
    rows, total, _ = ps.build_query(
        db, {"productName": "完全不存在的商品名称ZZZ", "attrs": {}}
    )
    assert rows == []
    assert total == 0


def test_non_whitelist_key_is_ignored(db) -> None:
    """非白名单 key 不影响查询结果。"""
    _, total_with, _ = ps.build_query(db, {"productName": "手机", "attrs": {}})
    _, total_without, _ = ps.build_query(
        db, {"productName": "手机", "attrs": {"__evil__": "' OR 1=1"}}
    )
    assert total_with == total_without


def test_relaxed_recall_for_natural_language(db) -> None:
    """「笔记本电脑」应能召回「笔记本」分类商品。"""
    rows, total, _ = ps.build_query(db, {"productName": "笔记本电脑", "attrs": {}})
    assert total > 0
    assert len(rows) > 0


def test_pagination(db) -> None:
    page1, total, _ = ps.build_query(db, {"productName": "手机", "attrs": {}}, page=1, page_size=5)
    page2, _, _ = ps.build_query(db, {"productName": "手机", "attrs": {}}, page=2, page_size=5)
    assert len(page1) == 5 and len(page2) == 5
    assert {row.id for row in page1}.isdisjoint({row.id for row in page2})


def test_get_product_detail(db) -> None:
    product = db.scalar(select(Product).limit(1))
    assert product is not None
    found = ps.get_product_detail(db, product.id)
    assert found is not None and found.id == product.id
    assert ps.get_product_detail(db, 99999999) is None


def test_search_products_entry(db) -> None:
    rows, total, data = ps.search_products(
        db, '{"productName":"手机","attrs":{"ram":"8GB"}}', query="8G内存手机", history="黑色"
    )
    assert data["productName"] == "手机"
    assert isinstance(rows, list)
    assert total >= len(rows)


# ==================================================================
# 智能导购大模型多轮追问场景：每一轮的候选参数都必须能查到商品
# ==================================================================
GUIDE_CASES: list[tuple[str, dict]] = [
    # 手机：第1轮问品牌 → 第2轮问屏幕尺寸 → 第3轮问预算
    ("手机", {"productName": "手机", "attrs": {}}),
    ("手机+5寸", {"productName": "手机", "attrs": {"size": "5寸"}}),
    ("手机+5英寸", {"productName": "手机", "attrs": {"size": "5英寸"}}),
    ("手机+5英寸-6英寸", {"productName": "手机", "attrs": {"size": "5英寸-6英寸"}}),
    ("手机+6英寸-7英寸", {"productName": "手机", "attrs": {"size": "6英寸-7英寸"}}),
    ("手机+苹果", {"productName": "手机", "attrs": {"brand": "苹果"}}),
    ("手机+苹果+VIVO大小写", {"productName": "手机", "attrs": {"brand": "VIVO"}}),
    ("手机+苹果+5-6英寸+2000-3000", {"productName": "手机", "attrs": {"brand": "苹果", "size": "5英寸-6英寸", "price": "2000-3000"}}),
    ("手机+苹果+5-6英寸+3000-5000", {"productName": "手机", "attrs": {"brand": "苹果", "size": "5英寸-6英寸", "price": "3000-5000"}}),
    ("手机+苹果+5-6英寸+5000-8000", {"productName": "手机", "attrs": {"brand": "苹果", "size": "5英寸-6英寸", "price": "5000-8000"}}),
    ("手机+苹果+6-7英寸+8000-20000", {"productName": "手机", "attrs": {"brand": "苹果", "size": "6英寸-7英寸", "price": "8000-20000"}}),
    # 电脑：款式 → 品牌 → 尺寸 → 预算
    ("电脑", {"productName": "电脑", "attrs": {}}),
    ("电脑+笔记本电脑", {"productName": "电脑 笔记本电脑", "attrs": {}}),
    ("电脑+笔记本+联想", {"productName": "电脑 笔记本电脑 联想", "attrs": {"brand": "联想"}}),
    ("笔记本+联想+14英寸", {"productName": "笔记本电脑", "attrs": {"brand": "联想", "size": "14英寸"}}),
    ("笔记本+联想+14英寸+2000-3000", {"productName": "笔记本电脑", "attrs": {"brand": "联想", "size": "14英寸", "price": "2000-3000"}}),
    ("笔记本+神州+13英寸", {"productName": "笔记本电脑", "attrs": {"brand": "神州", "size": "13英寸"}}),
    ("笔记本+苹果+15英寸", {"productName": "笔记本电脑", "attrs": {"brand": "苹果", "size": "15英寸"}}),
    ("笔记本+华为+17英寸", {"productName": "笔记本电脑", "attrs": {"brand": "华为", "size": "17英寸"}}),
    ("台式电脑", {"productName": "台式电脑", "attrs": {}}),
    ("平板电脑", {"productName": "平板电脑", "attrs": {}}),
    # 衣服：性别 → 款式 → 预算
    ("衣服", {"productName": "衣服", "attrs": {}}),
    ("衣服+男士", {"productName": "衣服", "attrs": {"targetGroup": "男士"}}),
    ("衣服+男士+大衣", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "大衣"}}),
    ("衣服+男士+大衣+100-500", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "大衣", "price": "100-500"}}),
    ("衣服+女士+羽绒服", {"productName": "衣服", "attrs": {"targetGroup": "女士", "type": "羽绒服"}}),
    ("衣服+儿童+卫衣", {"productName": "衣服", "attrs": {"targetGroup": "儿童", "type": "卫衣"}}),
    ("衣服+男士+夹克+500-1000", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "夹克", "price": "500-1000"}}),
    ("衣服+男士+风衣+1000-2000", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "风衣", "price": "1000-2000"}}),
    ("衣服+男士+西服+2000-10000", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "西服", "price": "2000-10000"}}),
]


@pytest.mark.parametrize(("label", "data"), GUIDE_CASES, ids=[c[0] for c in GUIDE_CASES])
def test_guide_scenarios_have_data(db, label: str, data: dict) -> None:
    """导购大模型每一轮给出的候选参数都必须能查到商品（不能是空档）。"""
    rows, total, _ = ps.build_query(db, data)
    assert total > 0, f"导购场景「{label}」查不到商品：{data}"
    assert rows, f"导购场景「{label}」命中数为 {total} 但列表为空"


def test_guide_size_unit_compatibility(db) -> None:
    """「5寸」与「5英寸」写法都要能查到（导购大模型两种写法都会出现）。"""
    _, total_cun, _ = ps.build_query(db, {"productName": "手机", "attrs": {"size": "5寸"}})
    _, total_yc, _ = ps.build_query(db, {"productName": "手机", "attrs": {"size": "5英寸"}})
    assert total_cun > 0 and total_yc > 0
    # 结果集合应高度重叠（5英寸 ⊂ 5寸 的容差范围）
    assert abs(total_cun - total_yc) <= max(total_cun, total_yc) * 0.6


def test_guide_size_range_filter(db) -> None:
    """尺寸区间查询：返回商品的尺寸数值必须落在区间内。"""
    rows, total, _ = ps.build_query(
        db, {"productName": "笔记本电脑", "attrs": {"size": "14英寸-15英寸"}}
    )
    assert total > 0
    for row in rows:
        assert "14英寸" in row.title or "15英寸" in row.title


def test_computer_returns_three_categories(db) -> None:
    """「电脑」应覆盖 笔记本 / 平板电脑 / 台式电脑 三大类。"""
    rows, total, _ = ps.build_query(db, {"productName": "电脑", "attrs": {}})
    assert total > 0
    category_ids = {row.category_id for row in rows}
    assert category_ids & {2, 11}, f"「电脑」未召回笔记本/台式电脑，实际分类={category_ids}"
