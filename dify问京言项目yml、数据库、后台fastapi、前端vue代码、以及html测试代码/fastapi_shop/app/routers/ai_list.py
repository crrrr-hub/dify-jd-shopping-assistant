"""POST /api/aiList —— 商品查询（Dify 工作流主入口）。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from app.schemas.common import ErrorCode
from app.services import product_service
from app.utils.exceptions import ParamException
from app.utils.logger import get_logger
from app.utils.response import error, success

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["商品查询"])

# 在 /docs 中展示 x-www-form-urlencoded 请求体结构
OPENAPI_EXTRA: dict[str, Any] = {
    "requestBody": {
        "required": True,
        "content": {
            "application/x-www-form-urlencoded": {
                "schema": {
                    "type": "object",
                    "required": ["data"],
                    "properties": {
                        "data": {
                            "type": "string",
                            "description": 'AI 提取的 JSON 字符串，如 {"productName":"手机","attrs":{"ram":"6GB","os":"Android"}}',
                            "example": '{"productName":"手机","attrs":{"ram":"6GB","os":"Android","price":"3000-4500","brand":"小米"}}',
                        },
                        "query": {
                            "type": "string",
                            "description": "用户原始输入，用于日志与兜底",
                            "example": "我想买个安卓的6G内存手机",
                        },
                        "history": {
                            "type": "string",
                            "description": "历史对话内容，如 16寸,黑色",
                            "example": "16寸,黑色",
                        },
                        "page": {"type": "integer", "description": "页码，默认 1"},
                        "pageSize": {
                            "type": "integer",
                            "description": f"每页条数，默认 {settings.QUERY_LIMIT}，最大 {settings.MAX_PAGE_SIZE}",
                        },
                    },
                }
            },
            "application/json": {
                "schema": {
                    "type": "object",
                    "required": ["data"],
                    "properties": {
                        "data": {
                            "description": "AI 提取结果，支持 JSON 字符串或对象",
                            "oneOf": [
                                {"type": "string"},
                                {
                                    "type": "object",
                                    "properties": {
                                        "productName": {"type": "string"},
                                        "attrs": {"type": "object"},
                                    },
                                },
                            ],
                        },
                        "query": {"type": "string"},
                        "history": {"type": "string"},
                        "page": {"type": "integer"},
                        "pageSize": {"type": "integer"},
                    },
                }
            },
        },
    }
}


async def _extract_params(request: Request) -> dict[str, Any]:
    """同时兼容 x-www-form-urlencoded / multipart / application/json 三种请求体。"""
    content_type = (request.headers.get("content-type") or "").lower()

    if "application/json" in content_type:
        try:
            body = await request.json()
        except Exception as exc:  # noqa: BLE001
            raise ParamException("请求体不是合法 JSON") from exc
        if not isinstance(body, dict):
            raise ParamException("请求体必须是 JSON 对象")
        return body

    form = await request.form()
    return {key: form[key] for key in form.keys()}


def _to_positive_int(raw: Any, field: str) -> int | None:
    if raw is None or str(raw).strip() == "":
        return None
    try:
        value = int(str(raw).strip())
    except ValueError as exc:
        raise ParamException(f"参数 {field} 必须是整数") from exc
    if value < 1:
        raise ParamException(f"参数 {field} 必须大于 0")
    return value


@router.post(
    "/aiList",
    summary="商品查询（Dify 工作流主入口）",
    description=(
        "接收 Dify 工作流转发的 `data`（AI 提取的商品名与属性）、`query`（用户原始输入）"
        "与 `history`（历史对话），按白名单规则查询 MySQL 并返回商品列表。\n\n"
        "- 查询无结果时仍返回 `code=0, data=[], total=0`\n"
        "- `data` 非法 JSON 返回 `code=1001`\n"
        "- 数据库异常返回 `code=1002` / `code=500`\n"
        "- 默认按 `sales DESC` 排序，最多返回 20 条"
    ),
    openapi_extra=OPENAPI_EXTRA,
)
async def ai_list(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        params = await _extract_params(request)
    except ParamException as exc:
        return error(exc.code, exc.msg)

    # ---- 必填校验 ----
    if "data" not in params or params.get("data") is None:
        return error(ErrorCode.PARAM_ERROR, "缺少必填参数 data")

    raw_data = params.get("data")
    query_text = params.get("query") or ""
    history = params.get("history") or ""

    print("params:", params)

    if len(str(query_text)) > settings.MAX_INPUT_LENGTH:
        return error(ErrorCode.PARAM_ERROR, f"query 长度超过限制（{settings.MAX_INPUT_LENGTH}）")
    if raw_data is not None and not isinstance(raw_data, dict):
        if len(str(raw_data)) > settings.MAX_INPUT_LENGTH:
            return error(
                ErrorCode.PARAM_ERROR, f"data 长度超过限制（{settings.MAX_INPUT_LENGTH}）"
            )

    # ---- 分页参数（预留能力，默认 1 / QUERY_LIMIT） ----
    try:
        page = _to_positive_int(params.get("page"), "page") or 1
        page_size = _to_positive_int(params.get(
            "pageSize") or params.get("page_size"), "pageSize")
    except ParamException as exc:
        return error(exc.code, exc.msg)

    # ---- 业务查询 ----
    try:
        products, total, _ = product_service.search_products(
            db,
            raw_data,
            query=query_text,
            history=history,
            page=page,
            page_size=page_size,
        )
    except SQLAlchemyError as exc:
        if isinstance(exc, OperationalError):
            logger.exception("数据库连接异常")
            return error(ErrorCode.DB_CONNECT_ERROR, "数据库连接失败")
        logger.exception("数据库查询异常")
        return error(ErrorCode.SERVER_ERROR, "服务异常")
    except Exception as exc:  # noqa: BLE001
        code = getattr(exc, "code", ErrorCode.SERVER_ERROR)
        msg = getattr(exc, "msg", None) or "服务异常"
        if int(code) == int(ErrorCode.SERVER_ERROR):
            logger.exception("查询处理异常")
        else:
            logger.warning("查询处理被拒绝 code=%s msg=%s", code, msg)
        return error(code, msg)

    return success([item.to_list_dict() for item in products], total=total)
