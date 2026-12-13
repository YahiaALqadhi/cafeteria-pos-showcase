from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.invoice_void import InvoiceVoid
from app.models.user import User
from app.repositories.invoice_repository import (
    InvoiceRepository,
    InvoiceRepositoryError,
)
from app.utils.validators import (
    ValidationError,
    validate_positive_integer,
    validate_required_text,
)


class InvoiceServiceError(Exception):
    """Raised when an invoice operation fails."""

    pass


class InvoicePermissionError(PermissionError):
    """Raised when a user is not allowed to access an invoice operation."""

    pass


class InvoiceNotFoundError(ValueError):
    """Raised when an invoice does not exist."""

    pass


class InvoiceAlreadyVoidedError(ValueError):
    """Raised when attempting to void an already voided invoice."""

    pass


@dataclass(slots=True)
class InvoiceDetails:
    """
    Represents complete invoice information used by the application.

    This is not a database table.
    """

    invoice: Invoice
    items: list[InvoiceItem]
    void_info: InvoiceVoid | None = None

    @property
    def invoice_total(self) -> Decimal:
        """
        Calculate the invoice total from its stored invoice items.
        """

        total = Decimal("0.00")

        for item in self.items:
            total += item.line_total

        return total


class InvoiceService:
    """
    Provides business logic for viewing and voiding invoices.
    """

    def __init__(
        self,
        invoice_repository: InvoiceRepository | None = None,
    ):
        self._invoice_repository = (
            invoice_repository
            if invoice_repository is not None
            else InvoiceRepository()
        )

    @staticmethod
    def _require_active_user(actor: User) -> None:
        """
        Ensure that the acting user is an active Manager or Cashier.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise InvoicePermissionError(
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
            raise InvoicePermissionError(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

    @staticmethod
    def _ensure_invoice_access(
        actor: User,
        invoice: Invoice,
    ) -> None:
        """
        Ensure that the actor is allowed to access the invoice.

        Managers may access all invoices.
        Cashiers may access only invoices created by themselves.
        """

        if actor.user_type == "Manager":
            return

        if (
            actor.user_type == "Cashier"
            and actor.user_id is not None
            and invoice.user_id == actor.user_id
        ):
            return

        raise InvoicePermissionError(
            "ليس لديك صلاحية للوصول إلى هذه الفاتورة."
        )

    def _get_existing_invoice(
        self,
        invoice_number: int,
    ) -> Invoice:
        """
        Return an existing invoice or raise InvoiceNotFoundError.
        """

        invoice_number = validate_positive_integer(
            invoice_number,
            "رقم الفاتورة",
        )

        try:
            invoice = self._invoice_repository.get_by_number(
                invoice_number
            )

        except InvoiceRepositoryError as error:
            raise InvoiceServiceError(
                "تعذر جلب بيانات الفاتورة."
            ) from error

        if invoice is None:
            raise InvoiceNotFoundError(
                "الفاتورة غير موجودة."
            )

        return invoice

    def get_all(
        self,
        actor: User,
    ) -> list[Invoice]:
        """
        Return all invoices for an authorized Manager.
        """

        self._require_manager(actor)

        try:
            return self._invoice_repository.get_all()

        except InvoiceRepositoryError as error:
            raise InvoiceServiceError(
                "تعذر جلب الفواتير."
            ) from error

    def get_by_number(
        self,
        actor: User,
        invoice_number: int,
    ) -> Invoice:
        """
        Return one invoice if the actor is allowed to access it.
        """

        self._require_active_user(actor)

        invoice = self._get_existing_invoice(
            invoice_number
        )

        self._ensure_invoice_access(
            actor,
            invoice,
        )

        return invoice

    def get_items(
        self,
        actor: User,
        invoice_number: int,
    ) -> list[InvoiceItem]:
        """
        Return the items of an invoice the actor may access.
        """

        invoice = self.get_by_number(
            actor,
            invoice_number,
        )

        try:
            return self._invoice_repository.get_items(
                invoice.invoice_number
            )

        except InvoiceRepositoryError as error:
            raise InvoiceServiceError(
                "تعذر جلب عناصر الفاتورة."
            ) from error

    def get_details(
        self,
        actor: User,
        invoice_number: int,
    ) -> InvoiceDetails:
        """
        Return the invoice, its items, and its void information.
        """

        invoice = self.get_by_number(
            actor,
            invoice_number,
        )

        try:
            items = self._invoice_repository.get_items(
                invoice.invoice_number
            )

            void_info = (
                self._invoice_repository.get_void_info(
                    invoice.invoice_number
                )
            )

        except InvoiceRepositoryError as error:
            raise InvoiceServiceError(
                "تعذر جلب تفاصيل الفاتورة."
            ) from error

        return InvoiceDetails(
            invoice=invoice,
            items=items,
            void_info=void_info,
        )

    def get_total(
        self,
        actor: User,
        invoice_number: int,
    ) -> Decimal:
        """
        Calculate and return the total of a stored invoice.
        """

        details = self.get_details(
            actor,
            invoice_number,
        )

        return details.invoice_total

    def void_invoice(
        self,
        actor: User,
        invoice_number: int,
        void_reason: str,
    ) -> InvoiceVoid:
        """
        Void a completed invoice.

        Only an active Manager may perform this operation.
        The original invoice and its items remain stored.
        """

        self._require_manager(actor)

        if actor.user_id is None:
            raise InvoiceServiceError(
                "تعذر تحديد المستخدم المسؤول عن الإبطال."
            )

        invoice_number = validate_positive_integer(
            invoice_number,
            "رقم الفاتورة",
        )

        void_reason = validate_required_text(
            void_reason,
            "سبب الإبطال",
        )

        invoice = self._get_existing_invoice(
            invoice_number
        )

        if invoice.invoice_status == "Voided":
            raise InvoiceAlreadyVoidedError(
                "الفاتورة مبطلة بالفعل."
            )

        if invoice.invoice_status != "Completed":
            raise ValidationError(
                "لا يمكن إبطال هذه الفاتورة."
            )

        current_datetime = datetime.now()

        invoice_void = InvoiceVoid(
            invoice_number=invoice.invoice_number,
            void_reason=void_reason,
            void_date=current_datetime.date(),
            void_time=current_datetime.time().replace(
                microsecond=0
            ),
            voided_by_user_id=actor.user_id,
        )

        try:
            self._invoice_repository.void_invoice(
                invoice_void
            )

        except InvoiceRepositoryError as error:
            raise InvoiceServiceError(
                "تعذر إبطال الفاتورة."
            ) from error

        invoice.invoice_status = "Voided"

        return invoice_void