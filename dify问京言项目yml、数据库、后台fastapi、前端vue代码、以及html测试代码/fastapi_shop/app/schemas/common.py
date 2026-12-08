"""通用响应结构 + 业务错误码。"""

from __future__ import annotations

from enum import IntEnum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorCode(IntEnum):
    """需求文档 3.1.4 错误码约定。"""

    SUCCESS = 0
    PARAM_ERROR = 400
    NOT_FOUND = 404
    SERVER_ERROR = 500
    DATA_PARSE_ERROR = 1001
    DB_CONNECT_ERROR = 1002


class ApiResponse(BaseModel, Generic[T]):
    """统一响应体：{code, msg, data, total}。"""

    code: int = Field(default=0, description="0 成功，非 0 失败")
    msg: str = Field(default="ok", description="提示信息")
    data: Any = Field(default=None, description="业务数据")
    total: int = Field(default=0, description="记录总数")


def ok(data: Any = None, total: int | None = None, msg: str = "ok") -> dict[str, Any]:
    """成功响应。"""
    if total is None:
        total = len(data) if isinstance(data, list) else (1 if data is not None else 0)
    return {"code": int(ErrorCode.SUCCESS), "msg": msg, "data": data, "total": total}


def fail(code: int | ErrorCode, msg: str, data: Any = None, total: int = 0) -> dict[str, Any]:
    """失败响应。"""
    return {"code": int(code), "msg": msg, "data": data if data is not None else [], "total": total}
