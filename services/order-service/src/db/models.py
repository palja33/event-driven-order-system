from sqlalchemy import Column, Integer, String
from src.db.database import Base


class Order(Base):
    """SQLAlchemy model koji predstavlja tabelu 'orders' u bazi podataka."""

    __tablename__ = "orders"

    id: Column[str] = Column(String, primary_key=True)
    item_id: Column[str] = Column(String, nullable=False)
    quantity: Column[int] = Column(Integer, nullable=False)
    status: Column[str] = Column(String, default="CREATED")