from app.models.category import Category
from app.models.user import User
from app.repositories.category_repository import (
    CategoryRepository,
    CategoryRepositoryError,
)
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class CategoryServiceError(Exception):
    """Raised when a category management operation fails."""

    pass


class CategoryPermissionError(PermissionError):
    """Raised when a user is not allowed to manage categories."""

    pass


class CategoryService:
    """
    Provides business logic for category management.
    """

    VALID_STATUSES = {
        "Active",
        "Inactive",
    }

    def __init__(
        self,
        category_repository: CategoryRepository | None = None,
    ):
        self._category_repository = (
            category_repository
            if category_repository is not None
            else CategoryRepository()
        )

    @staticmethod
    def _require_active_user(actor: User) -> None:
        """
        Ensure that the acting user is an active system user.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise CategoryPermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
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
            raise CategoryPermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

    def get_all(
        self,
        actor: User,
    ) -> list[Category]:
        """
        Return all categories for an authorized Manager.
        """

        self._require_manager(actor)

        try:
            return self._category_repository.get_all()

        except CategoryRepositoryError as error:
            raise CategoryServiceError(
                "تعذر جلب التصنيفات."
            ) from error

    def get_active(
        self,
        actor: User,
    ) -> list[Category]:
        """
        Return active categories for an active Manager or Cashier.
        """

        self._require_active_user(actor)

        try:
            return self._category_repository.get_active()

        except CategoryRepositoryError as error:
            raise CategoryServiceError(
                "تعذر جلب التصنيفات النشطة."
            ) from error

    def create(
        self,
        actor: User,
        category_name: str,
    ) -> Category:
        """
        Create a new active category.
        """

        self._require_manager(actor)

        category_name = validate_required_text(
            category_name,
            "اسم التصنيف",
        )

        category = Category(
            category_id=None,
            category_name=category_name,
            category_status="Active",
        )

        try:
            return self._category_repository.create(
                category
            )

        except CategoryRepositoryError as error:
            raise CategoryServiceError(
                "تعذر إضافة التصنيف."
            ) from error

    def update(
        self,
        actor: User,
        category_id: int,
        category_name: str,
        category_status: str,
    ) -> Category:
        """
        Update an existing category.
        """

        self._require_manager(actor)

        category_name = validate_required_text(
            category_name,
            "اسم التصنيف",
        )

        if category_status not in self.VALID_STATUSES:
            raise ValidationError(
                "حالة التصنيف غير صحيحة."
            )

        try:
            category = (
                self._category_repository.get_by_id(
                    category_id
                )
            )

            if category is None:
                raise ValidationError(
                    "التصنيف غير موجود."
                )

            category.category_name = category_name
            category.category_status = category_status

            self._category_repository.update(category)

            return category

        except CategoryRepositoryError as error:
            raise CategoryServiceError(
                "تعذر تحديث التصنيف."
            ) from error

    def update_status(
        self,
        actor: User,
        category_id: int,
        category_status: str,
    ) -> Category:
        """
        Activate or deactivate an existing category.
        """

        self._require_manager(actor)

        if category_status not in self.VALID_STATUSES:
            raise ValidationError(
                "حالة التصنيف غير صحيحة."
            )

        try:
            category = (
                self._category_repository.get_by_id(
                    category_id
                )
            )

            if category is None:
                raise ValidationError(
                    "التصنيف غير موجود."
                )

            self._category_repository.update_status(
                category_id,
                category_status,
            )

            category.category_status = category_status

            return category

        except CategoryRepositoryError as error:
            raise CategoryServiceError(
                "تعذر تحديث حالة التصنيف."
            ) from error