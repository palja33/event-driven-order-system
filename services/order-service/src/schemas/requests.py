from pydantic import BaseModel, Field


class CreateOrderRequest(BaseModel):
    """Pydantic model koji definiše strukturu ulaznog HTTP zahteva za novu narudžbinu."""

    orderId: str = Field(..., description="Jedinstveni ID porudžbine")
    itemId: str = Field(..., description="ID artikla")
    quantity: int = Field(
        ..., gt=0, description="Količina mora biti veća od nule"
    )