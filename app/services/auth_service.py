from app.models.user import User
from app.repositories.user_repository import (
    UserRepository,
    UserRepositoryError,
)
from app.utils.security import (
    PasswordSecurityError,
    hash_password,
    password_needs_rehash,
    verify_password,
)


class AuthServiceError(Exception):
    """Raised when an authentication operation fails."""

    pass


class AuthService:
    """
    Provides authentication operations for system users.
    """

    def __init__(
        self,
        user_repository: UserRepository | None = None,
    ):
        self._user_repository = (
            user_repository
            if user_repository is not None
            else UserRepository()
        )

    def authenticate(
        self,
        username: str,
        password: str,
    ) -> User | None:
        """
        Authenticate a user by username and password.

        Return the authenticated active user when the credentials
        are valid. Return None when the credentials are invalid
        or the account is inactive.
        """

        username = username.strip()

        if not username or not password:
            return None

        try:
            user = self._user_repository.get_by_username(
                username
            )

            if user is None:
                return None

            if user.account_status != "Active":
                return None

            if user.user_type not in {
                "Manager",
                "Cashier",
            }:
                return None

            if not verify_password(
                user.password_hash,
                password,
            ):
                return None

            if user.user_id is None:
                raise AuthServiceError(
                    "تعذر التحقق من هوية المستخدم."
                )

            if password_needs_rehash(
                user.password_hash
            ):
                new_password_hash = hash_password(
                    password
                )

                self._user_repository.update_password_hash(
                    user.user_id,
                    new_password_hash,
                )

                user.password_hash = new_password_hash

            return user

        except (
            UserRepositoryError,
            PasswordSecurityError,
        ) as error:
            raise AuthServiceError(
                "تعذر تنفيذ عملية تسجيل الدخول."
            ) from error