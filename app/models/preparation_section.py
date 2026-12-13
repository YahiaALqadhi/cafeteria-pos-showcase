from dataclasses import dataclass


@dataclass(slots=True)
class PreparationSection:
    section_id: int | None
    section_name: str
    section_status: str = "Active"