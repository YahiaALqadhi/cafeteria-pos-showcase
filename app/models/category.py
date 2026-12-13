from dataclasses import dataclass


@dataclass(slots=True)
class Category:
    category_id: int | None
    category_name: str
    category_status: str = "Active"