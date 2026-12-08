"""FastAPI 应用入口。

启动：
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app import __version__
from app.config import settings
from app.db.base import Base
from app.db.session import engine
from app.routers import ai_list, health, product
from app.schemas.common import ErrorCode
from app.utils.exceptions import BizException
from app.utils.logger import get_logger, setup_logging
from app.utils.response import error

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动/关闭钩子：初始化日志、自动建表。"""
    setup_logging()
    logger.info("服务启动中 ... %s", settings.describe())
    try:
        import app.models  # noqa: F401 - 触发模型注册

        Base.metadata.create_all(bind=engine)
        logger.info("数据表检查/创建完成（category / product）")
    except Exception as exc:  # noqa: BLE001 - 建表失败不阻塞启动，由 /api/health 暴露
        logger.error("自动建表失败（请检查数据库配置或执行 sql/init.sql）: %s", exc)
    yield
    logger.info("服务已关闭")


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "接收 Dify 工作流转发的商品查询请求，解析 AI 提取的商品名与属性参数，"
        "查询 MySQL 返回符合条件的商品列表。\n\n"
        "**错误码**：`0` 成功 / `400` 参数错误 / `404` 未找到 / `500` 服务异常 / "
        "`1001` data 解析失败 / `1002` 数据库连接失败"
    ),
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ---------------- CORS ----------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- 全局异常处理 ----------------
@app.exception_handler(BizException)
async def biz_exception_handler(request: Request, exc: BizException) -> JSONResponse:
    logger.warning("业务异常 code=%s msg=%s path=%s", exc.code, exc.msg, request.url.path)
    return JSONResponse(status_code=200, content=error(exc.code, exc.msg))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    logger.warning("参数校验失败 path=%s errors=%s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=200,
        content=error(ErrorCode.PARAM_ERROR, f"参数错误: {exc.errors()[:1]}"),
    )


@app.exception_handler(OperationalError)
async def operational_error_handler(request: Request, exc: OperationalError) -> JSONResponse:
    logger.exception("数据库连接异常")
    return JSONResponse(
        status_code=200, content=error(ErrorCode.DB_CONNECT_ERROR, "数据库连接失败")
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.exception("数据库异常")
    return JSONResponse(status_code=200, content=error(ErrorCode.SERVER_ERROR, "服务异常"))


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("未捕获异常 path=%s", request.url.path)
    return JSONResponse(
        status_code=200,
        content=error(ErrorCode.SERVER_ERROR, "服务异常"),
    )


# ---------------- 路由注册 ----------------
app.include_router(ai_list.router)
app.include_router(product.router)
app.include_router(health.router)

# ---------------- 接口测试台（同源静态页面，免跨域） ----------------
# 目录：<workspace>/apiclient/index.html，可通过 .env 的 APICLIENT_DIR 覆盖
if settings.APICLIENT_DIR.is_dir():
    app.mount(
        "/apiclient",
        StaticFiles(directory=str(settings.APICLIENT_DIR), html=True),
        name="apiclient",
    )
    logger.info("接口测试台已挂载：/apiclient -> %s", settings.APICLIENT_DIR)
else:
    logger.warning("未找到接口测试台目录，跳过挂载：%s", settings.APICLIENT_DIR)


@app.get("/", include_in_schema=False)
async def root() -> Any:
    """根路径重定向到接口文档。"""
    return RedirectResponse(url="/docs")


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.APP_DEBUG,
    )
