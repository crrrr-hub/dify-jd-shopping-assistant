"""商品相关 Pydantic 模型。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AttrsModel(BaseModel):
    """AI 提取的动态属性集合（宽松模式，多余字段保留）。"""

    model_config = {"extra": "allow"}


class AiListRequest(BaseModel):
    """POST /api/aiList 的业务载荷（data 解析后的结构）。"""

    productName: str | None = Field(default=None, description="商品名称，用于标题模糊匹配")
    attrs: dict[str, Any] = Field(default_factory=dict, description="动态属性集合")


class ProductBrief(BaseModel):
    """列表返回的商品字段（需求文档 3.1.3）。"""

    id: int = Field(description="商品ID")
    title: str = Field(description="商品标题")
    brand: str | None = Field(default=None, description="品牌")
    price: float = Field(default=0.0, description="价格")
    image: str | None = Field(default=None, description="主图URL")
    sales: int = Field(default=0, description="销量")
    attrs: dict[str, Any] = Field(default_factory=dict, description="动态参数")


class ProductDetail(BaseModel):
    """详情返回的商品字段（需求文档 3.2.1）。"""

    id: int
    category_id: int
    category_name: str | None = None
    title: str
    brand: str | None = None
    price: float = 0.0
    image: str | None = None
    description: str | None = None
    sales: int = 0
    attrs: dict[str, Any] = Field(default_factory=dict)
    status: int = 1
    created_at: str | None = None


class AiListResponse(BaseModel):
    """列表接口响应。"""

    code: int = 0
    msg: str = "ok"
    data: list[ProductBrief] = Field(default_factory=list)
    total: int = 0


class ProductDetailResponse(BaseModel):
    """详情接口响应。"""

    code: int = 0
    msg: str = "ok"
    data: ProductDetail | None = None
    total: int = 0
