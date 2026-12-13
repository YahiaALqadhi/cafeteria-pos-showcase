from dataclasses import dataclass
from decimal import Decimal
from html import escape as escape_html
from pathlib import Path

from PySide6.QtCore import (
    QMarginsF,
    QUrl,
)
from PySide6.QtGui import (
    QPageLayout,
    QPageSize,
    QPdfWriter,
    QTextDocument,
)
from PySide6.QtPrintSupport import (
    QPrinter,
    QPrinterInfo,
)

from app.config.settings import APP_NAME
from app.models.user import User
from app.repositories.cafeteria_repository import (
    CafeteriaRepository,
    CafeteriaRepositoryError,
)
from app.repositories.preparation_section_repository import (
    PreparationSectionRepository,
    PreparationSectionRepositoryError,
)
from app.repositories.product_repository import (
    ProductRepository,
    ProductRepositoryError,
)
from app.repositories.user_repository import (
    UserRepository,
    UserRepositoryError,
)
from app.services.invoice_service import (
    InvoiceDetails,
    InvoiceService,
    InvoiceServiceError,
)
from app.utils.formatters import (
    format_date,
    format_invoice_number,
    format_money,
    format_time,
)


class PrintServiceError(Exception):
    """Raised when a printing or PDF operation fails."""

    pass


class PrintPermissionError(PermissionError):
    """Raised when a user is not allowed to use printing features."""

    pass


class PrinterNotFoundError(ValueError):
    """Raised when the selected printer cannot be found."""

    pass


class InvalidPdfPathError(ValueError):
    """Raised when a PDF output path is invalid."""

    pass


@dataclass(slots=True)
class PrintableInvoiceLine:
    """
    Represents one invoice line prepared for display,
    printing, or PDF generation.

    This is not a database table.
    """

    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    section_id: int

    @property
    def line_total(self) -> Decimal:
        """
        Calculate Quantity × Unit_Price.
        """

        return self.unit_price * self.quantity


@dataclass(slots=True)
class InvoicePrintContext:
    """
    Contains all information required to render an invoice.

    This is not a database table.
    """

    details: InvoiceDetails
    cafeteria_name: str
    cafeteria_logo: str | None
    phone_number: str | None
    address: str | None
    cashier_name: str
    lines: list[PrintableInvoiceLine]


@dataclass(slots=True)
class PreparationTicket:
    """
    Represents one preparation-section ticket.

    Each preparation section receives a separate ticket.
    """

    section_id: int
    section_name: str
    html: str


class PrintService:
    """
    Provides customer receipt printing,
    preparation-ticket printing,
    and invoice PDF generation.

    Known Windows virtual output devices are excluded from
    receipt-printer selection because PDF export is provided
    separately by the application.
    """

    _VIRTUAL_PRINTER_PATTERNS = (
        "microsoft print to pdf",
        "microsoft xps document writer",
        "onenote",
        "fax",
    )

    @classmethod
    def _is_virtual_output_printer(
        cls,
        printer_name: str,
    ) -> bool:
        """
        Return True for known Windows virtual output devices.

        This intentionally filters only known virtual outputs.
        Any real Windows printer, including thermal receipt
        printers, remains available.
        """

        normalized_name = printer_name.strip().casefold()

        return any(
            pattern in normalized_name
            for pattern in cls._VIRTUAL_PRINTER_PATTERNS
        )

    @classmethod
    def _get_receipt_printer_names(
        cls,
    ) -> list[str]:
        """
        Return Windows printers suitable for receipt/output printing.

        Known virtual PDF/XPS/OneNote/Fax devices are excluded.
        """

        return [
            printer_name
            for printer_name in QPrinterInfo.availablePrinterNames()
            if not cls._is_virtual_output_printer(
                printer_name
            )
        ]

    def __init__(
        self,
        invoice_service: InvoiceService | None = None,
        product_repository: ProductRepository | None = None,
        user_repository: UserRepository | None = None,
        section_repository: PreparationSectionRepository | None = None,
        cafeteria_repository: CafeteriaRepository | None = None,
    ):
        self._invoice_service = (
            invoice_service
            if invoice_service is not None
            else InvoiceService()
        )

        self._product_repository = (
            product_repository
            if product_repository is not None
            else ProductRepository()
        )

        self._user_repository = (
            user_repository
            if user_repository is not None
            else UserRepository()
        )

        self._section_repository = (
            section_repository
            if section_repository is not None
            else PreparationSectionRepository()
        )

        self._cafeteria_repository = (
            cafeteria_repository
            if cafeteria_repository is not None
            else CafeteriaRepository()
        )

    @staticmethod
    def _require_active_user(
        actor: User,
    ) -> None:
        """
        Allow printing features for active
        Manager and Cashier users.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise PrintPermissionError(
                "ليس لديك صلاحية لتنفيذ عملية الطباعة."
            )

    def get_available_printers(
        self,
        actor: User,
    ) -> list[str]:
        """
        Return receipt/output printers available to the application.

        Known Windows virtual devices such as Microsoft Print to PDF,
        XPS, OneNote, and Fax are excluded because PDF export is
        handled by export_invoice_pdf().
        """

        self._require_active_user(
            actor
        )

        return self._get_receipt_printer_names()

    def get_default_printer_name(
        self,
        actor: User,
    ) -> str | None:
        """
        Return the Windows default printer only when it is suitable
        for receipt/output printing.
        """

        self._require_active_user(
            actor
        )

        default_printer = (
            QPrinterInfo.defaultPrinterName()
        )

        if not default_printer:
            return None

        available_printers = (
            self._get_receipt_printer_names()
        )

        if default_printer not in available_printers:
            return None

        return default_printer

    def _resolve_printer_name(
        self,
        printer_name: str | None,
    ) -> str:
        """
        Resolve a requested receipt/output printer.

        Known virtual output devices are not accepted.
        When no printer is supplied, the Windows default is used only
        if it is one of the available receipt/output printers.
        """

        available_printers = (
            self._get_receipt_printer_names()
        )

        if not available_printers:
            raise PrinterNotFoundError(
                "لا توجد طابعة فعلية متاحة حاليًا. "
                "يرجى توصيل الطابعة وتثبيت تعريفها في Windows."
            )

        if printer_name is not None:
            cleaned_name = printer_name.strip()

            if not cleaned_name:
                raise PrinterNotFoundError(
                    "اسم الطابعة غير صحيح."
                )

            if cleaned_name not in available_printers:
                raise PrinterNotFoundError(
                    "الطابعة المحددة غير متاحة للطباعة الفعلية."
                )

            return cleaned_name

        default_printer = (
            QPrinterInfo.defaultPrinterName()
        )

        if (
            not default_printer
            or default_printer not in available_printers
        ):
            raise PrinterNotFoundError(
                "لا توجد طابعة فعلية افتراضية متاحة. "
                "يرجى اختيار طابعة فعلية من القائمة."
            )

        return default_printer

    def _create_native_printer(
        self,
        printer_name: str | None,
        document_name: str,
    ) -> QPrinter:
        """
        Create a QPrinter configured for a physical
        Windows printer.
        """

        resolved_printer_name = (
            self._resolve_printer_name(
                printer_name
            )
        )

        printer = QPrinter(
            QPrinter.PrinterMode.PrinterResolution
        )

        printer.setPrinterName(
            resolved_printer_name
        )

        printer.setDocName(
            document_name
        )

        if not printer.isValid():
            raise PrinterNotFoundError(
                "تعذر استخدام الطابعة المحددة."
            )

        return printer

    @staticmethod
    def _create_document(
        html: str,
    ) -> QTextDocument:
        """
        Create a QTextDocument from HTML.
        """

        document = QTextDocument()

        document.setHtml(
            html
        )

        return document

    @staticmethod
    def _build_logo_html(
        logo_path: str | None,
    ) -> str:
        """
        Build an HTML image element when a valid
        cafeteria logo file exists.
        """

        if not logo_path:
            return ""

        path = Path(
            logo_path
        ).expanduser()

        if not path.is_file():
            return ""

        file_url = QUrl.fromLocalFile(
            str(path.resolve())
        ).toString()

        safe_url = escape_html(
            file_url,
            quote=True,
        )

        return (
            '<div class="logo">'
            f'<img src="{safe_url}" alt="logo">'
            "</div>"
        )

    def _load_print_context(
        self,
        actor: User,
        invoice_number: int,
    ) -> InvoicePrintContext:
        """
        Load all information needed to display
        or print an invoice.
        """

        self._require_active_user(actor)

        try:
            details = self._invoice_service.get_details(
                actor,
                invoice_number,
            )

        except InvoiceServiceError as error:
            raise PrintServiceError(
                "تعذر جلب بيانات الفاتورة للطباعة."
            ) from error

        try:
            cafeteria = (
                self._cafeteria_repository.get()
            )

            cashier = (
                self._user_repository.get_by_id(
                    details.invoice.user_id
                )
            )

            if cashier is None:
                raise PrintServiceError(
                    "تعذر العثور على بيانات الكاشير."
                )

            lines: list[PrintableInvoiceLine] = []

            for item in details.items:
                product = (
                    self._product_repository.get_by_id(
                        item.product_id
                    )
                )

                if product is None:
                    raise PrintServiceError(
                        "تعذر العثور على أحد منتجات الفاتورة."
                    )

                lines.append(
                    PrintableInvoiceLine(
                        product_id=item.product_id,
                        product_name=product.product_name,
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                        section_id=product.section_id,
                    )
                )

        except (
            CafeteriaRepositoryError,
            UserRepositoryError,
            ProductRepositoryError,
        ) as error:
            raise PrintServiceError(
                "تعذر تجهيز بيانات الفاتورة للطباعة."
            ) from error

        return InvoicePrintContext(
            details=details,
            cafeteria_name=(
                cafeteria.cafeteria_name
                if cafeteria is not None
                else APP_NAME
            ),
            cafeteria_logo=(
                cafeteria.cafeteria_logo
                if cafeteria is not None
                else None
            ),
            phone_number=(
                cafeteria.phone_number
                if cafeteria is not None
                else None
            ),
            address=(
                cafeteria.address
                if cafeteria is not None
                else None
            ),
            cashier_name=cashier.employee_name,
            lines=lines,
        )

    def build_customer_receipt_html(
        self,
        actor: User,
        invoice_number: int,
    ) -> str:
        """
        Build the customer invoice / receipt as HTML.
        """

        context = self._load_print_context(
            actor,
            invoice_number,
        )

        invoice = context.details.invoice

        safe_cafeteria_name = escape_html(
            context.cafeteria_name
        )

        safe_cashier_name = escape_html(
            context.cashier_name
        )

        logo_html = self._build_logo_html(
            context.cafeteria_logo
        )

        contact_parts: list[str] = []

        if context.phone_number:
            contact_parts.append(
                "الهاتف: "
                + escape_html(
                    context.phone_number
                )
            )

        if context.address:
            contact_parts.append(
                "العنوان: "
                + escape_html(
                    context.address
                )
            )

        contact_html = ""

        if contact_parts:
            contact_html = (
                '<div class="contact">'
                + "<br>".join(contact_parts)
                + "</div>"
            )

        rows: list[str] = []

        for line in context.lines:
            # QTextDocument lays table cells visually from left to right.
            # Therefore we write cells in reverse logical order so the
            # rendered Arabic invoice appears from right to left as:
            # المنتج | الكمية | السعر | الإجمالي
            rows.append(
                "<tr>"
                f'<td class="numeric">{format_money(line.line_total)}</td>'
                f'<td class="numeric">{format_money(line.unit_price)}</td>'
                f'<td class="numeric">{line.quantity}</td>'
                f'<td class="product-name">{escape_html(line.product_name)}</td>'
                "</tr>"
            )

        rows_html = "".join(
            rows
        )

        invoice_total = (
            context.details.invoice_total
        )

        status_label = (
            "مكتملة"
            if invoice.invoice_status == "Completed"
            else "مبطلة"
        )

        status_class = (
            "completed"
            if invoice.invoice_status == "Completed"
            else "voided"
        )

        void_html = ""

        if (
            invoice.invoice_status == "Voided"
            and context.details.void_info is not None
        ):
            safe_reason = escape_html(
                context.details.void_info.void_reason
            )

            void_html = (
                '<div class="void-info">'
                "<strong>هذه الفاتورة مبطلة</strong>"
                f"<br>سبب الإبطال: {safe_reason}"
                "</div>"
            )

        return f"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">

<style>
    body {{
        direction: rtl;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 10pt;
        margin: 8px;
        color: #000000;
    }}

    .header {{
        text-align: center;
        margin-bottom: 10px;
    }}

    .logo img {{
        max-width: 120px;
        max-height: 70px;
        margin-bottom: 5px;
    }}

    .cafeteria-name {{
        font-size: 15pt;
        font-weight: bold;
        margin: 4px 0;
    }}

    .contact {{
        font-size: 8.5pt;
        line-height: 1.5;
    }}

    .separator {{
        border-top: 1px dashed #000000;
        margin: 8px 0;
    }}

    .invoice-info {{
        line-height: 1.7;
    }}

    .status {{
        font-weight: bold;
    }}

    .completed {{
        color: #000000;
    }}

    .voided {{
        color: #000000;
        text-decoration: underline;
    }}

    table {{
        width: 100%;
        border-collapse: collapse;
        margin-top: 8px;
        direction: rtl;
    }}

    th,
    td {{
        border-bottom: 1px solid #999999;
        padding: 4px 6px;
        text-align: center;
        vertical-align: middle;
    }}

    .product-name {{
        text-align: right;
    }}

    .numeric {{
        text-align: center;
    }}

    th {{
        font-weight: bold;
    }}

    .totals {{
        margin-top: 10px;
        font-size: 11pt;
        line-height: 1.8;
    }}

    .total-value {{
        font-size: 13pt;
        font-weight: bold;
    }}

    .void-info {{
        margin-top: 10px;
        padding: 6px;
        border: 1px solid #000000;
        text-align: center;
        line-height: 1.6;
    }}

    .footer {{
        text-align: center;
        margin-top: 12px;
        font-size: 9pt;
    }}
</style>
</head>

<body>

<div class="header">
    {logo_html}

    <div class="cafeteria-name">
        {safe_cafeteria_name}
    </div>

    {contact_html}
</div>

<div class="separator"></div>

<div class="invoice-info">
    <strong>رقم الفاتورة:</strong>
    {format_invoice_number(invoice.invoice_number)}

    <br>

    <strong>التاريخ:</strong>
    {format_date(invoice.invoice_date)}

    <br>

    <strong>الوقت:</strong>
    {format_time(invoice.invoice_time)}

    <br>

    <strong>الكاشير:</strong>
    {safe_cashier_name}

    <br>

    <strong>الحالة:</strong>
    <span class="status {status_class}">
        {status_label}
    </span>
</div>

<table>
    <thead>
        <tr>
            <th class="numeric">الإجمالي</th>
            <th class="numeric">السعر</th>
            <th class="numeric">الكمية</th>
            <th class="product-name">المنتج</th>
        </tr>
    </thead>

    <tbody>
        {rows_html}
    </tbody>
</table>

<div class="totals">
    <strong>الإجمالي:</strong>
    <span class="total-value">
        {format_money(invoice_total)}
    </span>

    <br>

    <strong>المدفوع:</strong>
    {format_money(invoice.paid_amount)}
</div>

{void_html}

<div class="separator"></div>

<div class="footer">
    شكرًا لزيارتكم
</div>

</body>
</html>
"""

    def build_preparation_tickets(
        self,
        actor: User,
        invoice_number: int,
    ) -> list[PreparationTicket]:
        """
        Build one preparation ticket for each section
        represented in the invoice.

        Tickets contain no prices.
        """

        context = self._load_print_context(
            actor,
            invoice_number,
        )

        grouped_lines: dict[
            int,
            list[PrintableInvoiceLine],
        ] = {}

        for line in context.lines:
            grouped_lines.setdefault(
                line.section_id,
                [],
            ).append(
                line
            )

        tickets: list[PreparationTicket] = []

        try:
            for section_id, lines in grouped_lines.items():
                section = (
                    self._section_repository.get_by_id(
                        section_id
                    )
                )

                if section is None:
                    raise PrintServiceError(
                        "تعذر العثور على قسم تحضير "
                        "مرتبط بأحد منتجات الفاتورة."
                    )

                safe_section_name = escape_html(
                    section.section_name
                )

                rows = "".join(
                    (
                        "<tr>"
                        f'<td class="quantity">{line.quantity}</td>'
                        f'<td class="product-name">{escape_html(line.product_name)}</td>'
                        "</tr>"
                    )
                    for line in lines
                )

                invoice_number_text = (
                    format_invoice_number(
                        context.details
                        .invoice
                        .invoice_number
                    )
                )

                ticket_html = f"""
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">

<style>
    body {{
        direction: rtl;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 12pt;
        margin: 8px;
        color: #000000;
    }}

    .header {{
        text-align: center;
        margin-bottom: 10px;
    }}

    .title {{
        font-size: 16pt;
        font-weight: bold;
    }}

    .invoice-number {{
        font-size: 14pt;
        font-weight: bold;
        margin-top: 6px;
    }}

    .separator {{
        border-top: 1px dashed #000000;
        margin: 10px 0;
    }}

    table {{
        width: 100%;
        border-collapse: collapse;
        direction: rtl;
    }}

    th,
    td {{
        padding: 7px 3px;
        border-bottom: 1px solid #000000;
        font-size: 13pt;
    }}

    .product-name {{
        text-align: right;
    }}

    .quantity {{
        text-align: center;
        width: 30%;
    }}
</style>
</head>

<body>

<div class="header">
    <div class="title">
        {safe_section_name}
    </div>

    <div class="invoice-number">
        طلب رقم {invoice_number_text}
    </div>
</div>

<div class="separator"></div>

<table>
    <thead>
        <tr>
            <th class="quantity">الكمية</th>
            <th class="product-name">الصنف</th>
        </tr>
    </thead>

    <tbody>
        {rows}
    </tbody>
</table>

</body>
</html>
"""

                tickets.append(
                    PreparationTicket(
                        section_id=section_id,
                        section_name=section.section_name,
                        html=ticket_html,
                    )
                )

        except PreparationSectionRepositoryError as error:
            raise PrintServiceError(
                "تعذر تجهيز تذاكر أقسام التحضير."
            ) from error

        return tickets

    def print_customer_receipt(
        self,
        actor: User,
        invoice_number: int,
        printer_name: str | None = None,
    ) -> None:
        """
        Print the customer invoice to a physical printer.

        The printer driver controls the thermal paper size.
        """

        self._require_active_user(
            actor
        )

        html = self.build_customer_receipt_html(
            actor,
            invoice_number,
        )

        invoice_number_text = (
            format_invoice_number(
                invoice_number
            )
        )

        printer = self._create_native_printer(
            printer_name=printer_name,
            document_name=(
                f"Invoice {invoice_number_text}"
            ),
        )

        document = self._create_document(
            html
        )

        document.print_(
            printer
        )

    def print_preparation_tickets(
        self,
        actor: User,
        invoice_number: int,
        printer_name: str | None = None,
    ) -> None:
        """
        Print one ticket for each preparation section.

        The same physical printer may print all tickets.
        """

        self._require_active_user(
            actor
        )

        tickets = self.build_preparation_tickets(
            actor,
            invoice_number,
        )

        invoice_number_text = (
            format_invoice_number(
                invoice_number
            )
        )

        for ticket in tickets:
            printer = self._create_native_printer(
                printer_name=printer_name,
                document_name=(
                    f"Preparation "
                    f"{invoice_number_text} "
                    f"- {ticket.section_name}"
                ),
            )

            document = self._create_document(
                ticket.html
            )

            document.print_(
                printer
            )

    def print_invoice_package(
        self,
        actor: User,
        invoice_number: int,
        printer_name: str | None = None,
    ) -> None:
        """
        Print:
        1. One customer invoice.
        2. One ticket for every preparation section.
        """

        self._require_active_user(
            actor
        )

        self.print_customer_receipt(
            actor=actor,
            invoice_number=invoice_number,
            printer_name=printer_name,
        )

        self.print_preparation_tickets(
            actor=actor,
            invoice_number=invoice_number,
            printer_name=printer_name,
        )

    def export_invoice_pdf(
        self,
        actor: User,
        invoice_number: int,
        output_path: Path | str,
    ) -> Path:
        """
        Export the customer invoice as a searchable PDF file.

        The PDF is generated directly by Qt using QPdfWriter.
        It does not depend on a physical printer or on
        Microsoft Print to PDF.
        """

        self._require_active_user(
            actor
        )

        if (
            isinstance(invoice_number, bool)
            or not isinstance(invoice_number, int)
            or invoice_number <= 0
        ):
            raise InvalidPdfPathError(
                "رقم الفاتورة غير صحيح."
            )

        path = Path(
            output_path
        ).expanduser()

        if not path.name:
            raise InvalidPdfPathError(
                "مسار ملف PDF غير صحيح."
            )

        if path.suffix.lower() != ".pdf":
            path = path.with_suffix(
                ".pdf"
            )

        try:
            path = path.resolve()

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        except OSError as error:
            raise InvalidPdfPathError(
                "تعذر تجهيز مسار ملف PDF."
            ) from error

        html = self.build_customer_receipt_html(
            actor,
            invoice_number,
        )

        try:
            pdf_writer = QPdfWriter(
                str(path)
            )

            pdf_writer.setResolution(
                300
            )

            page_layout = QPageLayout(
                QPageSize(
                    QPageSize.PageSizeId.A4
                ),
                QPageLayout.Orientation.Portrait,
                QMarginsF(
                    12,
                    12,
                    12,
                    12,
                ),
                QPageLayout.Unit.Millimeter,
            )

            pdf_writer.setPageLayout(
                page_layout
            )

            pdf_writer.setTitle(
                "Invoice "
                + format_invoice_number(
                    invoice_number
                )
            )

            pdf_writer.setCreator(
                "Cafeteria Management and Sales System"
            )

            document = self._create_document(
                html
            )

            document.print_(
                pdf_writer
            )

            # QTextDocument/QPdfWriter are deliberately released
            # before verifying the output so Qt can flush and
            # finalize the PDF file completely.
            del document
            del pdf_writer

        except Exception as error:
            try:
                path.unlink(
                    missing_ok=True
                )

            except OSError:
                pass

            raise PrintServiceError(
                "تعذر إنشاء ملف PDF للفاتورة."
            ) from error

        try:
            if (
                not path.is_file()
                or path.stat().st_size <= 0
            ):
                raise PrintServiceError(
                    "لم يتم إنشاء ملف PDF بصورة صحيحة."
                )

        except OSError as error:
            raise PrintServiceError(
                "تعذر التحقق من ملف PDF بعد إنشائه."
            ) from error

        return path
