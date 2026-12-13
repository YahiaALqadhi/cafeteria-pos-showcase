from decimal import Decimal

from app.models.product import Product
from app.models.user import User
from app.repositories.category_repository import (
    CategoryRepository,
    CategoryRepositoryError,
)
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
    validate_positive_decimal,
    validate_required_text,
)


class ProductServiceError(Exception):
    """Raised when a product management operation fails."""

    pass


class ProductPermissionError(PermissionError):
    """Raised when a user is not allowed to perform a product operation."""

    pass


class ProductNameAlreadyExistsError(ValueError):
    """
    Raised when a product name already exists
    inside the same category.
    """

    pass


class ProductService:
    """
    Provides business logic for product management
    and product access in the POS screen.
    """

    VALID_PRODUCT_STATUSES = {
        "Active",
        "Inactive",
    }

    VALID_AVAILABILITY_STATUSES = {
        "Available",
        "Unavailable",
    }

    def __init__(
        self,
        product_repository: ProductRepository | None = None,
        category_repository: CategoryRepository | None = None,
        section_repository: PreparationSectionRepository | None = None,
    ):
        self._product_repository = (
            product_repository
            if product_repository is not None
            else ProductRepository()
        )

        self._category_repository = (
            category_repository
            if category_repository is not None
            else CategoryRepository()
        )

        self._section_repository = (
            section_repository
            if section_repository is not None
            else PreparationSectionRepository()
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
            raise ProductPermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

    @staticmethod
    def _require_active_user(actor: User) -> None:
        """
        Ensure that the acting user is an active
        Manager or Cashier.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise ProductPermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

    def _validate_category(
        self,
        category_id: int,
    ) -> None:
        """
        Ensure that the selected category exists
        and is active.
        """

        category = self._category_repository.get_by_id(
            category_id
        )

        if category is None:
            raise ValidationError(
                "التصنيف غير موجود."
            )

        if category.category_status != "Active":
            raise ValidationError(
                "لا يمكن ربط المنتج بتصنيف غير نشط."
            )

    def _validate_section(
        self,
        section_id: int,
    ) -> None:
        """
        Ensure that the selected preparation section
        exists and is active.
        """

        section = self._section_repository.get_by_id(
            section_id
        )

        if section is None:
            raise ValidationError(
                "قسم التحضير غير موجود."
            )

        if section.section_status != "Active":
            raise ValidationError(
                "لا يمكن ربط المنتج بقسم تحضير غير نشط."
            )

    def _ensure_unique_name_in_category(
        self,
        product_name: str,
        category_id: int,
        current_product_id: int | None = None,
    ) -> None:
        """
        Ensure that a product name is unique
        within the same category.
        """

        products = self._product_repository.get_all()

        normalized_name = (
            product_name
            .strip()
            .casefold()
        )

        for product in products:
            existing_name = (
                product.product_name
                .strip()
                .casefold()
            )

            if (
                product.category_id == category_id
                and existing_name == normalized_name
                and product.product_id != current_product_id
            ):
                raise ProductNameAlreadyExistsError(
                    "اسم المنتج مستخدم بالفعل داخل هذا التصنيف."
                )

    def get_all(
        self,
        actor: User,
    ) -> list[Product]:
        """
        Return all products for an authorized Manager.

        This includes active, inactive, available,
        and unavailable products.
        """

        self._require_manager(actor)

        try:
            return self._product_repository.get_all()

        except ProductRepositoryError as error:
            raise ProductServiceError(
                "تعذر جلب المنتجات."
            ) from error

    def get_sellable(
        self,
        actor: User,
    ) -> list[Product]:
        """
        Return all products that can currently
        be sold in the POS screen.
        """

        self._require_active_user(actor)

        try:
            return self._product_repository.get_sellable()

        except ProductRepositoryError as error:
            raise ProductServiceError(
                "تعذر جلب المنتجات المتاحة للبيع."
            ) from error

    def get_sellable_by_category(
        self,
        actor: User,
        category_id: int,
    ) -> list[Product]:
        """
        Return sellable products that belong
        to one category.
        """

        self._require_active_user(actor)

        try:
            return (
                self._product_repository
                .get_sellable_by_category(
                    category_id
                )
            )

        except ProductRepositoryError as error:
            raise ProductServiceError(
                "تعذر جلب منتجات التصنيف."
            ) from error

    def search_sellable_by_name(
        self,
        actor: User,
        search_text: str,
    ) -> list[Product]:
        """
        Search currently sellable products
        by product name.
        """

        self._require_active_user(actor)

        search_text = search_text.strip()

        if not search_text:
            return self.get_sellable(actor)

        try:
            return (
                self._product_repository
                .search_sellable_by_name(
                    search_text
                )
            )

        except ProductRepositoryError as error:
            raise ProductServiceError(
                "تعذر البحث عن المنتجات."
            ) from error

    def create(
        self,
        actor: User,
        product_name: str,
        product_price: Decimal,
        availability_status: str,
        category_id: int,
        section_id: int,
    ) -> Product:
        """
        Create a new active product.
        """

        self._require_manager(actor)

        product_name = validate_required_text(
            product_name,
            "اسم المنتج",
        )

        product_price = validate_positive_decimal(
            product_price,
            "سعر المنتج",
        )

        if (
            availability_status
            not in self.VALID_AVAILABILITY_STATUSES
        ):
            raise ValidationError(
                "حالة توفر المنتج غير صحيحة."
            )

        try:
            self._validate_category(
                category_id
            )

            self._validate_section(
                section_id
            )

            self._ensure_unique_name_in_category(
                product_name,
                category_id,
            )

            product = Product(
                product_id=None,
                product_name=product_name,
                product_price=product_price,
                availability_status=availability_status,
                category_id=category_id,
                section_id=section_id,
                product_status="Active",
            )

            return self._product_repository.create(
                product
            )

        except (
            ProductRepositoryError,
            CategoryRepositoryError,
            PreparationSectionRepositoryError,
        ) as error:
            raise ProductServiceError(
                "تعذر إضافة المنتج."
            ) from error

    def update(
        self,
        actor: User,
        product_id: int,
        product_name: str,
        product_price: Decimal,
        product_status: str,
        availability_status: str,
        category_id: int,
        section_id: int,
    ) -> Product:
        """
        Update an existing product.
        """

        self._require_manager(actor)

        product_name = validate_required_text(
            product_name,
            "اسم المنتج",
        )

        product_price = validate_positive_decimal(
            product_price,
            "سعر المنتج",
        )

        if (
            product_status
            not in self.VALID_PRODUCT_STATUSES
        ):
            raise ValidationError(
                "حالة المنتج غير صحيحة."
            )

        if (
            availability_status
            not in self.VALID_AVAILABILITY_STATUSES
        ):
            raise ValidationError(
                "حالة توفر المنتج غير صحيحة."
            )

        try:
            product = self._product_repository.get_by_id(
                product_id
            )

            if product is None:
                raise ValidationError(
                    "المنتج غير موجود."
                )

            self._validate_category(
                category_id
            )

            self._validate_section(
                section_id
            )

            self._ensure_unique_name_in_category(
                product_name,
                category_id,
                current_product_id=product_id,
            )

            product.product_name = product_name
            product.product_price = product_price
            product.product_status = product_status
            product.availability_status = (
                availability_status
            )
            product.category_id = category_id
            product.section_id = section_id

            self._product_repository.update(
                product
            )

            return product

        except (
            ProductRepositoryError,
            CategoryRepositoryError,
            PreparationSectionRepositoryError,
        ) as error:
            raise ProductServiceError(
                "تعذر تحديث المنتج."
            ) from error

    def update_status(
        self,
        actor: User,
        product_id: int,
        product_status: str,
    ) -> Product:
        """
        Activate or deactivate an existing product.
        """

        self._require_manager(actor)

        if (
            product_status
            not in self.VALID_PRODUCT_STATUSES
        ):
            raise ValidationError(
                "حالة المنتج غير صحيحة."
            )

        try:
            product = self._product_repository.get_by_id(
                product_id
            )

            if product is None:
                raise ValidationError(
                    "المنتج غير موجود."
                )

            self._product_repository.update_status(
                product_id,
                product_status,
            )

            product.product_status = (
                product_status
            )

            return product

        except ProductRepositoryError as error:
            raise ProductServiceError(
                "تعذر تحديث حالة المنتج."
            ) from error

    def update_availability(
        self,
        actor: User,
        product_id: int,
        availability_status: str,
    ) -> Product:
        """
        Change the current availability
        of an existing product.
        """

        self._require_manager(actor)

        if (
            availability_status
            not in self.VALID_AVAILABILITY_STATUSES
        ):
            raise ValidationError(
                "حالة توفر المنتج غير صحيحة."
            )

        try:
            product = self._product_repository.get_by_id(
                product_id
            )

            if product is None:
                raise ValidationError(
                    "المنتج غير موجود."
                )

            self._product_repository.update_availability(
                product_id,
                availability_status,
            )

            product.availability_status = (
                availability_status
            )

            return product

        except ProductRepositoryError as error:
            raise ProductServiceError(
                "تعذر تحديث توفر المنتج."
            ) from error