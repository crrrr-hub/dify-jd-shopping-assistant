"""接口测试：GET /api/health 与 GET /api/product/{id}（需求文档 12.2）。"""

from __future__ import annotations

import pytest


def test_health(client) -> None:
    """验收标准 2：健康检查返回正常。"""
    resp = client.get("/api/health")
    body = resp.json()
    assert resp.status_code == 200
    assert body["code"] == 0
    assert body["data"]["status"] == "up"
    assert body["data"]["db"] in {"up", "down"}


def test_product_detail_ok(client) -> None:
    listing = client.post(
        "/api/aiList",
        data={"data": '{"productName":"手机","attrs":{}}', "query": "手机"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    ).json()
    if not listing["data"]:
        pytest.skip("无商品数据，请先执行 seed_data.py")
    product_id = listing["data"][0]["id"]

    resp = client.get(f"/api/product/{product_id}")
    body = resp.json()
    assert body["code"] == 0
    detail = body["data"]
    for field in (
        "id",
        "category_id",
        "title",
        "brand",
        "price",
        "image",
        "description",
        "sales",
        "attrs",
        "status",
        "created_at",
    ):
        assert field in detail
    assert detail["id"] == product_id


def test_product_detail_not_found(client) -> None:
    resp = client.get("/api/product/99999999")
    body = resp.json()
    assert body["code"] == 404
    assert body["data"] is None


def test_root_redirect(client) -> None:
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code in (307, 308)


def test_openapi_docs_available(client) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
