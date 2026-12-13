from datetime import date
from decimal import Decimal

from PySide6.QtCore import (
    QDate,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.services.report_service import (
    ReportPermissionError,
    ReportService,
    ReportServiceError,
)
from app.utils.formatters import format_money
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class ReportsScreen(QWidget):
    """
    Manager screen for system reports.

    Supported reports:
    - daily sales,
    - custom date range,
    - sales by Cashier,
    - sales by Product,
    - sales by Category.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
        report_service: ReportService | None = None,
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

        self._report_service = (
            report_service
            if report_service is not None
            else ReportService()
        )

        self._build_ui()
        self._connect_signals()

        self.refresh_current_report()

    def _build_ui(self) -> None:
        """
        Build the complete reports interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "reportsScreen"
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

        # ==========================================================
        # Header
        # ==========================================================

        header_layout = QHBoxLayout()

        self.title_label = QLabel(
            "التقارير"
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

        # ==========================================================
        # Description
        # ==========================================================

        description_label = QLabel(
            "تقارير المبيعات المكتملة. "
            "الفواتير المبطلة لا تدخل في إجمالي المبيعات، "
            "ويتم احتساب عددها بشكل مستقل في الملخصات."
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

        # ==========================================================
        # Message
        # ==========================================================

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

        # ==========================================================
        # Tabs
        # ==========================================================

        self.tabs = QTabWidget()

        self.tabs.setDocumentMode(
            False
        )

        root_layout.addWidget(
            self.tabs,
            1,
        )

        self._build_daily_tab()
        self._build_date_range_tab()
        self._build_cashier_tab()
        self._build_product_tab()
        self._build_category_tab()

    # ==============================================================
    # Shared date helpers
    # ==============================================================

    @staticmethod
    def _today_qdate() -> QDate:
        """
        Return today's date as QDate.
        """

        today = date.today()

        return QDate(
            today.year,
            today.month,
            today.day,
        )

    @staticmethod
    def _qdate_to_python(
        value: QDate,
    ) -> date:
        """
        Convert QDate to Python datetime.date.
        """

        return date(
            value.year(),
            value.month(),
            value.day(),
        )

    @staticmethod
    def _configure_date_edit(
        widget: QDateEdit,
    ) -> None:
        """
        Configure a date field for touch/mouse/keyboard use.
        """

        widget.setCalendarPopup(
            True
        )

        widget.setDisplayFormat(
            "yyyy-MM-dd"
        )

        widget.setDate(
            ReportsScreen._today_qdate()
        )

        widget.setAccessibleName(
            "اختيار التاريخ"
        )

    # ==============================================================
    # Summary card
    # ==============================================================

    @staticmethod
    def _create_summary_card(
        title: str,
        initial_value: str = "0",
    ) -> tuple[QFrame, QLabel]:
        """
        Create a reusable summary card.
        """

        frame = QFrame()

        frame.setObjectName(
            "summaryCard"
        )

        frame.setMinimumHeight(
            110
        )

        layout = QVBoxLayout(
            frame
        )

        layout.setContentsMargins(
            16,
            14,
            16,
            14,
        )

        layout.setSpacing(
            8
        )

        title_label = QLabel(
            title
        )

        title_label.setObjectName(
            "secondaryLabel"
        )

        title_label.setWordWrap(
            True
        )

        layout.addWidget(
            title_label
        )

        value_label = QLabel(
            initial_value
        )

        value_label.setStyleSheet(
            "font-size: 18pt; font-weight: 700;"
        )

        value_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        layout.addWidget(
            value_label
        )

        layout.addStretch()

        return frame, value_label

    # ==============================================================
    # Daily report
    # ==============================================================

    def _build_daily_tab(self) -> None:
        """
        Build the daily-sales report tab.
        """

        tab = QWidget()

        layout = QVBoxLayout(
            tab
        )

        layout.setContentsMargins(
            18,
            18,
            18,
            18,
        )

        layout.setSpacing(
            16
        )

        controls_layout = QHBoxLayout()

        date_label = QLabel(
            "تاريخ التقرير:"
        )

        controls_layout.addWidget(
            date_label
        )

        self.daily_date_edit = QDateEdit()

        self._configure_date_edit(
            self.daily_date_edit
        )

        controls_layout.addWidget(
            self.daily_date_edit
        )

        self.daily_refresh_button = QPushButton(
            "عرض التقرير"
        )

        self.daily_refresh_button.setObjectName(
            "primaryButton"
        )

        self.daily_refresh_button.setMinimumWidth(
            150
        )

        self.daily_refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        controls_layout.addWidget(
            self.daily_refresh_button
        )

        controls_layout.addStretch()

        layout.addLayout(
            controls_layout
        )

        summary_grid = QGridLayout()

        summary_grid.setSpacing(
            14
        )

        (
            sales_card,
            self.daily_sales_value,
        ) = self._create_summary_card(
            "إجمالي المبيعات",
            "0.00",
        )

        (
            completed_card,
            self.daily_completed_value,
        ) = self._create_summary_card(
            "الفواتير المكتملة",
            "0",
        )

        (
            voided_card,
            self.daily_voided_value,
        ) = self._create_summary_card(
            "الفواتير المبطلة",
            "0",
        )

        summary_grid.addWidget(
            sales_card,
            0,
            0,
        )

        summary_grid.addWidget(
            completed_card,
            0,
            1,
        )

        summary_grid.addWidget(
            voided_card,
            0,
            2,
        )

        summary_grid.setColumnStretch(
            0,
            1,
        )

        summary_grid.setColumnStretch(
            1,
            1,
        )

        summary_grid.setColumnStretch(
            2,
            1,
        )

        layout.addLayout(
            summary_grid
        )

        layout.addStretch()

        self.tabs.addTab(
            tab,
            "المبيعات اليومية",
        )

    # ==============================================================
    # Date-range summary
    # ==============================================================

    def _build_date_range_tab(self) -> None:
        """
        Build the custom date-range summary tab.
        """

        tab = QWidget()

        layout = QVBoxLayout(
            tab
        )

        layout.setContentsMargins(
            18,
            18,
            18,
            18,
        )

        layout.setSpacing(
            16
        )

        controls_layout = QHBoxLayout()

        start_label = QLabel(
            "من:"
        )

        controls_layout.addWidget(
            start_label
        )

        self.range_start_date_edit = QDateEdit()

        self._configure_date_edit(
            self.range_start_date_edit
        )

        controls_layout.addWidget(
            self.range_start_date_edit
        )

        end_label = QLabel(
            "إلى:"
        )

        controls_layout.addWidget(
            end_label
        )

        self.range_end_date_edit = QDateEdit()

        self._configure_date_edit(
            self.range_end_date_edit
        )

        controls_layout.addWidget(
            self.range_end_date_edit
        )

        self.range_refresh_button = QPushButton(
            "عرض التقرير"
        )

        self.range_refresh_button.setObjectName(
            "primaryButton"
        )

        self.range_refresh_button.setMinimumWidth(
            150
        )

        self.range_refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        controls_layout.addWidget(
            self.range_refresh_button
        )

        controls_layout.addStretch()

        layout.addLayout(
            controls_layout
        )

        summary_grid = QGridLayout()

        summary_grid.setSpacing(
            14
        )

        (
            sales_card,
            self.range_sales_value,
        ) = self._create_summary_card(
            "إجمالي المبيعات",
            "0.00",
        )

        (
            completed_card,
            self.range_completed_value,
        ) = self._create_summary_card(
            "الفواتير المكتملة",
            "0",
        )

        (
            voided_card,
            self.range_voided_value,
        ) = self._create_summary_card(
            "الفواتير المبطلة",
            "0",
        )

        summary_grid.addWidget(
            sales_card,
            0,
            0,
        )

        summary_grid.addWidget(
            completed_card,
            0,
            1,
        )

        summary_grid.addWidget(
            voided_card,
            0,
            2,
        )

        summary_grid.setColumnStretch(
            0,
            1,
        )

        summary_grid.setColumnStretch(
            1,
            1,
        )

        summary_grid.setColumnStretch(
            2,
            1,
        )

        layout.addLayout(
            summary_grid
        )

        layout.addStretch()

        self.tabs.addTab(
            tab,
            "فترة زمنية",
        )

    # ==============================================================
    # Cashier report
    # ==============================================================

    def _build_cashier_tab(self) -> None:
        """
        Build the sales-by-Cashier report tab.
        """

        tab = QWidget()

        layout = QVBoxLayout(
            tab
        )

        layout.setContentsMargins(
            18,
            18,
            18,
            18,
        )

        layout.setSpacing(
            14
        )

        controls_layout = QHBoxLayout()

        controls_layout.addWidget(
            QLabel("من:")
        )

        self.cashier_start_date_edit = QDateEdit()

        self._configure_date_edit(
            self.cashier_start_date_edit
        )

        controls_layout.addWidget(
            self.cashier_start_date_edit
        )

        controls_layout.addWidget(
            QLabel("إلى:")
        )

        self.cashier_end_date_edit = QDateEdit()

        self._configure_date_edit(
            self.cashier_end_date_edit
        )

        controls_layout.addWidget(
            self.cashier_end_date_edit
        )

        self.cashier_refresh_button = QPushButton(
            "عرض التقرير"
        )

        self.cashier_refresh_button.setObjectName(
            "primaryButton"
        )

        self.cashier_refresh_button.setMinimumWidth(
            150
        )

        self.cashier_refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        controls_layout.addWidget(
            self.cashier_refresh_button
        )

        controls_layout.addStretch()

        layout.addLayout(
            controls_layout
        )

        self.cashier_table = QTableWidget()

        self.cashier_table.setColumnCount(
            3
        )

        self.cashier_table.setHorizontalHeaderLabels(
            [
                "الكاشير",
                "عدد الفواتير",
                "إجمالي المبيعات",
            ]
        )

        self._configure_report_table(
            self.cashier_table
        )

        cashier_header = (
            self.cashier_table.horizontalHeader()
        )

        cashier_header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        cashier_header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        cashier_header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        layout.addWidget(
            self.cashier_table,
            1,
        )

        self.tabs.addTab(
            tab,
            "حسب الكاشير",
        )

    # ==============================================================
    # Product report
    # ==============================================================

    def _build_product_tab(self) -> None:
        """
        Build the sales-by-Product report tab.
        """

        tab = QWidget()

        layout = QVBoxLayout(
            tab
        )

        layout.setContentsMargins(
            18,
            18,
            18,
            18,
        )

        layout.setSpacing(
            14
        )

        controls_layout = QHBoxLayout()

        controls_layout.addWidget(
            QLabel("من:")
        )

        self.product_start_date_edit = QDateEdit()

        self._configure_date_edit(
            self.product_start_date_edit
        )

        controls_layout.addWidget(
            self.product_start_date_edit
        )

        controls_layout.addWidget(
            QLabel("إلى:")
        )

        self.product_end_date_edit = QDateEdit()

        self._configure_date_edit(
            self.product_end_date_edit
        )

        controls_layout.addWidget(
            self.product_end_date_edit
        )

        self.product_refresh_button = QPushButton(
            "عرض التقرير"
        )

        self.product_refresh_button.setObjectName(
            "primaryButton"
        )

        self.product_refresh_button.setMinimumWidth(
            150
        )

        self.product_refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        controls_layout.addWidget(
            self.product_refresh_button
        )

        controls_layout.addStretch()

        layout.addLayout(
            controls_layout
        )

        self.product_table = QTableWidget()

        self.product_table.setColumnCount(
            3
        )

        self.product_table.setHorizontalHeaderLabels(
            [
                "المنتج",
                "الكمية المباعة",
                "إجمالي المبيعات",
            ]
        )

        self._configure_report_table(
            self.product_table
        )

        product_header = (
            self.product_table.horizontalHeader()
        )

        product_header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        product_header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        product_header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        layout.addWidget(
            self.product_table,
            1,
        )

        self.tabs.addTab(
            tab,
            "حسب المنتج",
        )

    # ==============================================================
    # Category report
    # ==============================================================

    def _build_category_tab(self) -> None:
        """
        Build the sales-by-Category report tab.
        """

        tab = QWidget()

        layout = QVBoxLayout(
            tab
        )

        layout.setContentsMargins(
            18,
            18,
            18,
            18,
        )

        layout.setSpacing(
            14
        )

        controls_layout = QHBoxLayout()

        controls_layout.addWidget(
            QLabel("من:")
        )

        self.category_start_date_edit = QDateEdit()

        self._configure_date_edit(
            self.category_start_date_edit
        )

        controls_layout.addWidget(
            self.category_start_date_edit
        )

        controls_layout.addWidget(
            QLabel("إلى:")
        )

        self.category_end_date_edit = QDateEdit()

        self._configure_date_edit(
            self.category_end_date_edit
        )

        controls_layout.addWidget(
            self.category_end_date_edit
        )

        self.category_refresh_button = QPushButton(
            "عرض التقرير"
        )

        self.category_refresh_button.setObjectName(
            "primaryButton"
        )

        self.category_refresh_button.setMinimumWidth(
            150
        )

        self.category_refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        controls_layout.addWidget(
            self.category_refresh_button
        )

        controls_layout.addStretch()

        layout.addLayout(
            controls_layout
        )

        self.category_table = QTableWidget()

        self.category_table.setColumnCount(
            2
        )

        self.category_table.setHorizontalHeaderLabels(
            [
                "التصنيف",
                "إجمالي المبيعات",
            ]
        )

        self._configure_report_table(
            self.category_table
        )

        category_header = (
            self.category_table.horizontalHeader()
        )

        category_header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        category_header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        layout.addWidget(
            self.category_table,
            1,
        )

        self.tabs.addTab(
            tab,
            "حسب التصنيف",
        )

    # ==============================================================
    # Table configuration
    # ==============================================================

    @staticmethod
    def _configure_report_table(
        table: QTableWidget,
    ) -> None:
        """
        Configure a report table as read-only.
        """

        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        table.setAlternatingRowColors(
            True
        )

        table.verticalHeader().setVisible(
            False
        )

    # ==============================================================
    # Signals
    # ==============================================================

    def _connect_signals(self) -> None:
        """
        Connect report controls.
        """

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.daily_refresh_button.clicked.connect(
            self._load_daily_report
        )

        self.range_refresh_button.clicked.connect(
            self._load_date_range_report
        )

        self.cashier_refresh_button.clicked.connect(
            self._load_cashier_report
        )

        self.product_refresh_button.clicked.connect(
            self._load_product_report
        )

        self.category_refresh_button.clicked.connect(
            self._load_category_report
        )

        self.tabs.currentChanged.connect(
            self._handle_tab_changed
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
        Show a report error.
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

    # ==============================================================
    # Report execution helper
    # ==============================================================

    def _handle_report_exception(
        self,
        error: Exception,
    ) -> None:
        """
        Handle common report exceptions.
        """

        if isinstance(
            error,
            (
                ValidationError,
                ReportPermissionError,
            ),
        ):
            self._show_error(
                str(error)
            )

            return

        logger.exception(
            "Failed to load report."
        )

        self._show_error(
            "تعذر جلب بيانات التقرير."
        )

    # ==============================================================
    # Daily
    # ==============================================================

    def _load_daily_report(self) -> None:
        """
        Load one-day sales summary.
        """

        self._hide_message()

        report_date = self._qdate_to_python(
            self.daily_date_edit.date()
        )

        try:
            report = (
                self._report_service.get_daily_sales(
                    self._current_user,
                    report_date,
                )
            )

        except (
            ValidationError,
            ReportPermissionError,
            ReportServiceError,
        ) as error:
            self._handle_report_exception(
                error
            )

            return

        self.daily_sales_value.setText(
            format_money(
                report.get(
                    "sales_total",
                    Decimal("0.00"),
                )
            )
        )

        self.daily_completed_value.setText(
            str(
                report.get(
                    "completed_count",
                    0,
                )
            )
        )

        self.daily_voided_value.setText(
            str(
                report.get(
                    "voided_count",
                    0,
                )
            )
        )

    # ==============================================================
    # Date range
    # ==============================================================

    def _load_date_range_report(self) -> None:
        """
        Load the custom date-range summary.
        """

        self._hide_message()

        start_date = self._qdate_to_python(
            self.range_start_date_edit.date()
        )

        end_date = self._qdate_to_python(
            self.range_end_date_edit.date()
        )

        try:
            report = (
                self._report_service
                .get_date_range_sales(
                    self._current_user,
                    start_date,
                    end_date,
                )
            )

        except (
            ValidationError,
            ReportPermissionError,
            ReportServiceError,
        ) as error:
            self._handle_report_exception(
                error
            )

            return

        self.range_sales_value.setText(
            format_money(
                report.get(
                    "sales_total",
                    Decimal("0.00"),
                )
            )
        )

        self.range_completed_value.setText(
            str(
                report.get(
                    "completed_count",
                    0,
                )
            )
        )

        self.range_voided_value.setText(
            str(
                report.get(
                    "voided_count",
                    0,
                )
            )
        )

    # ==============================================================
    # Cashier
    # ==============================================================

    def _load_cashier_report(self) -> None:
        """
        Load completed sales grouped by Cashier.
        """

        self._hide_message()

        start_date = self._qdate_to_python(
            self.cashier_start_date_edit.date()
        )

        end_date = self._qdate_to_python(
            self.cashier_end_date_edit.date()
        )

        try:
            rows = (
                self._report_service
                .get_sales_by_cashier(
                    self._current_user,
                    start_date,
                    end_date,
                )
            )

        except (
            ValidationError,
            ReportPermissionError,
            ReportServiceError,
        ) as error:
            self._handle_report_exception(
                error
            )

            return

        self.cashier_table.setRowCount(
            len(rows)
        )

        for row_index, report_row in enumerate(rows):
            self.cashier_table.setRowHeight(
                row_index,
                54,
            )

            name_item = QTableWidgetItem(
                str(
                    report_row.get(
                        "employee_name",
                        "",
                    )
                )
            )

            self.cashier_table.setItem(
                row_index,
                0,
                name_item,
            )

            count_item = QTableWidgetItem(
                str(
                    report_row.get(
                        "invoice_count",
                        0,
                    )
                )
            )

            count_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.cashier_table.setItem(
                row_index,
                1,
                count_item,
            )

            total_item = QTableWidgetItem(
                format_money(
                    report_row.get(
                        "sales_total",
                        Decimal("0.00"),
                    )
                )
            )

            total_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.cashier_table.setItem(
                row_index,
                2,
                total_item,
            )

    # ==============================================================
    # Product
    # ==============================================================

    def _load_product_report(self) -> None:
        """
        Load completed sales grouped by Product.
        """

        self._hide_message()

        start_date = self._qdate_to_python(
            self.product_start_date_edit.date()
        )

        end_date = self._qdate_to_python(
            self.product_end_date_edit.date()
        )

        try:
            rows = (
                self._report_service
                .get_sales_by_product(
                    self._current_user,
                    start_date,
                    end_date,
                )
            )

        except (
            ValidationError,
            ReportPermissionError,
            ReportServiceError,
        ) as error:
            self._handle_report_exception(
                error
            )

            return

        self.product_table.setRowCount(
            len(rows)
        )

        for row_index, report_row in enumerate(rows):
            self.product_table.setRowHeight(
                row_index,
                54,
            )

            product_item = QTableWidgetItem(
                str(
                    report_row.get(
                        "product_name",
                        "",
                    )
                )
            )

            self.product_table.setItem(
                row_index,
                0,
                product_item,
            )

            quantity_item = QTableWidgetItem(
                str(
                    report_row.get(
                        "quantity_sold",
                        0,
                    )
                )
            )

            quantity_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.product_table.setItem(
                row_index,
                1,
                quantity_item,
            )

            total_item = QTableWidgetItem(
                format_money(
                    report_row.get(
                        "sales_total",
                        Decimal("0.00"),
                    )
                )
            )

            total_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.product_table.setItem(
                row_index,
                2,
                total_item,
            )

    # ==============================================================
    # Category
    # ==============================================================

    def _load_category_report(self) -> None:
        """
        Load completed sales grouped by Category.
        """

        self._hide_message()

        start_date = self._qdate_to_python(
            self.category_start_date_edit.date()
        )

        end_date = self._qdate_to_python(
            self.category_end_date_edit.date()
        )

        try:
            rows = (
                self._report_service
                .get_sales_by_category(
                    self._current_user,
                    start_date,
                    end_date,
                )
            )

        except (
            ValidationError,
            ReportPermissionError,
            ReportServiceError,
        ) as error:
            self._handle_report_exception(
                error
            )

            return

        self.category_table.setRowCount(
            len(rows)
        )

        for row_index, report_row in enumerate(rows):
            self.category_table.setRowHeight(
                row_index,
                54,
            )

            category_item = QTableWidgetItem(
                str(
                    report_row.get(
                        "category_name",
                        "",
                    )
                )
            )

            self.category_table.setItem(
                row_index,
                0,
                category_item,
            )

            total_item = QTableWidgetItem(
                format_money(
                    report_row.get(
                        "sales_total",
                        Decimal("0.00"),
                    )
                )
            )

            total_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.category_table.setItem(
                row_index,
                1,
                total_item,
            )

    # ==============================================================
    # Tab refresh
    # ==============================================================

    def _handle_tab_changed(
        self,
        index: int,
    ) -> None:
        """
        Load the report belonging to the selected tab.
        """

        self._hide_message()

        if index == 0:
            self._load_daily_report()

        elif index == 1:
            self._load_date_range_report()

        elif index == 2:
            self._load_cashier_report()

        elif index == 3:
            self._load_product_report()

        elif index == 4:
            self._load_category_report()

    def refresh_current_report(self) -> None:
        """
        Refresh only the currently selected report.
        """

        self._handle_tab_changed(
            self.tabs.currentIndex()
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