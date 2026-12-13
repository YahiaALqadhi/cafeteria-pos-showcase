from datetime import (
    date,
    datetime,
    time,
    timedelta,
)
from decimal import Decimal

from app.config.settings import (
    DEFAULT_CURRENCY_DECIMAL_PLACES,
    INVOICE_DISPLAY_DIGITS,
)


def format_invoice_number(
    invoice_number: int,
) -> str:
    """
    Format an invoice number with leading zeros.

    Example:
        25 -> 000025
    """

    if (
        isinstance(invoice_number, bool)
        or not isinstance(invoice_number, int)
        or invoice_number < 0
    ):
        raise ValueError(
            "رقم الفاتورة غير صحيح."
        )

    return str(
        invoice_number
    ).zfill(
        INVOICE_DISPLAY_DIGITS
    )


def format_money(
    value: Decimal | int | float,
) -> str:
    """
    Format a monetary value using the application's
    configured number of decimal places.

    Examples:
        Decimal("125") -> "125.00"
        Decimal("125.5") -> "125.50"
    """

    if isinstance(value, bool):
        raise ValueError(
            "القيمة المالية غير صحيحة."
        )

    try:
        decimal_value = Decimal(
            str(value)
        )

    except Exception as error:
        raise ValueError(
            "القيمة المالية غير صحيحة."
        ) from error

    if not decimal_value.is_finite():
        raise ValueError(
            "القيمة المالية غير صحيحة."
        )

    format_spec = (
        f".{DEFAULT_CURRENCY_DECIMAL_PLACES}f"
    )

    return format(
        decimal_value,
        format_spec,
    )


def format_date(
    value: date | datetime,
) -> str:
    """
    Format a date as YYYY-MM-DD.

    Accepts:
    - datetime.date
    - datetime.datetime
    """

    if not isinstance(
        value,
        (
            date,
            datetime,
        ),
    ):
        raise ValueError(
            "قيمة التاريخ غير صحيحة."
        )

    return value.strftime(
        "%Y-%m-%d"
    )


def format_time(
    value: time | datetime | timedelta,
) -> str:
    """
    Format a time value as HH:MM:SS.

    MariaDB Connector/Python may return a SQL TIME column
    as datetime.timedelta instead of datetime.time.

    Therefore this function supports:
    - datetime.time
    - datetime.datetime
    - datetime.timedelta
    """

    # ----------------------------------------------------------
    # Normal Python time
    # ----------------------------------------------------------

    if isinstance(
        value,
        time,
    ):
        return value.strftime(
            "%H:%M:%S"
        )

    # ----------------------------------------------------------
    # Full datetime
    # ----------------------------------------------------------

    if isinstance(
        value,
        datetime,
    ):
        return value.strftime(
            "%H:%M:%S"
        )

    # ----------------------------------------------------------
    # MariaDB TIME returned as timedelta
    # ----------------------------------------------------------

    if isinstance(
        value,
        timedelta,
    ):
        total_seconds = int(
            value.total_seconds()
        )

        if total_seconds < 0:
            raise ValueError(
                "قيمة الوقت غير صحيحة."
            )

        # Invoice_Time represents a time of day.
        total_seconds %= (
            24 * 60 * 60
        )

        hours = (
            total_seconds // 3600
        )

        minutes = (
            total_seconds % 3600
        ) // 60

        seconds = (
            total_seconds % 60
        )

        return (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{seconds:02d}"
        )

    raise ValueError(
        "قيمة الوقت غير صحيحة."
    )