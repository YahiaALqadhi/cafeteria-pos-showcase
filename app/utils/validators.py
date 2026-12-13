from decimal import Decimal, InvalidOperation


class ValidationError(ValueError):
    """Raised when application input validation fails."""

    pass


def validate_required_text(
    value: str,
    field_name: str,
) -> str:
    """
    Validate that a required text value is not empty.

    Leading and trailing spaces are removed.
    """

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} يجب أن يكون نصًا."
        )

    cleaned_value = value.strip()

    if not cleaned_value:
        raise ValidationError(
            f"{field_name} مطلوب."
        )

    return cleaned_value


def validate_positive_integer(
    value: int,
    field_name: str,
) -> int:
    """
    Validate that a value is a positive integer.

    Boolean values are rejected even though bool
    is technically a subclass of int in Python.
    """

    if (
        isinstance(value, bool)
        or not isinstance(value, int)
    ):
        raise ValidationError(
            f"{field_name} يجب أن يكون عددًا صحيحًا."
        )

    if value <= 0:
        raise ValidationError(
            f"{field_name} يجب أن يكون أكبر من صفر."
        )

    return value


def validate_positive_decimal(
    value: Decimal,
    field_name: str,
) -> Decimal:
    """
    Validate that a Decimal value is finite
    and greater than zero.
    """

    if not isinstance(value, Decimal):
        raise ValidationError(
            f"{field_name} يجب أن يكون قيمة عشرية صحيحة."
        )

    if not value.is_finite():
        raise ValidationError(
            f"{field_name} يجب أن يكون رقمًا صالحًا."
        )

    if value <= Decimal("0"):
        raise ValidationError(
            f"{field_name} يجب أن يكون أكبر من صفر."
        )

    return value


def validate_non_negative_decimal(
    value: Decimal,
    field_name: str,
) -> Decimal:
    """
    Validate that a Decimal value is finite
    and greater than or equal to zero.
    """

    if not isinstance(value, Decimal):
        raise ValidationError(
            f"{field_name} يجب أن يكون قيمة عشرية صحيحة."
        )

    if not value.is_finite():
        raise ValidationError(
            f"{field_name} يجب أن يكون رقمًا صالحًا."
        )

    if value < Decimal("0"):
        raise ValidationError(
            f"{field_name} يجب ألا يكون أقل من صفر."
        )

    return value


def parse_positive_decimal(
    value: str,
    field_name: str,
) -> Decimal:
    """
    Convert text to Decimal and require
    the resulting value to be positive.
    """

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} يجب أن يكون رقمًا صحيحًا."
        )

    cleaned_value = value.strip()

    if not cleaned_value:
        raise ValidationError(
            f"{field_name} مطلوب."
        )

    try:
        decimal_value = Decimal(
            cleaned_value
        )

    except InvalidOperation as error:
        raise ValidationError(
            f"{field_name} يجب أن يكون رقمًا صحيحًا."
        ) from error

    return validate_positive_decimal(
        decimal_value,
        field_name,
    )


def parse_non_negative_decimal(
    value: str,
    field_name: str,
) -> Decimal:
    """
    Convert text to Decimal and require
    the resulting value to be zero or positive.
    """

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} يجب أن يكون رقمًا صحيحًا."
        )

    cleaned_value = value.strip()

    if not cleaned_value:
        raise ValidationError(
            f"{field_name} مطلوب."
        )

    try:
        decimal_value = Decimal(
            cleaned_value
        )

    except InvalidOperation as error:
        raise ValidationError(
            f"{field_name} يجب أن يكون رقمًا صحيحًا."
        ) from error

    return validate_non_negative_decimal(
        decimal_value,
        field_name,
    )