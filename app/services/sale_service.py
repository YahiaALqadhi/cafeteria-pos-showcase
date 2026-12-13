from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.product import Product
from app.models.user import User
from app.repositories.invoice_repository import (
    InvoiceRepository,
    InvoiceRepositoryError,
)
from app.repositories.product_repository import (
    ProductRepository,
    ProductRepositoryError,
)
from app.utils.validators import (
    ValidationError,
    validate_positive_decimal,
    validate_positive_integer,
)


class SaleServiceError(Exception):
    """Raised when a sale operation fails."""

    pass


class SalePermissionError(PermissionError):
    """Raised when a user is not allowed to perform sales."""

    pass


class EmptyCartError(ValueError):
    """Raised when attempting to complete an empty sale."""

    pass


class CartItemNotFoundError(ValueError):
    """Raised when a requested product is not in the cart."""

    pass


class ProductNotSellableError(ValueError):
    """Raised when a product cannot currently be sold."""

    pass


class PaidAmountMismatchError(ValueError):
    """
    Raised when the paid amount does not exactly equal
    the invoice total.
    """

    pass


@dataclass(slots=True)
class CartLine:
    """
    Represents one temporary product line in the current cart.

    CartLine exists only in application memory and is not
    a database table.
    """

    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    category_id: int
    section_id: int

    @property
    def line_total(self) -> Decimal:
        """
        Calculate Quantity × Unit_Price.
        """

        return self.unit_price * self.quantity


class SaleService:
    """
    Provides business logic for the POS sale process.
    """

    def __init__(
        self,
        product_repository: ProductRepository | None = None,
        invoice_repository: InvoiceRepository | None = None,
    ):
        self._product_repository = (
            product_repository
            if product_repository is not None
            else ProductRepository()
        )

        self._invoice_repository = (
            invoice_repository
            if invoice_repository is not None
            else InvoiceRepository()
        )

        self._cart: dict[int, CartLine] = {}

    @staticmethod
    def _require_cashier(actor: User) -> None:
        """
        Ensure that the acting user is an active Cashier.
        """

        if (
            actor.user_type != "Cashier"
            or actor.account_status != "Active"
        ):
            raise SalePermissionError(
                "ليس لديك صلاحية لتنفيذ عملية البيع."
            )

    def _get_sellable_product(
        self,
        product_id: int,
    ) -> Product:
        """
        Return a currently sellable product by Product_ID.
        """

        try:
            products = self._product_repository.get_sellable()

        except ProductRepositoryError as error:
            raise SaleServiceError(
                "تعذر التحقق من المنتج."
            ) from error

        for product in products:
            if product.product_id == product_id:
                return product

        raise ProductNotSellableError(
            "المنتج غير متاح للبيع."
        )

    def _calculate_total(self) -> Decimal:
        """
        Calculate the current cart total.
        """

        total = Decimal("0.00")

        for line in self._cart.values():
            total += line.line_total

        return total

    def get_cart(
        self,
        actor: User,
    ) -> list[CartLine]:
        """
        Return the current cart lines.
        """

        self._require_cashier(actor)

        return list(self._cart.values())

    def get_total(
        self,
        actor: User,
    ) -> Decimal:
        """
        Return the current cart total.
        """

        self._require_cashier(actor)

        return self._calculate_total()

    def add_product(
        self,
        actor: User,
        product_id: int,
    ) -> CartLine:
        """
        Add one unit of a sellable product to the cart.

        If the product already exists in the cart,
        increase its quantity instead of creating
        another line.
        """

        self._require_cashier(actor)

        validate_positive_integer(
            product_id,
            "معرف المنتج",
        )

        product = self._get_sellable_product(
            product_id
        )

        existing_line = self._cart.get(
            product_id
        )

        if existing_line is not None:
            existing_line.quantity += 1
            existing_line.unit_price = (
                product.product_price
            )

            return existing_line

        line = CartLine(
            product_id=product.product_id,
            product_name=product.product_name,
            unit_price=product.product_price,
            quantity=1,
            category_id=product.category_id,
            section_id=product.section_id,
        )

        self._cart[product_id] = line

        return line

    def increase_quantity(
        self,
        actor: User,
        product_id: int,
    ) -> CartLine:
        """
        Increase the quantity of a cart product by one.
        """

        return self.add_product(
            actor,
            product_id,
        )

    def decrease_quantity(
        self,
        actor: User,
        product_id: int,
    ) -> CartLine:
        """
        Decrease a cart product quantity by one.

        Quantity cannot become zero.
        Removing a product is handled separately.
        """

        self._require_cashier(actor)

        line = self._cart.get(
            product_id
        )

        if line is None:
            raise CartItemNotFoundError(
                "المنتج غير موجود في السلة."
            )

        if line.quantity <= 1:
            raise ValidationError(
                "لا يمكن أن تكون الكمية أقل من 1. "
                "استخدم حذف المنتج لإزالته من السلة."
            )

        line.quantity -= 1

        return line

    def set_quantity(
        self,
        actor: User,
        product_id: int,
        quantity: int,
    ) -> CartLine:
        """
        Set a cart product quantity manually.
        """

        self._require_cashier(actor)

        quantity = validate_positive_integer(
            quantity,
            "الكمية",
        )

        line = self._cart.get(
            product_id
        )

        if line is None:
            raise CartItemNotFoundError(
                "المنتج غير موجود في السلة."
            )

        line.quantity = quantity

        return line

    def remove_product(
        self,
        actor: User,
        product_id: int,
    ) -> None:
        """
        Remove one product line from the current cart.
        """

        self._require_cashier(actor)

        if product_id not in self._cart:
            raise CartItemNotFoundError(
                "المنتج غير موجود في السلة."
            )

        del self._cart[product_id]

    def cancel_sale(
        self,
        actor: User,
    ) -> None:
        """
        Cancel the current sale.

        No INVOICE or INVOICE_ITEM record is created.
        """

        self._require_cashier(actor)

        self._cart.clear()

    def complete_sale(
        self,
        actor: User,
        paid_amount: Decimal,
    ) -> Invoice:
        """
        Validate and complete the current cash sale.

        Paid amount must exactly equal the invoice total.
        """

        self._require_cashier(actor)

        if actor.user_id is None:
            raise SaleServiceError(
                "تعذر تحديد مستخدم الكاشير."
            )

        if not self._cart:
            raise EmptyCartError(
                "لا يمكن إكمال البيع لأن السلة فارغة."
            )

        # Recheck every product immediately before saving the sale.
        # This prevents completing a sale for a product that became
        # inactive or unavailable after it was added to the cart.
        for line in self._cart.values():
            product = self._get_sellable_product(
                line.product_id
            )

            # The cashier cannot manually set the unit price.
            # Use the current Product_Price from the database.
            line.unit_price = product.product_price

            validate_positive_integer(
                line.quantity,
                "الكمية",
            )

        invoice_total = self._calculate_total()

        paid_amount = validate_positive_decimal(
            paid_amount,
            "المبلغ المدفوع",
        )

        if paid_amount != invoice_total:
            raise PaidAmountMismatchError(
                "يجب أن يساوي المبلغ المدفوع "
                "إجمالي الفاتورة تمامًا."
            )

        invoice_items = [
            InvoiceItem(
                invoice_number=None,
                line_no=None,
                product_id=line.product_id,
                quantity=line.quantity,
                unit_price=line.unit_price,
            )
            for line in self._cart.values()
        ]

        current_datetime = datetime.now()

        invoice = Invoice(
            invoice_number=None,
            invoice_date=current_datetime.date(),
            invoice_time=current_datetime.time().replace(
                microsecond=0
            ),
            user_id=actor.user_id,
            paid_amount=paid_amount,
            invoice_status="Completed",
        )

        try:
            saved_invoice = (
                self._invoice_repository.create_with_items(
                    invoice,
                    invoice_items,
                )
            )

        except InvoiceRepositoryError as error:
            raise SaleServiceError(
                "تعذر إكمال عملية البيع."
            ) from error

        self._cart.clear()

        return saved_invoice