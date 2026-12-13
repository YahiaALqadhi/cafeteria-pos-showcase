from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal


@dataclass(slots=True)
class Invoice:
    invoice_number: int | None
    invoice_date: date
    invoice_time: time
    user_id: int
    paid_amount: Decimal
    invoice_status: str = "Completed"