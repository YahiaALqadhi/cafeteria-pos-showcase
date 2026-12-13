from app.models.preparation_section import PreparationSection
from app.models.user import User
from app.repositories.preparation_section_repository import (
    PreparationSectionRepository,
    PreparationSectionRepositoryError,
)
from app.repositories.product_repository import (
    ProductRepository,
    ProductRepositoryError,
)
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class PreparationSectionServiceError(Exception):
    """Raised when a preparation section operation fails."""

    pass


class PreparationSectionPermissionError(PermissionError):
    """Raised when a user is not allowed to manage preparation sections."""

    pass


class SectionHasProductsError(ValueError):
    """
    Raised when attempting to deactivate a preparation section
    that still has products assigned to it.
    """

    pass


class PreparationSectionService:
    """
    Provides business logic for preparation section management.
    """

    VALID_STATUSES = {
        "Active",
        "Inactive",
    }

    def __init__(
        self,
        section_repository: PreparationSectionRepository | None = None,
        product_repository: ProductRepository | None = None,
    ):
        self._section_repository = (
            section_repository
            if section_repository is not None
            else PreparationSectionRepository()
        )

        self._product_repository = (
            product_repository
            if product_repository is not None
            else ProductRepository()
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
            raise PreparationSectionPermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

    def _ensure_can_deactivate(
        self,
        section_id: int,
    ) -> None:
        """
        Ensure that a preparation section has no products
        assigned to it before deactivation.
        """

        product_count = (
            self._product_repository.count_by_section(
                section_id
            )
        )

        if product_count > 0:
            raise SectionHasProductsError(
                "لا يمكن تعطيل قسم التحضير لأنه مرتبط بمنتجات. "
                "يجب إعادة تعيين المنتجات إلى قسم تحضير آخر أولًا."
            )

    def get_all(
        self,
        actor: User,
    ) -> list[PreparationSection]:
        """
        Return all preparation sections for an authorized Manager.
        """

        self._require_manager(actor)

        try:
            return self._section_repository.get_all()

        except PreparationSectionRepositoryError as error:
            raise PreparationSectionServiceError(
                "تعذر جلب أقسام التحضير."
            ) from error

    def get_active(
        self,
        actor: User,
    ) -> list[PreparationSection]:
        """
        Return active preparation sections for an authorized Manager.
        """

        self._require_manager(actor)

        try:
            return self._section_repository.get_active()

        except PreparationSectionRepositoryError as error:
            raise PreparationSectionServiceError(
                "تعذر جلب أقسام التحضير النشطة."
            ) from error

    def create(
        self,
        actor: User,
        section_name: str,
    ) -> PreparationSection:
        """
        Create a new active preparation section.
        """

        self._require_manager(actor)

        section_name = validate_required_text(
            section_name,
            "اسم قسم التحضير",
        )

        section = PreparationSection(
            section_id=None,
            section_name=section_name,
            section_status="Active",
        )

        try:
            return self._section_repository.create(
                section
            )

        except PreparationSectionRepositoryError as error:
            raise PreparationSectionServiceError(
                "تعذر إضافة قسم التحضير."
            ) from error

    def update(
        self,
        actor: User,
        section_id: int,
        section_name: str,
        section_status: str,
    ) -> PreparationSection:
        """
        Update an existing preparation section.
        """

        self._require_manager(actor)

        section_name = validate_required_text(
            section_name,
            "اسم قسم التحضير",
        )

        if section_status not in self.VALID_STATUSES:
            raise ValidationError(
                "حالة قسم التحضير غير صحيحة."
            )

        try:
            section = self._section_repository.get_by_id(
                section_id
            )

            if section is None:
                raise ValidationError(
                    "قسم التحضير غير موجود."
                )

            if (
                section.section_status != "Inactive"
                and section_status == "Inactive"
            ):
                self._ensure_can_deactivate(
                    section_id
                )

            section.section_name = section_name
            section.section_status = section_status

            self._section_repository.update(section)

            return section

        except (
            PreparationSectionRepositoryError,
            ProductRepositoryError,
        ) as error:
            raise PreparationSectionServiceError(
                "تعذر تحديث قسم التحضير."
            ) from error

    def update_status(
        self,
        actor: User,
        section_id: int,
        section_status: str,
    ) -> PreparationSection:
        """
        Activate or deactivate an existing preparation section.
        """

        self._require_manager(actor)

        if section_status not in self.VALID_STATUSES:
            raise ValidationError(
                "حالة قسم التحضير غير صحيحة."
            )

        try:
            section = self._section_repository.get_by_id(
                section_id
            )

            if section is None:
                raise ValidationError(
                    "قسم التحضير غير موجود."
                )

            if (
                section.section_status != "Inactive"
                and section_status == "Inactive"
            ):
                self._ensure_can_deactivate(
                    section_id
                )

            self._section_repository.update_status(
                section_id,
                section_status,
            )

            section.section_status = section_status

            return section

        except (
            PreparationSectionRepositoryError,
            ProductRepositoryError,
        ) as error:
            raise PreparationSectionServiceError(
                "تعذر تحديث حالة قسم التحضير."
            ) from error