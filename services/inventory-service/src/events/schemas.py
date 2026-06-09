from pydantic import BaseModel


class OrderCreatedEvent(BaseModel):
    """Šema koja definiše podatke primljene pri kreiranju nove porudžbine."""

    order_id: str
    item_id: str
    quantity: int


class InventoryReservedEvent(BaseModel):
    """Šema kojom se izveštava o uspehu ili neuspehu rezervacije artikla sa stanja."""

    order_id: str
    status: str