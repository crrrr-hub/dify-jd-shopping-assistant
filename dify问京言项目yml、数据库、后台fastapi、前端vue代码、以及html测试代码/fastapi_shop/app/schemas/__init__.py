"""Pydantic 校验层。"""

from app.schemas.common import ApiResponse, ErrorCode, fail, ok
from app.schemas.product import (
    AiListRequest,
    AiListResponse,
    ProductBrief,
    ProductDetail,
    ProductDetailResponse,
)

__all__ = [
    "ApiResponse",
    "ErrorCode",
    "fail",
    "ok",
    "AiListRequest",
    "AiListResponse",
    "ProductBrief",
    "ProductDetail",
    "ProductDetailResponse",
]
