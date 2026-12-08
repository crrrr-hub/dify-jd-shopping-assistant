"""GET /api/product/{id} —— 商品详情。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Path
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import ErrorCode
from app.services import product_service
from app.utils.logger import get_logger
from app.utils.response import error, not_found, success

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["商品详情"])


@router.get(
    "/product/{product_id}",
    summary="商品详情",
    description="按商品 ID 查询详情；不存在时返回 `code=404`。",
)
def product_detail(
    product_id: int = Path(..., ge=1, description="商品ID"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        product = product_service.get_product_detail(db, product_id)
    except OperationalError:
        logger.exception("数据库连接异常")
        return error(ErrorCode.DB_CONNECT_ERROR, "数据库连接失败")
    except SQLAlchemyError:
        logger.exception("数据库查询异常")
        return error(ErrorCode.SERVER_ERROR, "服务异常")

    if product is None:
        return not_found("商品不存在")

    return success(product.to_detail_dict(), total=1)
