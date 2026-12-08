"""统一响应封装（对 schemas.common 的语义化封装）。"""

from __future__ import annotations

from typing import Any

from app.schemas.common import ErrorCode, fail, ok

__all__ = ["ErrorCode", "ok", "fail", "success", "error", "not_found", "server_error"]


def success(data: Any = None, total: int | None = None, msg: str = "ok") -> dict[str, Any]:
    """成功：code=0。"""
    return ok(data=data, total=total, msg=msg)


def error(code: int | ErrorCode, msg: str, data: Any = None, total: int = 0) -> dict[str, Any]:
    """失败：自定义错误码。"""
    return fail(code=code, msg=msg, data=data, total=total)


def not_found(msg: str = "商品不存在") -> dict[str, Any]:
    """未找到资源：data 为 null（区别于查询无结果的空数组）。"""
    return {"code": int(ErrorCode.NOT_FOUND), "msg": msg, "data": None, "total": 0}


def server_error(msg: str = "服务异常") -> dict[str, Any]:
    return fail(code=ErrorCode.SERVER_ERROR, msg=msg, data=[], total=0)
