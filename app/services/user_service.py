from app.models.user import User
from app.repositories.user_repository import (
    UserRepository,
    UserRepositoryError,
)
from app.utils.security import (
    PasswordSecurityError,
    hash_password,
    verify_password,
)
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class UserServiceError(Exception):
    """Raised when a user management operation fails."""

    pass


class UserPermissionError(PermissionError):
    """Raised when a user is not allowed to perform an operation."""

    pass


class UsernameAlreadyExistsError(ValueError):
    """Raised when a username is already used by another account."""

    pass


class CurrentPasswordIncorrectError(ValueError):
    """Raised when the current password is incorrect."""

    pass


class UserService:
    """
    Provides business logic for user account management.
    """

    VALID_ACCOUNT_STATUSES = {
        "Active",
        "Inactive",
    }

    def __init__(
        self,
        user_repository: UserRepository | None = None,
    ):
        self._user_repository = (
            user_repository
            if user_repository is not None
            else UserRepository()
        )

    @staticmethod
    def _require_manager(actor: User) -> None:
        """
        Ensure that the acting user is an active Manager.
        """

        if (
            actor.user_type != "Manager"
            or actor.account_status != "Active"
        ):
            raise UserPermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

    def get_cashiers(
        self,
        actor: User,
    ) -> list[User]:
        """
        Return cashier accounts for an authorized Manager.
        """

        self._require_manager(actor)

        try:
            return self._user_repository.get_cashiers()

        except UserRepositoryError as error:
            raise UserServiceError(
                "تعذر جلب حسابات الكاشير."
            ) from error

    def create_cashier(
        self,
        actor: User,
        employee_name: str,
        username: str,
        password: str,
    ) -> User:
        """
        Create a new active Cashier account.
        """

        self._require_manager(actor)

        employee_name = validate_required_text(
            employee_name,
            "اسم الموظف",
        )

        username = validate_required_text(
            username,
            "اسم المستخدم",
        )

        validate_required_text(
            password,
            "كلمة المرور",
        )

        try:
            existing_user = (
                self._user_repository.get_by_username(
                    username
                )
            )

            if existing_user is not None:
                raise UsernameAlreadyExistsError(
                    "اسم المستخدم مستخدم بالفعل."
                )

            password_hash = hash_password(password)

            cashier = User(
                user_id=None,
                employee_name=employee_name,
                username=username,
                password_hash=password_hash,
                account_status="Active",
                user_type="Cashier",
            )

            return self._user_repository.create(cashier)

        except (
            UserRepositoryError,
            PasswordSecurityError,
        ) as error:
            raise UserServiceError(
                "تعذر إنشاء حساب الكاشير."
            ) from error

    def update_cashier(
        self,
        actor: User,
        user_id: int,
        employee_name: str,
        username: str,
        account_status: str,
    ) -> User:
        """
        Update an existing Cashier account.
        """

        self._require_manager(actor)

        employee_name = validate_required_text(
            employee_name,
            "اسم الموظف",
        )

        username = validate_required_text(
            username,
            "اسم المستخدم",
        )

        if account_status not in self.VALID_ACCOUNT_STATUSES:
            raise ValidationError(
                "حالة الحساب غير صحيحة."
            )

        try:
            cashier = self._user_repository.get_by_id(
                user_id
            )

            if (
                cashier is None
                or cashier.user_type != "Cashier"
            ):
                raise ValidationError(
                    "حساب الكاشير غير موجود."
                )

            user_with_same_username = (
                self._user_repository.get_by_username(
                    username
                )
            )

            if (
                user_with_same_username is not None
                and user_with_same_username.user_id
                != cashier.user_id
            ):
                raise UsernameAlreadyExistsError(
                    "اسم المستخدم مستخدم بالفعل."
                )

            cashier.employee_name = employee_name
            cashier.username = username
            cashier.account_status = account_status

            self._user_repository.update(cashier)

            return cashier

        except UserRepositoryError as error:
            raise UserServiceError(
                "تعذر تحديث حساب الكاشير."
            ) from error

    def reset_cashier_password(
        self,
        actor: User,
        user_id: int,
        new_password: str,
    ) -> None:
        """
        Reset a Cashier password by an authorized Manager.
        """

        self._require_manager(actor)

        validate_required_text(
            new_password,
            "كلمة المرور الجديدة",
        )

        try:
            cashier = self._user_repository.get_by_id(
                user_id
            )

            if (
                cashier is None
                or cashier.user_type != "Cashier"
            ):
                raise ValidationError(
                    "حساب الكاشير غير موجود."
                )

            new_password_hash = hash_password(
                new_password
            )

            self._user_repository.update_password_hash(
                user_id,
                new_password_hash,
            )

        except (
            UserRepositoryError,
            PasswordSecurityError,
        ) as error:
            raise UserServiceError(
                "تعذر إعادة تعيين كلمة مرور الكاشير."
            ) from error

    def change_own_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> None:
        """
        Change the authenticated user's own password.
        """

        validate_required_text(
            current_password,
            "كلمة المرور الحالية",
        )

        validate_required_text(
            new_password,
            "كلمة المرور الجديدة",
        )

        if user.user_id is None:
            raise UserServiceError(
                "تعذر تحديد المستخدم."
            )

        try:
            stored_user = self._user_repository.get_by_id(
                user.user_id
            )

            if (
                stored_user is None
                or stored_user.account_status != "Active"
            ):
                raise UserPermissionError(
                    "الحساب غير متاح."
                )

            if not verify_password(
                stored_user.password_hash,
                current_password,
            ):
                raise CurrentPasswordIncorrectError(
                    "كلمة المرور الحالية غير صحيحة."
                )

            new_password_hash = hash_password(
                new_password
            )

            self._user_repository.update_password_hash(
                stored_user.user_id,
                new_password_hash,
            )

            user.password_hash = new_password_hash

        except (
            UserRepositoryError,
            PasswordSecurityError,
        ) as error:
            raise UserServiceError(
                "تعذر تغيير كلمة المرور."
            ) from error