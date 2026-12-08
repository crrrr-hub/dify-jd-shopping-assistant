"""商品分类 ORM 模型。"""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Category(Base):
    __tablename__ = "category"
    __table_args__ = {"comment": "商品分类"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="分类ID")
    name: Mapped[str] = mapped_column(String(50), nullable=False, comment="分类名称")

    products: Mapped[list["Product"]] = relationship(  # noqa: F821
        "Product", back_populates="category", lazy="noload"
    )

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<Category id={self.id} name={self.name!r}>"
