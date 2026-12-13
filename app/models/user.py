from dataclasses import dataclass, field


@dataclass(slots=True)
class User:
    user_id: int | None
    employee_name: str
    username: str
    password_hash: str = field(repr=False)
    account_status: str
    user_type: str