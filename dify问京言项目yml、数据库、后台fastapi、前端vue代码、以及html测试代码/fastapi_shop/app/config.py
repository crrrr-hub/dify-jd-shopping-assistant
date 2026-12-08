"""应用配置：统一从 .env 读取，全项目共享一个 settings 实例。"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（fastapi_shop/）
BASE_DIR = Path(__file__).resolve().parent.parent

# 加载 .env
load_dotenv(BASE_DIR / ".env")


def _get_int(key: str, default: int) -> int:
    raw = os.getenv(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def _get_bool(key: str, default: bool) -> bool:
    raw = os.getenv(key)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    """全局配置对象。"""

    # ---- 数据库 ----
    DB_HOST: str = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT: int = _get_int("DB_PORT", 3306)
    DB_USER: str = os.getenv("DB_USER", "root")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "123456")
    DB_NAME: str = os.getenv("DB_NAME", "difyshop")
    DB_CHARSET: str = os.getenv("DB_CHARSET", "utf8mb4")

    DB_POOL_SIZE: int = _get_int("DB_POOL_SIZE", 10)
    DB_MAX_OVERFLOW: int = _get_int("DB_MAX_OVERFLOW", 20)
    DB_POOL_RECYCLE: int = _get_int("DB_POOL_RECYCLE", 3600)
    DB_CONNECT_TIMEOUT: int = _get_int("DB_CONNECT_TIMEOUT", 5)

    # ---- 应用 ----
    APP_NAME: str = os.getenv("APP_NAME", "京东问京言后端服务")
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = _get_int("APP_PORT", 8000)
    APP_DEBUG: bool = _get_bool("APP_DEBUG", True)

    # ---- 查询 ----
    QUERY_LIMIT: int = _get_int("QUERY_LIMIT", 20)
    MAX_PAGE_SIZE: int = _get_int("MAX_PAGE_SIZE", 100)
    MAX_INPUT_LENGTH: int = _get_int("MAX_INPUT_LENGTH", 2000)
    # data 为空时是否用 history 关键词兜底（需求文档 3.1.2 的“兜底”，默认关闭以严格遵循 4.2 热销规则）
    USE_HISTORY_FALLBACK: bool = _get_bool("USE_HISTORY_FALLBACK", False)

    # ---- CORS ----
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

    # ---- 接口测试台（静态页面目录，默认同级 apiclient/） ----
    APICLIENT_DIR: Path = Path(os.getenv("APICLIENT_DIR") or (BASE_DIR.parent / "apiclient"))

    # ---- 日志 ----
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR: Path = BASE_DIR / os.getenv("LOG_DIR", "logs")

    @property
    def database_url(self) -> str:
        """SQLAlchemy 连接串（PyMySQL 驱动）。"""
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
        )

    @property
    def server_url(self) -> str:
        """不含库名的连接串，用于自动建库。"""
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/?charset={self.DB_CHARSET}"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        raw = (self.CORS_ORIGINS or "*").strip()
        if raw == "*":
            return ["*"]
        return [item.strip() for item in raw.split(",") if item.strip()]

    def describe(self) -> str:
        return (
            f"APP={self.APP_NAME} DB={self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME} "
            f"QUERY_LIMIT={self.QUERY_LIMIT}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
