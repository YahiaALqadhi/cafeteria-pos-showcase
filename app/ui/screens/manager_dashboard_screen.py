from decimal import Decimal

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.services.report_service import (
    ReportPermissionError,
    ReportService,
    ReportServiceError,
)
from app.utils.formatters import (
    format_money,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)


class ManagerDashboardScreen(QWidget):
    """
    Main dashboard displayed after a Manager logs in.

    Responsibilities:
    - display today's sales summary,
    - display quick navigation actions,
    - emit navigation signals,
    - allow refresh,
    - allow password change,
    - allow logout.
    """

    users_requested = Signal()
    categories_requested = Signal()
    products_requested = Signal()
    preparation_sections_requested = Signal()
    invoices_requested = Signal()
    reports_requested = Signal()
    cafeteria_settings_requested = Signal()
    backup_restore_requested = Signal()
    change_password_requested = Signal()
    logout_requested = Signal()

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

        self.refresh_dashboard()

    def _build_ui(self) -> None:
        """
        Build the Manager dashboard interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "managerDashboardScreen"
        )

        main_layout = QVBoxLayout(
            self
        )

        main_layout.setContentsMargins(
            24,
            24,
            24,
            24,
        )

        main_layout.setSpacing(
            18
        )

        # ----------------------------------------------------------
        # Header
        # ----------------------------------------------------------

        header_layout = QHBoxLayout()

        header_layout.setSpacing(
            12
        )

        title_container = QVBoxLayout()

        self.title_label = QLabel(
            "لوحة تحكم المدير"
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        title_container.addWidget(
            self.title_label
        )

        self.user_label = QLabel(
            f"مرحبًا، {self._current_user.employee_name}"
        )

        self.user_label.setObjectName(
            "secondaryLabel"
        )

        title_container.addWidget(
            self.user_label
        )

        header_layout.addLayout(
            title_container
        )

        header_layout.addStretch()

        self.refresh_button = QPushButton(
            "تحديث"
        )

        self.refresh_button.setMinimumWidth(
            110
        )

        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.refresh_button.setAccessibleName(
            "تحديث لوحة التحكم"
        )

        header_layout.addWidget(
            self.refresh_button
        )

        self.change_password_button = QPushButton(
            "تغيير كلمة المرور"
        )

        self.change_password_button.setMinimumWidth(
            170
        )

        self.change_password_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.change_password_button.setAccessibleName(
            "تغيير كلمة المرور"
        )

        header_layout.addWidget(
            self.change_password_button
        )

        self.logout_button = QPushButton(
            "تسجيل الخروج"
        )

        self.logout_button.setObjectName(
            "dangerButton"
        )

        self.logout_button.setMinimumWidth(
            130
        )

        self.logout_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.logout_button.setAccessibleName(
            "تسجيل الخروج"
        )

        header_layout.addWidget(
            self.logout_button
        )

        main_layout.addLayout(
            header_layout
        )

        # ----------------------------------------------------------
        # Error label
        # ----------------------------------------------------------

        self.error_label = QLabel()

        self.error_label.setObjectName(
            "errorLabel"
        )

        self.error_label.setWordWrap(
            True
        )

        self.error_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.error_label.hide()

        main_layout.addWidget(
            self.error_label
        )

        # ----------------------------------------------------------
        # Scroll area
        # ----------------------------------------------------------

        self.scroll_area = QScrollArea()

        self.scroll_area.setWidgetResizable(
            True
        )

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_content = QWidget()

        self.scroll_content.setObjectName(
            "dashboardScrollContent"
        )

        scroll_layout = QVBoxLayout(
            self.scroll_content
        )

        scroll_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        scroll_layout.setSpacing(
            24
        )

        # ----------------------------------------------------------
        # Summary section
        # ----------------------------------------------------------

        summary_title = QLabel(
            "ملخص اليوم"
        )

        summary_title.setObjectName(
            "sectionTitleLabel"
        )

        scroll_layout.addWidget(
            summary_title
        )

        summary_grid = QGridLayout()

        summary_grid.setSpacing(
            14
        )

        self.sales_card_value = QLabel(
            "0.00"
        )

        self.completed_card_value = QLabel(
            "0"
        )

        self.voided_card_value = QLabel(
            "0"
        )

        self.top_product_card_value = QLabel(
            "لا توجد مبيعات"
        )

        sales_card = self._create_summary_card(
            title="إجمالي مبيعات اليوم",
            value_label=self.sales_card_value,
        )

        completed_card = self._create_summary_card(
            title="الفواتير المكتملة",
            value_label=self.completed_card_value,
        )

        voided_card = self._create_summary_card(
            title="الفواتير المبطلة",
            value_label=self.voided_card_value,
        )

        top_product_card = self._create_summary_card(
            title="المنتج الأكثر مبيعًا",
            value_label=self.top_product_card_value,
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
            1,
            0,
        )

        summary_grid.addWidget(
            top_product_card,
            1,
            1,
        )

        summary_grid.setColumnStretch(
            0,
            1,
        )

        summary_grid.setColumnStretch(
            1,
            1,
        )

        scroll_layout.addLayout(
            summary_grid
        )

        # ----------------------------------------------------------
        # Sales comparison
        # ----------------------------------------------------------

        self.sales_comparison_frame = QFrame()

        self.sales_comparison_frame.setObjectName(
            "card"
        )

        comparison_layout = QHBoxLayout(
            self.sales_comparison_frame
        )

        comparison_layout.setContentsMargins(
            18,
            14,
            18,
            14,
        )

        comparison_title = QLabel(
            "مقارنة المبيعات باليوم السابق:"
        )

        comparison_title.setStyleSheet(
            "font-weight: 700;"
        )

        comparison_layout.addWidget(
            comparison_title
        )

        self.sales_comparison_label = QLabel(
            "لا توجد بيانات للمقارنة"
        )

        self.sales_comparison_label.setObjectName(
            "secondaryLabel"
        )

        comparison_layout.addWidget(
            self.sales_comparison_label
        )

        comparison_layout.addStretch()

        scroll_layout.addWidget(
            self.sales_comparison_frame
        )

        # ----------------------------------------------------------
        # Management section
        # ----------------------------------------------------------

        management_title = QLabel(
            "إدارة النظام"
        )

        management_title.setObjectName(
            "sectionTitleLabel"
        )

        scroll_layout.addWidget(
            management_title
        )

        management_grid = QGridLayout()

        management_grid.setSpacing(
            14
        )

        self.users_button = self._create_navigation_button(
            "إدارة المستخدمين"
        )

        self.categories_button = (
            self._create_navigation_button(
                "إدارة التصنيفات"
            )
        )

        self.products_button = (
            self._create_navigation_button(
                "إدارة المنتجات"
            )
        )

        self.sections_button = (
            self._create_navigation_button(
                "إدارة أقسام التحضير"
            )
        )

        self.invoices_button = (
            self._create_navigation_button(
                "إدارة الفواتير"
            )
        )

        self.reports_button = (
            self._create_navigation_button(
                "التقارير"
            )
        )

        self.cafeteria_settings_button = (
            self._create_navigation_button(
                "إعدادات الكافتيريا"
            )
        )

        self.backup_restore_button = (
            self._create_navigation_button(
                "النسخ الاحتياطي والاستعادة"
            )
        )

        management_grid.addWidget(
            self.users_button,
            0,
            0,
        )

        management_grid.addWidget(
            self.categories_button,
            0,
            1,
        )

        management_grid.addWidget(
            self.products_button,
            1,
            0,
        )

        management_grid.addWidget(
            self.sections_button,
            1,
            1,
        )

        management_grid.addWidget(
            self.invoices_button,
            2,
            0,
        )

        management_grid.addWidget(
            self.reports_button,
            2,
            1,
        )

        management_grid.addWidget(
            self.cafeteria_settings_button,
            3,
            0,
        )

        management_grid.addWidget(
            self.backup_restore_button,
            3,
            1,
        )

        management_grid.setColumnStretch(
            0,
            1,
        )

        management_grid.setColumnStretch(
            1,
            1,
        )

        scroll_layout.addLayout(
            management_grid
        )

        scroll_layout.addStretch()

        self.scroll_area.setWidget(
            self.scroll_content
        )

        main_layout.addWidget(
            self.scroll_area
        )

    def _create_summary_card(
        self,
        title: str,
        value_label: QLabel,
    ) -> QFrame:
        """
        Create one dashboard summary card.
        """

        card = QFrame()

        card.setObjectName(
            "summaryCard"
        )

        card.setMinimumHeight(
            130
        )

        card.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        layout = QVBoxLayout(
            card
        )

        layout.setContentsMargins(
            18,
            16,
            18,
            16,
        )

        layout.setSpacing(
            10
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

        title_label.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        title_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignAbsolute
        )

        title_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        layout.addWidget(
            title_label
        )

        value_label.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        value_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignAbsolute
        )

        value_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        value_label.setWordWrap(
            True
        )

        value_label.setStyleSheet(
            "font-size: 18pt; "
            "font-weight: 700;"
        )

        layout.addWidget(
            value_label
        )

        layout.addStretch()

        return card

    @staticmethod
    def _create_navigation_button(
        text: str,
    ) -> QPushButton:
        """
        Create a large navigation button suitable
        for touch, mouse, and keyboard use.
        """

        button = QPushButton(
            text
        )

        button.setMinimumHeight(
            72
        )

        button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        button.setAccessibleName(
            text
        )

        return button

    def _connect_signals(self) -> None:
        """
        Connect dashboard controls to navigation signals.
        """

        self.refresh_button.clicked.connect(
            self.refresh_dashboard
        )

        self.change_password_button.clicked.connect(
            self.change_password_requested.emit
        )

        self.logout_button.clicked.connect(
            self.logout_requested.emit
        )

        self.users_button.clicked.connect(
            self.users_requested.emit
        )

        self.categories_button.clicked.connect(
            self.categories_requested.emit
        )

        self.products_button.clicked.connect(
            self.products_requested.emit
        )

        self.sections_button.clicked.connect(
            self.preparation_sections_requested.emit
        )

        self.invoices_button.clicked.connect(
            self.invoices_requested.emit
        )

        self.reports_button.clicked.connect(
            self.reports_requested.emit
        )

        self.cafeteria_settings_button.clicked.connect(
            self.cafeteria_settings_requested.emit
        )

        self.backup_restore_button.clicked.connect(
            self.backup_restore_requested.emit
        )

    def _set_refresh_busy(
        self,
        busy: bool,
    ) -> None:
        """
        Update refresh-button state while data is loaded.
        """

        self.refresh_button.setEnabled(
            not busy
        )

        if busy:
            self.refresh_button.setText(
                "جارٍ التحديث..."
            )
        else:
            self.refresh_button.setText(
                "تحديث"
            )

    def _show_error(
        self,
        message: str,
    ) -> None:
        """
        Display a dashboard error.
        """

        self.error_label.setText(
            message
        )

        self.error_label.show()

    def _hide_error(self) -> None:
        """
        Hide the dashboard error area.
        """

        self.error_label.clear()

        self.error_label.hide()

    def refresh_dashboard(self) -> None:
        """
        Reload today's dashboard summary from ReportService.
        """

        self._hide_error()

        self._set_refresh_busy(
            True
        )

        try:
            summary = (
                self._report_service
                .get_dashboard_summary(
                    self._current_user
                )
            )

        except (
            ReportServiceError,
            ReportPermissionError,
        ):
            logger.exception(
                "Failed to refresh Manager dashboard."
            )

            self._show_error(
                "تعذر تحديث بيانات لوحة التحكم."
            )

            return

        finally:
            self._set_refresh_busy(
                False
            )

        self._apply_summary(
            summary
        )

    def _apply_summary(
        self,
        summary: dict,
    ) -> None:
        """
        Display dashboard report values.
        """

        sales_total = summary.get(
            "sales_total",
            Decimal("0.00"),
        )

        completed_count = summary.get(
            "completed_count",
            0,
        )

        voided_count = summary.get(
            "voided_count",
            0,
        )

        top_product = summary.get(
            "top_selling_product"
        )

        previous_sales = summary.get(
            "previous_day_sales_total",
            Decimal("0.00"),
        )

        difference = summary.get(
            "sales_difference",
            Decimal("0.00"),
        )

        change_percent = summary.get(
            "sales_change_percent"
        )

        self.sales_card_value.setText(
            format_money(
                sales_total
            )
        )

        self.completed_card_value.setText(
            str(completed_count)
        )

        self.voided_card_value.setText(
            str(voided_count)
        )

        if top_product is None:
            self.top_product_card_value.setText(
                "لا توجد مبيعات"
            )
        else:
            product_name = top_product.get(
                "product_name",
                "غير معروف",
            )

            quantity_sold = top_product.get(
                "quantity_sold",
                0,
            )

            self.top_product_card_value.setText(
                "\u200F"
                f"{product_name} - {quantity_sold}"
            )

        self._update_sales_comparison(
            current_sales=sales_total,
            previous_sales=previous_sales,
            difference=difference,
            change_percent=change_percent,
        )

    def _update_sales_comparison(
        self,
        current_sales: Decimal,
        previous_sales: Decimal,
        difference: Decimal,
        change_percent: Decimal | None,
    ) -> None:
        """
        Display the comparison between today's
        sales and the previous day's sales.
        """

        if (
            previous_sales == Decimal("0")
            and current_sales == Decimal("0")
        ):
            self.sales_comparison_label.setText(
                "لا توجد مبيعات اليوم أو في اليوم السابق."
            )

            return

        if change_percent is None:
            self.sales_comparison_label.setText(
                "مبيعات اليوم: "
                f"{format_money(current_sales)}"
                " — لم تكن هناك مبيعات في اليوم السابق."
            )

            return

        if difference > Decimal("0"):
            direction_text = "زيادة"

        elif difference < Decimal("0"):
            direction_text = "انخفاض"

        else:
            direction_text = "دون تغيير"

        absolute_difference = abs(
            difference
        )

        if difference == Decimal("0"):
            self.sales_comparison_label.setText(
                "لا يوجد تغير مقارنة باليوم السابق."
            )

            return

        self.sales_comparison_label.setText(
            f"{direction_text} بمقدار "
            f"{format_money(absolute_difference)} "
            f"({abs(change_percent):.2f}%) "
            "مقارنة باليوم السابق."
        )

    def update_current_user(
        self,
        user: User,
    ) -> None:
        """
        Refresh the local authenticated Manager object.

        Useful after operations such as changing a password.
        """

        if (
            user.user_type != "Manager"
            or user.account_status != "Active"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم مديرًا نشطًا."
            )

        self._current_user = user

        self.user_label.setText(
            f"مرحبًا، {user.employee_name}"
        )