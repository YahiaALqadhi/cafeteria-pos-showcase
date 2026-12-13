from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.utils.formatters import (
    format_invoice_number,
)
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class VoidInvoiceDialog(QDialog):
    """
    Dialog used by a Manager to enter the reason
    for voiding a completed invoice.

    This dialog only collects and validates the reason.

    The actual void operation is performed by InvoiceService.
    """

    def __init__(
        self,
        invoice_number: int,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if (
            isinstance(invoice_number, bool)
            or not isinstance(invoice_number, int)
            or invoice_number <= 0
        ):
            raise ValueError(
                "رقم الفاتورة غير صحيح."
            )

        self._invoice_number = invoice_number

        self._build_ui()
        self._connect_signals()

        self.reason_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete void-invoice dialog.
        """

        self.setWindowTitle(
            "إبطال الفاتورة"
        )

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setModal(
            True
        )

        self.setMinimumWidth(
            500
        )

        self.setMinimumHeight(
            360
        )

        self.setObjectName(
            "voidInvoiceDialog"
        )

        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            24,
            24,
            24,
            24,
        )

        layout.setSpacing(
            14
        )

        # ----------------------------------------------------------
        # Title
        # ----------------------------------------------------------

        title_label = QLabel(
            "إبطال فاتورة مكتملة"
        )

        title_label.setObjectName(
            "sectionTitleLabel"
        )

        title_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(
            title_label
        )

        # ----------------------------------------------------------
        # Invoice number
        # ----------------------------------------------------------

        self.invoice_number_label = QLabel(
            "رقم الفاتورة: "
            + format_invoice_number(
                self._invoice_number
            )
        )

        self.invoice_number_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.invoice_number_label.setStyleSheet(
            "font-size: 14pt; font-weight: 700;"
        )

        layout.addWidget(
            self.invoice_number_label
        )

        # ----------------------------------------------------------
        # Warning
        # ----------------------------------------------------------

        warning_label = QLabel(
            "سيتم الاحتفاظ بالفاتورة وعناصرها في النظام، "
            "لكن ستتغير حالتها إلى «مبطلة» وسيتم تسجيل "
            "سبب الإبطال وتاريخ ووقت العملية والمدير الذي نفذها."
        )

        warning_label.setObjectName(
            "secondaryLabel"
        )

        warning_label.setWordWrap(
            True
        )

        layout.addWidget(
            warning_label
        )

        # ----------------------------------------------------------
        # Void reason
        # ----------------------------------------------------------

        reason_label = QLabel(
            "سبب الإبطال"
        )

        layout.addWidget(
            reason_label
        )

        self.reason_input = QPlainTextEdit()

        self.reason_input.setPlaceholderText(
            "أدخل سبب إبطال الفاتورة..."
        )

        self.reason_input.setMinimumHeight(
            110
        )

        self.reason_input.setAccessibleName(
            "سبب إبطال الفاتورة"
        )

        layout.addWidget(
            self.reason_input
        )

        # ----------------------------------------------------------
        # Error message
        # ----------------------------------------------------------

        self.error_label = QLabel()

        self.error_label.setObjectName(
            "errorLabel"
        )

        self.error_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.error_label.setWordWrap(
            True
        )

        self.error_label.hide()

        layout.addWidget(
            self.error_label
        )

        # ----------------------------------------------------------
        # Buttons
        # ----------------------------------------------------------

        self.button_box = QDialogButtonBox()

        self.void_button = QPushButton(
            "إبطال الفاتورة"
        )

        self.void_button.setObjectName(
            "dangerButton"
        )

        self.void_button.setMinimumWidth(
            160
        )

        self.void_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.cancel_button = QPushButton(
            "إلغاء"
        )

        self.cancel_button.setMinimumWidth(
            120
        )

        self.cancel_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.button_box.addButton(
            self.void_button,
            QDialogButtonBox.ButtonRole.AcceptRole,
        )

        self.button_box.addButton(
            self.cancel_button,
            QDialogButtonBox.ButtonRole.RejectRole,
        )

        layout.addWidget(
            self.button_box
        )

    def _connect_signals(self) -> None:
        """
        Connect dialog controls.
        """

        self.void_button.clicked.connect(
            self._handle_accept
        )

        self.cancel_button.clicked.connect(
            self.reject
        )

        self.reason_input.textChanged.connect(
            self._hide_error
        )

    def _hide_error(self) -> None:
        """
        Hide the current validation error.
        """

        self.error_label.clear()

        self.error_label.hide()

    def _show_error(
        self,
        message: str,
    ) -> None:
        """
        Display a validation error.
        """

        self.error_label.setText(
            message
        )

        self.error_label.show()

    def _handle_accept(self) -> None:
        """
        Validate the void reason before accepting.
        """

        self._hide_error()

        try:
            validate_required_text(
                self.reason_input.toPlainText(),
                "سبب الإبطال",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        self.accept()

    def get_invoice_number(self) -> int:
        """
        Return the invoice number.
        """

        return self._invoice_number

    def get_void_reason(self) -> str:
        """
        Return the entered void reason.
        """

        return (
            self.reason_input
            .toPlainText()
            .strip()
        )

    def get_data(self) -> dict:
        """
        Return data required by InvoiceService.void_invoice().
        """

        return {
            "invoice_number": self.get_invoice_number(),
            "void_reason": self.get_void_reason(),
        }