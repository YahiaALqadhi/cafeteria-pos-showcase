from argon2 import PasswordHasher
from argon2.exceptions import (
    HashingError,
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)


class PasswordSecurityError(Exception):
    """Raised when a password hashing operation fails."""

    pass


_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """
    Hash a plain-text password using Argon2id.
    """

    try:
        return _password_hasher.hash(password)

    except HashingError as error:
        raise PasswordSecurityError(
            "تعذر تشفير كلمة المرور."
        ) from error


def verify_password(
    password_hash: str,
    password: str,
) -> bool:
    """
    Verify a plain-text password against an Argon2 hash.
    """

    try:
        return _password_hasher.verify(
            password_hash,
            password,
        )

    except VerifyMismatchError:
        return False

    except (VerificationError, InvalidHashError) as error:
        raise PasswordSecurityError(
            "تعذر التحقق من كلمة المرور."
        ) from error


def password_needs_rehash(password_hash: str) -> bool:
    """
    Return True when the stored password hash should be
    regenerated using the current Argon2 parameters.
    """

    try:
        return _password_hasher.check_needs_rehash(
            password_hash
        )

    except InvalidHashError as error:
        raise PasswordSecurityError(
            "صيغة كلمة المرور المخزنة غير صحيحة."
        ) from error