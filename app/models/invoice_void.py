from dataclasses import dataclass
from datetime import date, time


@dataclass(slots=True)
class InvoiceVoid:
    invoice_number: int
    void_reason: str
    void_date: date
    void_time: time
    voided_by_user_id: int