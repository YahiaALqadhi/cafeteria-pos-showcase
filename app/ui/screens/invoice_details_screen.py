from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.services.invoice_service import (
    InvoiceNotFoundError,
    InvoicePermissionError,
    InvoiceService,
    InvoiceServiceError,
)
from app.services.print_service import (
    InvalidPdfPathError,
    PrinterNotFoundError,
    PrintPermissionError,
    PrintService,
    PrintServiceError,
)
from app.utils.formatters import (
    format_invoice_number,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)


class InvoiceDetailsScreen(QWidget):
    """
    Screen used to display one invoice.

    Responsibilities:
    - verify invoice access,
    - display the formatted invoice,
    - refresh invoice data,
    - select an available printer,
    - print the customer invoice,
    - export the invoice to PDF.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
        invoice_number: int,
        invoice_service: InvoiceService | None = None,
        print_service: PrintService | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if (
            current_user.account_status != "Active"
            or current_user.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise ValueError(
                "يجب أن يكون المستخدم نشطًا."
            )

        if (
            isinstance(invoice_number, bool)
            or not isinstance(invoice_number, int)
            or invoice_number <= 0
        ):
            raise ValueError(
                "رقم الفاتورة غير صحيح."
            )

        self._current_user = current_user
        self._invoice_number = invoice_number

        self._invoice_service = (
            invoice_service
            if invoice_service is not None
            else InvoiceService()
        )

        self._print_service = (
            print_service
            if print_service is not None
            else PrintService(
                invoice_service=self._invoice_service
            )
        )

        self._build_ui()
        self._connect_signals()

        self.refresh_invoice()

    def _build_ui(self) -> None:
        """
        Build the complete invoice-details interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "invoiceDetailsScreen"
        )

        root_layout = QVBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            24,
            24,
            24,
            24,
        )

        root_layout.setSpacing(
            14
        )

        # ----------------------------------------------------------
        # Header
        # ----------------------------------------------------------

        header_layout = QHBoxLayout()

        title_container = QVBoxLayout()

        self.title_label = QLabel(
            "تفاصيل الفاتورة"
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        title_container.addWidget(
            self.title_label
        )

        self.invoice_number_label = QLabel(
            "رقم الفاتورة: "
            + format_invoice_number(
                self._invoice_number
            )
        )

        self.invoice_number_label.setObjectName(
            "secondaryLabel"
        )

        title_container.addWidget(
            self.invoice_number_label
        )

        header_layout.addLayout(
            title_container
        )

        header_layout.addStretch()

        self.back_button = QPushButton(
            "رجوع"
        )

        self.back_button.setMinimumWidth(
            120
        )

        self.back_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        header_layout.addWidget(
            self.back_button
        )

        root_layout.addLayout(
            header_layout
        )

        # ----------------------------------------------------------
        # Message
        # ----------------------------------------------------------

        self.message_label = QLabel()

        self.message_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.message_label.setWordWrap(
            True
        )

        self.message_label.hide()

        root_layout.addWidget(
            self.message_label
        )

        # ----------------------------------------------------------
        # Actions
        # ----------------------------------------------------------

        actions_layout = QHBoxLayout()

        actions_layout.setSpacing(
            10
        )

        self.refresh_button = QPushButton(
            "تحديث"
        )

        self.refresh_button.setMinimumWidth(
            110
        )

        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.refresh_button
        )

        printer_label = QLabel(
            "الطابعة:"
        )

        actions_layout.addWidget(
            printer_label
        )

        self.printer_combo = QComboBox()

        self.printer_combo.setMinimumWidth(
            230
        )

        self.printer_combo.setAccessibleName(
            "اختيار الطابعة"
        )

        actions_layout.addWidget(
            self.printer_combo
        )

        self.refresh_printers_button = QPushButton(
            "تحديث الطابعات"
        )

        self.refresh_printers_button.setMinimumWidth(
            140
        )

        self.refresh_printers_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.refresh_printers_button
        )

        self.print_button = QPushButton(
            "طباعة الفاتورة"
        )

        self.print_button.setObjectName(
            "primaryButton"
        )

        self.print_button.setMinimumWidth(
            150
        )

        self.print_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.print_button
        )

        self.pdf_button = QPushButton(
            "حفظ PDF"
        )

        self.pdf_button.setMinimumWidth(
            130
        )

        self.pdf_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.pdf_button
        )

        actions_layout.addStretch()

        root_layout.addLayout(
            actions_layout
        )

        # ----------------------------------------------------------
        # Invoice viewer
        # ----------------------------------------------------------

        self.invoice_browser = QTextBrowser()

        self.invoice_browser.setOpenExternalLinks(
            False
        )

        self.invoice_browser.setReadOnly(
            True
        )

        self.invoice_browser.setAccessibleName(
            "محتوى الفاتورة"
        )

        root_layout.addWidget(
            self.invoice_browser,
            1,
        )

    def _connect_signals(self) -> None:
        """
        Connect screen controls.
        """

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.refresh_button.clicked.connect(
            self.refresh_invoice
        )

        self.refresh_printers_button.clicked.connect(
            self.refresh_printers
        )

        self.print_button.clicked.connect(
            self._handle_print
        )

        self.pdf_button.clicked.connect(
            self._handle_export_pdf
        )

    # ==============================================================
    # Messages
    # ==============================================================

    def _hide_message(self) -> None:
        """
        Hide the current message.
        """

        self.message_label.clear()

        self.message_label.hide()

    def _show_error(
        self,
        message: str,
    ) -> None:
        """
        Display an error message.
        """

        self.message_label.setObjectName(
            "errorLabel"
        )

        self.message_label.setStyleSheet(
            "color: #C62828; font-weight: 600;"
        )

        self.message_label.setText(
            message
        )

        self.message_label.show()

    def _show_success(
        self,
        message: str,
    ) -> None:
        """
        Display a success message.
        """

        self.message_label.setObjectName(
            "successLabel"
        )

        self.message_label.setStyleSheet(
            "color: #2E7D32; font-weight: 600;"
        )

        self.message_label.setText(
            message
        )

        self.message_label.show()

    # ==============================================================
    # Busy state
    # ==============================================================

    def _set_busy(
        self,
        busy: bool,
    ) -> None:
        """
        Disable invoice actions while an operation is running.
        """

        self.refresh_button.setEnabled(
            not busy
        )

        self.refresh_printers_button.setEnabled(
            not busy
        )

        self.print_button.setEnabled(
            not busy
            and self.printer_combo.count() > 0
        )

        self.pdf_button.setEnabled(
            not busy
        )

        self.back_button.setEnabled(
            not busy
        )

        self.printer_combo.setEnabled(
            not busy
            and self.printer_combo.count() > 0
        )

    # ==============================================================
    # Invoice loading
    # ==============================================================

    def refresh_invoice(self) -> None:
        """
        Reload the invoice and regenerate its formatted HTML.
        """

        self._hide_message()

        try:
            # First verify that the current user may access
            # the requested invoice.
            self._invoice_service.get_by_number(
                self._current_user,
                self._invoice_number,
            )

            html = (
                self._print_service
                .build_customer_receipt_html(
                    self._current_user,
                    self._invoice_number,
                )
            )

        except InvoiceNotFoundError as error:
            self.invoice_browser.clear()

            self._show_error(
                str(error)
            )

            return

        except InvoicePermissionError as error:
            self.invoice_browser.clear()

            self._show_error(
                str(error)
            )

            return

        except InvoiceServiceError:
            logger.exception(
                "Failed to load invoice details."
            )

            self.invoice_browser.clear()

            self._show_error(
                "تعذر جلب تفاصيل الفاتورة."
            )

            return

        except (
            PrintPermissionError,
            PrintServiceError,
        ):
            logger.exception(
                "Failed to build invoice display."
            )

            self.invoice_browser.clear()

            self._show_error(
                "تعذر تجهيز الفاتورة للعرض."
            )

            return

        self.invoice_browser.setHtml(
            html
        )

        self.refresh_printers()

    # ==============================================================
    # Printers
    # ==============================================================

    def refresh_printers(self) -> None:
        """
        Reload printer names available through Windows.
        """

        current_printer = (
            self.printer_combo.currentText()
        )

        self.printer_combo.clear()

        try:
            printers = (
                self._print_service
                .get_available_printers(
                    self._current_user
                )
            )

            default_printer = (
                self._print_service
                .get_default_printer_name(
                    self._current_user
                )
            )

        except PrintPermissionError as error:
            self._show_error(
                str(error)
            )

            self.print_button.setEnabled(
                False
            )

            return

        for printer_name in printers:
            self.printer_combo.addItem(
                printer_name
            )

        if self.printer_combo.count() == 0:
            self.printer_combo.setEnabled(
                False
            )

            self.print_button.setEnabled(
                False
            )

            return

        self.printer_combo.setEnabled(
            True
        )

        self.print_button.setEnabled(
            True
        )

        # Prefer the previously selected printer.
        if current_printer:
            previous_index = (
                self.printer_combo.findText(
                    current_printer
                )
            )

            if previous_index >= 0:
                self.printer_combo.setCurrentIndex(
                    previous_index
                )

                return

        # Otherwise select the Windows default printer.
        if default_printer:
            default_index = (
                self.printer_combo.findText(
                    default_printer
                )
            )

            if default_index >= 0:
                self.printer_combo.setCurrentIndex(
                    default_index
                )

    # ==============================================================
    # Printing
    # ==============================================================

    def _handle_print(self) -> None:
        """
        Print the customer invoice using the selected printer.
        """

        self._hide_message()

        printer_name = (
            self.printer_combo.currentText().strip()
        )

        if not printer_name:
            self._show_error(
                "لا توجد طابعة متاحة."
            )

            return

        self._set_busy(
            True
        )

        try:
            self._print_service.print_customer_receipt(
                actor=self._current_user,
                invoice_number=self._invoice_number,
                printer_name=printer_name,
            )

        except PrinterNotFoundError as error:
            self._show_error(
                str(error)
            )

            self.refresh_printers()

            return

        except PrintPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except PrintServiceError:
            logger.exception(
                "Failed to print customer invoice."
            )

            self._show_error(
                "تعذر طباعة الفاتورة."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._show_success(
            "تم إرسال الفاتورة إلى الطابعة."
        )

    # ==============================================================
    # PDF
    # ==============================================================

    def _handle_export_pdf(self) -> None:
        """
        Ask for an output path and export the invoice to PDF.
        """

        self._hide_message()

        default_file_name = (
            "Invoice_"
            + format_invoice_number(
                self._invoice_number
            )
            + ".pdf"
        )

        selected_path, _ = QFileDialog.getSaveFileName(
            self,
            "حفظ الفاتورة بصيغة PDF",
            default_file_name,
            "PDF Files (*.pdf)",
        )

        if not selected_path:
            return

        self._set_busy(
            True
        )

        try:
            saved_path = (
                self._print_service.export_invoice_pdf(
                    actor=self._current_user,
                    invoice_number=self._invoice_number,
                    output_path=Path(
                        selected_path
                    ),
                )
            )

        except InvalidPdfPathError as error:
            self._show_error(
                str(error)
            )

            return

        except PrintPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except PrintServiceError:
            logger.exception(
                "Failed to export invoice PDF."
            )

            self._show_error(
                "تعذر إنشاء ملف PDF للفاتورة."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._show_success(
            "تم حفظ ملف PDF بنجاح:\n"
            + str(saved_path)
        )

    # ==============================================================
    # Reuse
    # ==============================================================

    def load_invoice(
        self,
        invoice_number: int,
    ) -> None:
        """
        Reuse the same screen instance for another invoice.
        """

        if (
            isinstance(invoice_number, bool)
            or not isinstance(invoice_number, int)
            or invoice_number <= 0
        ):
            raise ValueError(
                "رقم الفاتورة غير صحيح."
            )

        self._invoice_number = invoice_number

        self.invoice_number_label.setText(
            "رقم الفاتورة: "
            + format_invoice_number(
                invoice_number
            )
        )

        self.refresh_invoice()

    def update_current_user(
        self,
        user: User,
    ) -> None:
        """
        Replace the current authenticated user.
        """

        if (
            user.account_status != "Active"
            or user.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise ValueError(
                "يجب أن يكون المستخدم نشطًا."
            )

        self._current_user = user