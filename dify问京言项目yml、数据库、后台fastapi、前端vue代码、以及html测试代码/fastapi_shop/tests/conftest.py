"""pytest 公共夹具。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.session import SessionLocal
from app.main import app


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def db():
    """数据库会话；不可用时跳过依赖它的测试。"""
    session = SessionLocal()
    try:
        from sqlalchemy import text

        session.execute(text("SELECT 1"))
    except OperationalError:
        session.close()
        pytest.skip("MySQL 不可用，跳过数据库集成测试")
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="session")
def db_ready() -> bool:
    """数据库是否可用。"""
    try:
        with SessionLocal() as session:
            from sqlalchemy import text

            session.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False
