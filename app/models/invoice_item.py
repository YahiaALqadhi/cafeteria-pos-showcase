from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True)
class InvoiceItem:
    invoice_number: int | None
    line_no: int | None
    product_id: int
    quantity: int
    unit_price: Decimal

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity