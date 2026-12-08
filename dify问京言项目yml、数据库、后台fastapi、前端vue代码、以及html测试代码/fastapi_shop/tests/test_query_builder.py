"""单元测试：参数解析 / 价格解析 / 白名单过滤（不依赖数据库）。"""

from __future__ import annotations

import pytest

from app.schemas.common import ErrorCode
from app.services.product_service import (
    ATTR_WHITELIST,
    build_conditions,
    match_category,
    match_category_ids,
    parse_dimension,
    parse_payload,
    parse_price,
    split_history,
    split_tokens,
)
from app.utils.exceptions import DataParseException


class TestParsePrice:
    """需求文档 12.1：价格解析用例。"""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("1999", (None, 1999.0)),
            ("3000-4500", (3000.0, 4500.0)),
            ("4500-3000", (3000.0, 4500.0)),  # 起止倒置自动交换
            ("abc", None),  # 非法格式忽略
            ("", None),
            (None, None),
            ("1999元", (None, 1999.0)),
            ("3000以上", (3000.0, None)),
            ("4500以下", (None, 4500.0)),
        ],
    )
    def test_parse(self, raw, expected) -> None:
        assert parse_price(raw) == expected

    def test_numeric_input(self) -> None:
        assert parse_price(1999) == (None, 1999.0)
        assert parse_price(0) is None
        assert parse_price(True) is None


class TestParsePayload:
    def test_valid_json(self) -> None:
        data = parse_payload('{"productName":"手机","attrs":{"ram":"6GB"}}')
        assert data["productName"] == "手机"
        assert data["attrs"] == {"ram": "6GB"}

    def test_empty(self) -> None:
        assert parse_payload(None) == {"productName": "", "attrs": {}}
        assert parse_payload("") == {"productName": "", "attrs": {}}

    def test_dict_input(self) -> None:
        data = parse_payload({"productName": "手机", "attrs": None})
        assert data == {"productName": "手机", "attrs": {}}

    def test_invalid_json(self) -> None:
        with pytest.raises(DataParseException) as exc:
            parse_payload("{不是 JSON}")
        assert exc.value.code == ErrorCode.DATA_PARSE_ERROR

    def test_not_object(self) -> None:
        with pytest.raises(DataParseException):
            parse_payload("[1, 2, 3]")


class TestBuildConditions:
    def test_empty_returns_only_status(self) -> None:
        conditions = build_conditions({"productName": "", "attrs": {}})
        assert len(conditions) == 1  # 仅 status = 1

    def test_whitelist_filter(self) -> None:
        """非白名单 key 必须被忽略。"""
        conditions = build_conditions({"attrs": {"ram": "6GB", "hacker": "1' or '1'='1"}})
        assert len(conditions) == 2  # status + ram

    def test_reserved_keys_not_json(self) -> None:
        """brand / price 走独立字段，不参与 JSON 匹配。"""
        conditions = build_conditions({"attrs": {"brand": "小米", "price": "1999"}})
        assert len(conditions) == 3  # status + brand + price

    def test_all_whitelist_keys_are_known(self) -> None:
        assert "ram" in ATTR_WHITELIST
        assert "processor" in ATTR_WHITELIST
        assert "hacker" not in ATTR_WHITELIST

    def test_relax_title_builds_or(self) -> None:
        conditions = build_conditions({"productName": "笔记本电脑", "attrs": {}}, relax_title=True)
        assert len(conditions) == 2


class TestParseDimension:
    """尺寸解析：导购大模型会把「英寸」写成「寸」，需要按数值匹配。"""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("14英寸", (14.0, 14.0, True)),
            ("5寸", (5.0, 5.0, True)),
            ("5英寸-6英寸", (5.0, 6.0, False)),
            ("5-6英寸", (5.0, 6.0, False)),
            ("6英寸-7英寸", (6.0, 7.0, False)),
            ("7英寸-6英寸", (6.0, 7.0, False)),  # 倒置自动交换
            ("42", (42.0, 42.0, True)),
            ("20寸", (20.0, 20.0, True)),
            ("L", None),  # 服装尺码无数字 → 退回 LIKE
            ("XL", None),
            ("均码", None),
            ("", None),
            (None, None),
        ],
    )
    def test_parse_dimension(self, raw, expected) -> None:
        assert parse_dimension(raw) == expected


class TestCategoryAndHistory:
    def test_match_category_ids(self) -> None:
        assert match_category_ids("笔记本电脑") == [2]
        assert match_category_ids("平板电脑") == [9]
        assert match_category_ids("智能手表") == [10]
        assert match_category_ids("随便看看") == []

    def test_match_category_computer_group(self) -> None:
        """「电脑」应同时召回 笔记本 / 平板电脑 / 台式电脑。"""
        assert match_category_ids("电脑") == [2, 9, 11]
        assert match_category_ids("台式电脑") == [11]
        assert match_category_ids("电脑 笔记本电脑") == [2, 9, 11]

    def test_match_category_apparel(self) -> None:
        """衣服与其款式都应指向 12 号分类。"""
        assert match_category_ids("衣服") == [12]
        assert match_category_ids("男士大衣") == [12]

    def test_match_category_leftover(self) -> None:
        ids, leftover = match_category("小米手机")
        assert ids == [1]
        assert "小米" in leftover

    def test_split_tokens(self) -> None:
        assert split_tokens("电脑 笔记本电脑 联想 14英寸") == [
            "电脑",
            "笔记本电脑",
            "联想",
            "14英寸",
        ]
        assert split_tokens(None) == []

    def test_split_history(self) -> None:
        assert split_history("16寸,黑色") == ["16寸", "黑色"]
        assert split_history("") == []
        assert split_history(None) == []
