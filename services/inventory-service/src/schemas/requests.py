from pydantic import BaseModel


class AddInventoryRequest(BaseModel):
    """Šema za validaciju HTTP zahteva pri dodavanju nove količine zaliha."""

    item_id: str
    quantity: int