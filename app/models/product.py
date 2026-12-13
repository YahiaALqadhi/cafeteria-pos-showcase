from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True)
class Product:
    product_id: int | None
    product_name: str
    product_price: Decimal
    availability_status: str
    category_id: int
    section_id: int
    product_status: str = "Active"