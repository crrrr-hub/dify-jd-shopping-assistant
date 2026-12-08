"""商品 ORM 模型。"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Product(Base):
    __tablename__ = "product"
    __table_args__ = (
        Index("idx_category_id", "category_id"),
        Index("idx_brand", "brand"),
        Index("idx_price", "price"),
        Index("idx_sales", "sales"),
        {"comment": "商品表"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="商品ID")
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=False, comment="所属分类ID"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="商品标题")
    brand: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="品牌")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, comment="价格")
    image: Mapped[str | None] = mapped_column(String(300), nullable=True, comment="主图URL")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="商品详情")
    sales: Mapped[int] = mapped_column(Integer, default=0, comment="销量")
    attrs: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True, comment="动态参数")
    status: Mapped[int] = mapped_column(Integer, default=1, comment="1上架 0下架")
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )

    category: Mapped["Category"] = relationship(  # noqa: F821
        "Category", back_populates="products", lazy="joined"
    )

    def to_list_dict(self) -> dict[str, Any]:
        """列表接口出参（按需求文档 3.1.3）。"""
        return {
            "id": self.id,
            "title": self.title,
            "brand": self.brand,
            "price": float(self.price) if self.price is not None else 0.0,
            "image": self.image,
            "sales": self.sales or 0,
            "attrs": self.attrs or {},
        }

    def to_detail_dict(self) -> dict[str, Any]:
        """详情接口出参（按需求文档 3.2.1）。"""
        return {
            "id": self.id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else None,
            "title": self.title,
            "brand": self.brand,
            "price": float(self.price) if self.price is not None else 0.0,
            "image": self.image,
            "description": self.description,
            "sales": self.sales or 0,
            "attrs": self.attrs or {},
            "status": self.status,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<Product id={self.id} title={self.title!r} price={self.price}>"
