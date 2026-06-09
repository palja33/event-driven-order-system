from pydantic import BaseModel


class OrderCreatedEvent(BaseModel):
    """Pydantic model za validaciju podataka događaja kada se narudžbina kreira."""

    order_id: str
    item_id: str
    quantity: int


class InventoryReservedEvent(BaseModel):
    """Pydantic model za validaciju odgovora koji stiže iz inventory servisa."""

    order_id: str
    status: str