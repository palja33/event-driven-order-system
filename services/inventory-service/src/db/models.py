from sqlalchemy import Column, Integer, String
from src.db.database import Base


class InventoryItem(Base):
    """Model koji predstavlja tabelu sa količinama artikala na stanju."""

    __tablename__ = "inventory"

    item_id: Column[str] = Column(String, primary_key=True)
    quantity: Column[int] = Column(Integer, nullable=False, default=0)


class OrderItem(Base):
    """Model koji predstavlja lokalni log porudžbina unutar Inventory servisa."""

    __tablename__ = "orders"

    id: Column[str] = Column(String, primary_key=True)
    item_id: Column[str] = Column(String, nullable=False)
    quantity: Column[int] = Column(Integer, nullable=False)
    status: Column[str] = Column(String, default="CREATED")