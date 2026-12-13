from dataclasses import dataclass


@dataclass(slots=True)
class Cafeteria:
    cafeteria_id: int | None
    cafeteria_name: str
    cafeteria_logo: str | None = None
    phone_number: str | None = None
    address: str | None = None