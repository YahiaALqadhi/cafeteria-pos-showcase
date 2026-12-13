from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.invoice import Invoice
from app.models.user import User
from app.services.invoice_service import (
    InvoiceAlreadyVoidedError,
    InvoiceNotFoundError,
    InvoicePermissionError,
    InvoiceService,
    InvoiceServiceError,
)
from app.services.user_service import (
    UserPermissionError,
    UserService,
    UserServiceError,
)
from app.ui.dialogs.void_invoice_dialog import (
    VoidInvoiceDialog,
)
from app.ui.widgets import ArabicMessageBox
from app.utils.formatters import (
    format_date,
    format_invoice_number,
    format_money,
    format_time,
)
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class InvoiceManagementScreen(QWidget):
    """
    Manager screen for invoice management.

    Responsibilities:
    - display all invoices,
    - display Cashier names,
    - open invoice details,
    - void completed invoices,
    - preserve voided invoices,
    - refresh invoice data.
    """

    back_requested = Signal()

    invoice_details_requested = Signal(
        int
    )

    def __init__(
        self,
        current_user: User,
        invoice_service: InvoiceService | None = None,
        user_service: UserService | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if (
            current_user.user_type != "Manager"
            or current_user.account_status != "Active"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم مديرًا نشطًا."
            )

        self._current_user = current_user

        self._invoice_service = (
            invoice_service
            if invoice_service is not None
            else InvoiceService()
        )

        self._user_service = (
            user_service
            if user_service is not None
            else UserService()
        )

        self._invoices_by_number: dict[
            int,
            Invoice,
        ] = {}

        self._cashier_names_by_id: dict[
            int,
            str,
        ] = {}

        self._build_ui()
        self._connect_signals()

        self.refresh_invoices()

    def _build_ui(self) -> None:
        """
        Build the complete invoice-management interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "invoiceManagementScreen"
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
            16
        )

        # ----------------------------------------------------------
        # Header
        # ----------------------------------------------------------

        header_layout = QHBoxLayout()

        self.title_label = QLabel(
            "إدارة الفواتير"
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        header_layout.addWidget(
            self.title_label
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
        # Description
        # ----------------------------------------------------------

        description_label = QLabel(
            "عرض الفواتير المكتملة والمبطلة، "
            "ومراجعة تفاصيلها وإبطال الفاتورة المكتملة عند الحاجة."
        )

        description_label.setObjectName(
            "secondaryLabel"
        )

        description_label.setWordWrap(
            True
        )

        root_layout.addWidget(
            description_label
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

        self.details_button = QPushButton(
            "عرض التفاصيل"
        )

        self.details_button.setObjectName(
            "primaryButton"
        )

        self.details_button.setMinimumWidth(
            150
        )

        self.details_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.details_button.setEnabled(
            False
        )

        actions_layout.addWidget(
            self.details_button
        )

        self.void_button = QPushButton(
            "إبطال الفاتورة"
        )

        self.void_button.setObjectName(
            "dangerButton"
        )

        self.void_button.setMinimumWidth(
            150
        )

        self.void_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.void_button.setEnabled(
            False
        )

        actions_layout.addWidget(
            self.void_button
        )

        self.refresh_button = QPushButton(
            "تحديث"
        )

        self.refresh_button.setMinimumWidth(
            120
        )

        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.refresh_button
        )

        actions_layout.addStretch()

        root_layout.addLayout(
            actions_layout
        )

        # ----------------------------------------------------------
        # Invoice table
        # ----------------------------------------------------------

        self.invoices_table = QTableWidget()

        self.invoices_table.setColumnCount(
            6
        )

        self.invoices_table.setHorizontalHeaderLabels(
            [
                "رقم الفاتورة",
                "التاريخ",
                "الوقت",
                "الكاشير",
                "الحالة",
                "المبلغ المدفوع",
            ]
        )

        self.invoices_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.invoices_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.invoices_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.invoices_table.setAlternatingRowColors(
            True
        )

        self.invoices_table.verticalHeader().setVisible(
            False
        )

        header = self.invoices_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        root_layout.addWidget(
            self.invoices_table,
            1,
        )

        # ----------------------------------------------------------
        # Footer
        # ----------------------------------------------------------

        footer_label = QLabel(
            "الفاتورة المكتملة لا يتم حذفها. "
            "عند الإبطال تبقى الفاتورة وعناصرها محفوظة، "
            "ويُسجل سبب الإبطال والمدير الذي نفذ العملية."
        )

        footer_label.setObjectName(
            "secondaryLabel"
        )

        footer_label.setWordWrap(
            True
        )

        root_layout.addWidget(
            footer_label
        )

    def _connect_signals(self) -> None:
        """
        Connect screen controls.
        """

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.details_button.clicked.connect(
            self._handle_view_details
        )

        self.void_button.clicked.connect(
            self._handle_void_invoice
        )

        self.refresh_button.clicked.connect(
            self.refresh_invoices
        )

        self.invoices_table.itemSelectionChanged.connect(
            self._update_action_buttons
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
        Disable controls while an operation runs.
        """

        self.refresh_button.setEnabled(
            not busy
        )

        self.back_button.setEnabled(
            not busy
        )

        self.invoices_table.setEnabled(
            not busy
        )

        if busy:
            self.details_button.setEnabled(
                False
            )

            self.void_button.setEnabled(
                False
            )

        else:
            self._update_action_buttons()

    # ==============================================================
    # Cashiers
    # ==============================================================

    def _load_cashier_names(self) -> None:
        """
        Load Cashier names for displaying invoice owners.
        """

        cashiers = (
            self._user_service.get_cashiers(
                self._current_user
            )
        )

        self._cashier_names_by_id = {
            cashier.user_id: cashier.employee_name
            for cashier in cashiers
            if cashier.user_id is not None
        }

    # ==============================================================
    # Refresh
    # ==============================================================

    def refresh_invoices(self) -> None:
        """
        Reload all invoices and Cashier names.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            invoices = (
                self._invoice_service.get_all(
                    self._current_user
                )
            )

            self._load_cashier_names()

        except (
            InvoicePermissionError,
            UserPermissionError,
        ) as error:
            self._show_error(
                str(error)
            )

            return

        except (
            InvoiceServiceError,
            UserServiceError,
        ):
            logger.exception(
                "Failed to load invoice management data."
            )

            self._show_error(
                "تعذر جلب بيانات الفواتير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._invoices_by_number.clear()

        self.invoices_table.setRowCount(
            len(invoices)
        )

        for row, invoice in enumerate(invoices):
            if invoice.invoice_number is None:
                continue

            invoice_number = (
                invoice.invoice_number
            )

            self._invoices_by_number[
                invoice_number
            ] = invoice

            self.invoices_table.setRowHeight(
                row,
                56,
            )

            # ------------------------------------------------------
            # Invoice number
            # ------------------------------------------------------

            number_item = QTableWidgetItem(
                format_invoice_number(
                    invoice_number
                )
            )

            number_item.setData(
                Qt.ItemDataRole.UserRole,
                invoice_number,
            )

            number_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.invoices_table.setItem(
                row,
                0,
                number_item,
            )

            # ------------------------------------------------------
            # Date
            # ------------------------------------------------------

            date_item = QTableWidgetItem(
                format_date(
                    invoice.invoice_date
                )
            )

            date_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.invoices_table.setItem(
                row,
                1,
                date_item,
            )

            # ------------------------------------------------------
            # Time
            # ------------------------------------------------------

            time_item = QTableWidgetItem(
                format_time(
                    invoice.invoice_time
                )
            )

            time_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.invoices_table.setItem(
                row,
                2,
                time_item,
            )

            # ------------------------------------------------------
            # Cashier
            # ------------------------------------------------------

            cashier_name = (
                self._cashier_names_by_id.get(
                    invoice.user_id
                )
            )

            if cashier_name is None:
                cashier_name = (
                    f"مستخدم رقم {invoice.user_id}"
                )

            cashier_item = QTableWidgetItem(
                cashier_name
            )

            self.invoices_table.setItem(
                row,
                3,
                cashier_item,
            )

            # ------------------------------------------------------
            # Invoice status
            # ------------------------------------------------------

            status_text = (
                "مكتملة"
                if invoice.invoice_status == "Completed"
                else "مبطلة"
            )

            status_item = QTableWidgetItem(
                status_text
            )

            status_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.invoices_table.setItem(
                row,
                4,
                status_item,
            )

            # ------------------------------------------------------
            # Paid amount
            # ------------------------------------------------------

            paid_item = QTableWidgetItem(
                format_money(
                    invoice.paid_amount
                )
            )

            paid_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.invoices_table.setItem(
                row,
                5,
                paid_item,
            )

        self.invoices_table.clearSelection()

        self._update_action_buttons()

    # ==============================================================
    # Selection
    # ==============================================================

    def _get_selected_invoice(
        self,
    ) -> Invoice | None:
        """
        Return the currently selected invoice.
        """

        selected_rows = (
            self.invoices_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[0].row()

        item = self.invoices_table.item(
            row,
            0,
        )

        if item is None:
            return None

        invoice_number = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(
            invoice_number,
            int,
        ):
            return None

        return self._invoices_by_number.get(
            invoice_number
        )

    def _update_action_buttons(self) -> None:
        """
        Enable actions according to the selected invoice.
        """

        invoice = self._get_selected_invoice()

        table_enabled = (
            self.invoices_table.isEnabled()
        )

        has_invoice = (
            invoice is not None
        )

        self.details_button.setEnabled(
            has_invoice
            and table_enabled
        )

        can_void = (
            invoice is not None
            and invoice.invoice_status == "Completed"
            and table_enabled
        )

        self.void_button.setEnabled(
            can_void
        )

    # ==============================================================
    # Details
    # ==============================================================

    def _handle_view_details(self) -> None:
        """
        Request navigation to the selected invoice details.
        """

        self._hide_message()

        invoice = self._get_selected_invoice()

        if (
            invoice is None
            or invoice.invoice_number is None
        ):
            self._show_error(
                "يجب اختيار فاتورة أولًا."
            )

            return

        self.invoice_details_requested.emit(
            invoice.invoice_number
        )

    # ==============================================================
    # Void invoice
    # ==============================================================

    def _handle_void_invoice(self) -> None:
        """
        Void the selected completed invoice.
        """

        self._hide_message()

        invoice = self._get_selected_invoice()

        if (
            invoice is None
            or invoice.invoice_number is None
        ):
            self._show_error(
                "يجب اختيار فاتورة أولًا."
            )

            return

        if invoice.invoice_status == "Voided":
            self._show_error(
                "الفاتورة مبطلة بالفعل."
            )

            return

        dialog = VoidInvoiceDialog(
            invoice_number=invoice.invoice_number,
            parent=self,
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        confirmed = ArabicMessageBox.confirm(
            parent=self,
            title="تأكيد إبطال الفاتورة",
            message=(
                "هل أنت متأكد من إبطال الفاتورة رقم "
                f"{format_invoice_number(invoice.invoice_number)}؟\n\n"
                "ستبقى الفاتورة محفوظة ولكن ستصبح حالتها «مبطلة»."
            ),
            confirm_text="إبطال الفاتورة",
            cancel_text="إلغاء",
            destructive=True,
        )

        if not confirmed:
            return

        self._set_busy(
            True
        )

        try:
            self._invoice_service.void_invoice(
                actor=self._current_user,
                invoice_number=data[
                    "invoice_number"
                ],
                void_reason=data[
                    "void_reason"
                ],
            )

        except InvoiceAlreadyVoidedError as error:
            self._show_error(
                str(error)
            )

            return

        except InvoiceNotFoundError as error:
            self._show_error(
                str(error)
            )

            return

        except InvoicePermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except InvoiceServiceError:
            logger.exception(
                "Failed to void invoice."
            )

            self._show_error(
                "تعذر إبطال الفاتورة."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_invoices()

        self._show_success(
            "تم إبطال الفاتورة بنجاح."
        )

    # ==============================================================
    # Current user
    # ==============================================================

    def update_current_user(
        self,
        user: User,
    ) -> None:
        """
        Replace the current authenticated Manager object.
        """

        if (
            user.user_type != "Manager"
            or user.account_status != "Active"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم مديرًا نشطًا."
            )

        self._current_user = user