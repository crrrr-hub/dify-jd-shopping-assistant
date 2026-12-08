"""接口测试：POST /api/aiList（需求文档 12.2）。"""

from __future__ import annotations

import json

import pytest

FORM = {"Content-Type": "application/x-www-form-urlencoded"}
JSON = {"Content-Type": "application/json"}


def test_form_urlencoded_query(client) -> None:
    """验收标准 3：x-www-form-urlencoded 正常查询。"""
    resp = client.post(
        "/api/aiList",
        data={
            "data": json.dumps({"productName": "手机", "attrs": {"ram": "6GB"}}),
            "query": "我想买个6G内存手机",
            "history": "16寸,黑色",
        },
        headers=FORM,
    )
    body = resp.json()
    assert resp.status_code == 200
    assert body["code"] == 0 and body["msg"] == "ok"
    assert isinstance(body["data"], list)
    assert body["total"] >= len(body["data"])
    assert all(len(item["title"]) > 0 for item in body["data"])


def test_json_body_compatible(client) -> None:
    """Dify 若传 JSON Body 也应兼容。"""
    resp = client.post(
        "/api/aiList",
        json={"data": {"productName": "T恤", "attrs": {"color": "黑色"}}, "query": "黑色T恤"},
        headers=JSON,
    )
    body = resp.json()
    assert body["code"] == 0
    assert isinstance(body["data"], list)


def test_invalid_json_returns_1001(client) -> None:
    """验收标准 6：data 非法 JSON → code=1001。"""
    resp = client.post(
        "/api/aiList",
        data={"data": "{不是合法JSON", "query": "测试"},
        headers=FORM,
    )
    body = resp.json()
    assert body["code"] == 1001
    assert body["data"] == []
    assert body["total"] == 0


def test_missing_data_returns_400(client) -> None:
    resp = client.post("/api/aiList", data={"query": "测试"}, headers=FORM)
    body = resp.json()
    assert body["code"] == 400


def test_empty_data_returns_hot_products(client) -> None:
    resp = client.post("/api/aiList", data={"data": "", "query": "随便看看"}, headers=FORM)
    body = resp.json()
    assert body["code"] == 0
    assert len(body["data"]) > 0


def test_no_result_returns_zero_code(client) -> None:
    """验收标准 5：无结果 → code=0, data=[], total=0。"""
    resp = client.post(
        "/api/aiList",
        data={"data": json.dumps({"productName": "航空母舰ZZZ", "attrs": {}}), "query": "航空母舰"},
        headers=FORM,
    )
    body = resp.json()
    assert body["code"] == 0
    assert body["data"] == []
    assert body["total"] == 0


def test_result_limited_to_20(client) -> None:
    """验收标准 4：结果最多 20 条。"""
    resp = client.post(
        "/api/aiList",
        data={"data": json.dumps({"productName": "", "attrs": {"brand": "小米"}}), "query": "小米"},
        headers=FORM,
    )
    body = resp.json()
    assert len(body["data"]) <= 20


def test_price_range_filter(client) -> None:
    resp = client.post(
        "/api/aiList",
        data={
            "data": json.dumps({"productName": "笔记本电脑", "attrs": {"price": "3000-4500"}}),
            "query": "3000到4500的笔记本",
        },
        headers=FORM,
    )
    body = resp.json()
    assert body["code"] == 0
    if body["data"]:
        assert all(3000 <= item["price"] <= 4500 for item in body["data"])


def test_product_item_fields(client) -> None:
    """响应字段需符合需求文档 3.1.3。"""
    resp = client.post(
        "/api/aiList",
        data={"data": json.dumps({"productName": "手机", "attrs": {}}), "query": "手机"},
        headers=FORM,
    )
    item = resp.json()["data"][0]
    for field in ("id", "title", "brand", "price", "image", "sales", "attrs"):
        assert field in item
    assert isinstance(item["image"], str) and item["image"].startswith("http")


def test_image_url_is_remote(client) -> None:
    """图片字段必须是远程可访问地址。"""
    resp = client.post(
        "/api/aiList",
        data={"data": json.dumps({"productName": "", "attrs": {}}), "query": "热销"},
        headers=FORM,
    )
    images = [item["image"] for item in resp.json()["data"]]
    assert images
    assert all(img.startswith("https://") for img in images)


@pytest.mark.parametrize("bad_page", ["0", "abc"])
def test_invalid_page_param(client, bad_page: str) -> None:
    resp = client.post(
        "/api/aiList",
        data={"data": json.dumps({"productName": "手机"}), "query": "手机", "page": bad_page},
        headers=FORM,
    )
    assert resp.json()["code"] == 400
