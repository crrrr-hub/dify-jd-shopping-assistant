"""GET /api/health —— 健康检查（供负载均衡探活）。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app import __version__
from app.db import session as db_session
from app.utils.response import success

router = APIRouter(prefix="/api", tags=["健康检查"])


@router.get(
    "/health",
    summary="健康检查",
    description="返回服务状态与数据库连通性，供负载均衡探活使用。",
)
def health() -> dict[str, Any]:
    db_up = db_session.ping()
    return success(
        {
            "status": "up",
            "db": "up" if db_up else "down",
            "version": __version__,
        },
        total=1,
    )
