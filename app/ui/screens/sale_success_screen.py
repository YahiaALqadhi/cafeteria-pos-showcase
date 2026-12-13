from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.models.invoice import Invoice
from app.models.user import User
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


class SaleSuccessScreen(QWidget):
    """
    Screen shown immediately after a Cashier completes a sale.

    Responsibilities:
    - confirm that the sale was completed successfully,
    - display the generated invoice number,
    - print the customer receipt and preparation tickets,
    - export the customer invoice to PDF,
    - start a new sale.
    """

    new_sale_requested = Signal()

    def __init__(
        self,
        current_user: User,
        invoice: Invoice,
        print_service: PrintService | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if (
            current_user.account_status != "Active"
            or current_user.user_type != "Cashier"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم كاشير نشطًا."
            )

        if (
            invoice.invoice_number is None
            or isinstance(invoice.invoice_number, bool)
            or not isinstance(invoice.invoice_number, int)
            or invoice.invoice_number <= 0
        ):
            raise ValueError(
                "رقم الفاتورة غير صحيح."
            )

        self._current_user = current_user
        self._invoice = invoice

        self._print_service = (
            print_service
            if print_service is not None
            else PrintService()
        )

        self._build_ui()
        self._connect_signals()

        self.refresh_printers()

    # ==============================================================
    # UI
    # ==============================================================

    def _build_ui(self) -> None:
        """
        Build the sale-success interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "saleSuccessScreen"
        )

        root_layout = QVBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            40,
            32,
            40,
            32,
        )

        root_layout.setSpacing(
            22
        )

        root_layout.addStretch()

        # ==========================================================
        # Success card
        # ==========================================================

        self.success_card = QFrame()

        self.success_card.setObjectName(
            "summaryCard"
        )

        self.success_card.setMaximumWidth(
            850
        )

        card_layout = QVBoxLayout(
            self.success_card
        )

        card_layout.setContentsMargins(
            40,
            36,
            40,
            36,
        )

        card_layout.setSpacing(
            22
        )

        # ----------------------------------------------------------
        # Success heading
        # ----------------------------------------------------------

        self.success_label = QLabel(
            "تمت عملية البيع بنجاح"
        )

        self.success_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.success_label.setStyleSheet(
            """
            QLabel {
                font-size: 24pt;
                font-weight: 700;
                color: #2E7D32;
            }
            """
        )

        card_layout.addWidget(
            self.success_label
        )

        # ----------------------------------------------------------
        # Invoice number
        # ----------------------------------------------------------

        invoice_caption = QLabel(
            "رقم الفاتورة"
        )

        invoice_caption.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        invoice_caption.setObjectName(
            "secondaryLabel"
        )

        card_layout.addWidget(
            invoice_caption
        )

        self.invoice_number_label = QLabel(
            format_invoice_number(
                self._invoice.invoice_number
            )
        )

        self.invoice_number_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.invoice_number_label.setStyleSheet(
            """
            QLabel {
                font-size: 32pt;
                font-weight: 800;
            }
            """
        )

        card_layout.addWidget(
            self.invoice_number_label
        )

        # ----------------------------------------------------------
        # Message area
        # ----------------------------------------------------------

        self.message_label = QLabel()

        self.message_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.message_label.setWordWrap(
            True
        )

        self.message_label.hide()

        card_layout.addWidget(
            self.message_label
        )

        # ----------------------------------------------------------
        # Printer
        # ----------------------------------------------------------

        printer_caption = QLabel(
            "طابعة المخرجات"
        )

        printer_caption.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )

        card_layout.addWidget(
            printer_caption
        )

        printer_layout = QHBoxLayout()

        printer_layout.setSpacing(
            10
        )

        self.printer_combo = QComboBox()

        self.printer_combo.setMinimumHeight(
            52
        )

        self.printer_combo.setAccessibleName(
            "اختيار طابعة المخرجات"
        )

        printer_layout.addWidget(
            self.printer_combo,
            1,
        )

        self.refresh_printers_button = QPushButton(
            "تحديث الطابعات"
        )

        self.refresh_printers_button.setMinimumWidth(
            150
        )

        self.refresh_printers_button.setMinimumHeight(
            52
        )

        self.refresh_printers_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        printer_layout.addWidget(
            self.refresh_printers_button
        )

        card_layout.addLayout(
            printer_layout
        )

        # ----------------------------------------------------------
        # Main actions
        # ----------------------------------------------------------

        actions_layout = QHBoxLayout()

        actions_layout.setSpacing(
            14
        )

        self.print_outputs_button = QPushButton(
            "طباعة المخرجات"
        )

        self.print_outputs_button.setObjectName(
            "primaryButton"
        )

        self.print_outputs_button.setMinimumHeight(
            64
        )

        self.print_outputs_button.setMinimumWidth(
            190
        )

        self.print_outputs_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.print_outputs_button
        )

        self.pdf_button = QPushButton(
            "حفظ الفاتورة PDF"
        )

        self.pdf_button.setMinimumHeight(
            64
        )

        self.pdf_button.setMinimumWidth(
            190
        )

        self.pdf_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.pdf_button
        )

        self.new_sale_button = QPushButton(
            "طلب جديد"
        )

        self.new_sale_button.setObjectName(
            "successButton"
        )

        self.new_sale_button.setMinimumHeight(
            64
        )

        self.new_sale_button.setMinimumWidth(
            190
        )

        self.new_sale_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.new_sale_button
        )

        card_layout.addLayout(
            actions_layout
        )

        # ----------------------------------------------------------
        # Hint
        # ----------------------------------------------------------

        hint_label = QLabel(
            "طباعة المخرجات تطبع فاتورة العميل "
            "وتذاكر أقسام التحضير الخاصة بهذا الطلب."
        )

        hint_label.setObjectName(
            "secondaryLabel"
        )

        hint_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        hint_label.setWordWrap(
            True
        )

        card_layout.addWidget(
            hint_label
        )

        # ==========================================================
        # Center card
        # ==========================================================

        center_layout = QHBoxLayout()

        center_layout.addStretch()

        center_layout.addWidget(
            self.success_card,
            1,
        )

        center_layout.addStretch()

        root_layout.addLayout(
            center_layout
        )

        root_layout.addStretch()

    # ==============================================================
    # Signals
    # ==============================================================

    def _connect_signals(self) -> None:
        self.refresh_printers_button.clicked.connect(
            self.refresh_printers
        )

        self.print_outputs_button.clicked.connect(
            self._handle_print_outputs
        )

        self.pdf_button.clicked.connect(
            self._handle_export_pdf
        )

        self.new_sale_button.clicked.connect(
            self.new_sale_requested.emit
        )

    # ==============================================================
    # Messages
    # ==============================================================

    def _hide_message(self) -> None:
        self.message_label.clear()
        self.message_label.hide()

    def _show_error(
        self,
        message: str,
    ) -> None:
        self.message_label.setStyleSheet(
            "color: #C62828; font-weight: 700;"
        )

        self.message_label.setText(
            message
        )

        self.message_label.show()

    def _show_success(
        self,
        message: str,
    ) -> None:
        self.message_label.setStyleSheet(
            "color: #2E7D32; font-weight: 700;"
        )

        self.message_label.setText(
            message
        )

        self.message_label.show()

    # ==============================================================
    # Busy
    # ==============================================================

    def _set_busy(
        self,
        busy: bool,
    ) -> None:
        self.printer_combo.setEnabled(
            not busy
            and self.printer_combo.count() > 0
        )

        self.refresh_printers_button.setEnabled(
            not busy
        )

        self.print_outputs_button.setEnabled(
            not busy
            and self.printer_combo.count() > 0
        )

        self.pdf_button.setEnabled(
            not busy
        )

        self.new_sale_button.setEnabled(
            not busy
        )

    # ==============================================================
    # Printers
    # ==============================================================

    def refresh_printers(self) -> None:
        """
        Refresh printers available through Windows.
        """

        self._hide_message()

        previous_printer = (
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

            self.print_outputs_button.setEnabled(
                False
            )

            return

        except PrintServiceError:
            logger.exception(
                "Failed to load printers after sale."
            )

            self._show_error(
                "تعذر جلب الطابعات المتاحة."
            )

            self.print_outputs_button.setEnabled(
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

            self.print_outputs_button.setEnabled(
                False
            )

            self._show_error(
                "لا توجد طابعة متاحة حاليًا."
            )

            return

        self.printer_combo.setEnabled(
            True
        )

        self.print_outputs_button.setEnabled(
            True
        )

        if previous_printer:
            index = self.printer_combo.findText(
                previous_printer
            )

            if index >= 0:
                self.printer_combo.setCurrentIndex(
                    index
                )

                return

        if default_printer:
            index = self.printer_combo.findText(
                default_printer
            )

            if index >= 0:
                self.printer_combo.setCurrentIndex(
                    index
                )

    # ==============================================================
    # Print outputs
    # ==============================================================

    def _handle_print_outputs(self) -> None:
        """
        Print:
        - customer receipt,
        - preparation section tickets.
        """

        self._hide_message()

        printer_name = (
            self.printer_combo.currentText().strip()
        )

        if not printer_name:
            self._show_error(
                "يجب اختيار طابعة."
            )

            return

        self._set_busy(
            True
        )

        try:
            self._print_service.print_invoice_package(
                actor=self._current_user,
                invoice_number=self._invoice.invoice_number,
                printer_name=printer_name,
            )

        except PrinterNotFoundError as error:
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
                "Failed to print outputs for invoice %s.",
                self._invoice.invoice_number,
            )

            self._show_error(
                "تعذر طباعة المخرجات."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._show_success(
            "تم إرسال فاتورة العميل وتذاكر التحضير إلى الطابعة."
        )

    # ==============================================================
    # PDF
    # ==============================================================

    def _handle_export_pdf(self) -> None:
        """
        Save the customer invoice as PDF.
        """

        self._hide_message()

        default_file_name = (
            "Invoice_"
            + format_invoice_number(
                self._invoice.invoice_number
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
                    invoice_number=self._invoice.invoice_number,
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
                "Failed to export invoice %s to PDF.",
                self._invoice.invoice_number,
            )

            self._show_error(
                "تعذر إنشاء ملف PDF."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._show_success(
            "تم حفظ الفاتورة بصيغة PDF بنجاح:\n"
            + str(saved_path)
        )