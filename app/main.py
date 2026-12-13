import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from app.config.settings import (
    APP_NAME,
    APP_VERSION,
    SCREEN_MIN_HEIGHT,
    SCREEN_MIN_WIDTH,
)
from app.models.invoice import Invoice
from app.models.user import User
from app.services.print_service import (
    PrintService,
)
from app.ui.screens import (
    BackupRestoreScreen,
    CafeteriaSettingsScreen,
    CategoryManagementScreen,
    ChangePasswordScreen,
    InvoiceDetailsScreen,
    InvoiceManagementScreen,
    LoginScreen,
    ManagerDashboardScreen,
    PosScreen,
    PreparationSectionManagementScreen,
    ProductManagementScreen,
    ReportsScreen,
    SaleSuccessScreen,
    UserManagementScreen,
)
from app.ui.styles import apply_application_style
from app.ui.widgets import ArabicMessageBox
from app.utils.logger import (
    configure_logging,
    get_logger,
)


logger = get_logger(__name__)


class CafeteriaMainWindow(QMainWindow):
    """
    Main application window.

    Responsibilities:
    - session navigation,
    - Manager/Cashier routing,
    - screen lifecycle,
    - post-sale success flow.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._current_user: User | None = None
        self._active_screen: QWidget | None = None

        self._print_service = PrintService()

        self._build_window()
        self._create_navigation_container()
        self._create_login_screen()

    # ==============================================================
    # Window
    # ==============================================================

    def _build_window(self) -> None:
        self.setWindowTitle(
            APP_NAME
        )

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setMinimumSize(
            SCREEN_MIN_WIDTH,
            SCREEN_MIN_HEIGHT,
        )

        self.resize(
            SCREEN_MIN_WIDTH,
            SCREEN_MIN_HEIGHT,
        )

        self.setObjectName(
            "cafeteriaMainWindow"
        )

    # ==============================================================
    # Navigation
    # ==============================================================

    def _create_navigation_container(self) -> None:
        self._stack = QStackedWidget()

        self._stack.setObjectName(
            "mainScreenStack"
        )

        self.setCentralWidget(
            self._stack
        )

    def _set_screen(
        self,
        screen: QWidget,
    ) -> None:
        previous_screen = self._active_screen

        if (
            previous_screen is not None
            and previous_screen is not self._login_screen
            and previous_screen is not screen
        ):
            self._stack.removeWidget(
                previous_screen
            )

            previous_screen.deleteLater()

        if self._stack.indexOf(screen) == -1:
            self._stack.addWidget(
                screen
            )

        self._stack.setCurrentWidget(
            screen
        )

        self._active_screen = screen

    # ==============================================================
    # Login
    # ==============================================================

    def _create_login_screen(self) -> None:
        self._login_screen = LoginScreen()

        self._login_screen.login_succeeded.connect(
            self._handle_login_succeeded
        )

        self._stack.addWidget(
            self._login_screen
        )

        self._stack.setCurrentWidget(
            self._login_screen
        )

        self._active_screen = (
            self._login_screen
        )

    def _show_login(self) -> None:
        previous_screen = self._active_screen

        if (
            previous_screen is not None
            and previous_screen is not self._login_screen
        ):
            self._stack.removeWidget(
                previous_screen
            )

            previous_screen.deleteLater()

        self._login_screen.reset_form()

        self._stack.setCurrentWidget(
            self._login_screen
        )

        self._active_screen = (
            self._login_screen
        )

    def _handle_login_succeeded(
        self,
        user: object,
    ) -> None:
        if not isinstance(user, User):
            logger.error(
                "LoginScreen emitted invalid user data."
            )

            ArabicMessageBox.critical(
                self,
                "خطأ",
                "تعذر بدء جلسة المستخدم.",
            )

            self._show_login()

            return

        if (
            user.account_status != "Active"
            or user.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            ArabicMessageBox.warning(
                self,
                "تعذر تسجيل الدخول",
                "البيانات غير صحيحه",
            )

            self._current_user = None

            self._show_login()

            return

        self._current_user = user

        logger.info(
            "User logged in successfully: user_id=%s role=%s",
            user.user_id,
            user.user_type,
        )

        if user.user_type == "Manager":
            self._show_manager_dashboard()

        else:
            self._show_pos()

    # ==============================================================
    # Current user
    # ==============================================================

    def _get_current_user(
        self,
    ) -> User | None:
        if self._current_user is None:
            self._show_login()
            return None

        return self._current_user

    # ==============================================================
    # Manager dashboard
    # ==============================================================

    def _show_manager_dashboard(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        if (
            user.user_type != "Manager"
            or user.account_status != "Active"
        ):
            self._handle_logout()
            return

        screen = ManagerDashboardScreen(
            user
        )

        screen.users_requested.connect(
            self._show_user_management
        )

        screen.categories_requested.connect(
            self._show_category_management
        )

        screen.products_requested.connect(
            self._show_product_management
        )

        screen.preparation_sections_requested.connect(
            self._show_preparation_section_management
        )

        screen.invoices_requested.connect(
            self._show_invoice_management
        )

        screen.reports_requested.connect(
            self._show_reports
        )

        screen.cafeteria_settings_requested.connect(
            self._show_cafeteria_settings
        )

        screen.backup_restore_requested.connect(
            self._show_backup_restore
        )

        screen.change_password_requested.connect(
            self._show_change_password
        )

        screen.logout_requested.connect(
            self._handle_logout
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # POS
    # ==============================================================

    def _show_pos(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        if (
            user.user_type != "Cashier"
            or user.account_status != "Active"
        ):
            self._handle_logout()
            return

        screen = PosScreen(
            user
        )

        screen.sale_completed.connect(
            self._handle_sale_completed
        )

        screen.change_password_requested.connect(
            self._show_change_password
        )

        screen.logout_requested.connect(
            self._handle_logout
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Sale success
    # ==============================================================

    def _handle_sale_completed(
        self,
        invoice: object,
    ) -> None:
        """
        Move to the post-sale success screen.

        Printing is not automatic.
        The Cashier explicitly chooses when to print.
        """

        user = self._get_current_user()

        if user is None:
            return

        if user.user_type != "Cashier":
            logger.warning(
                "Ignoring sale_completed from non-Cashier user."
            )

            return

        if not isinstance(invoice, Invoice):
            logger.error(
                "PosScreen emitted invalid invoice data."
            )

            ArabicMessageBox.warning(
                self,
                "خطأ",
                "تم حفظ البيع ولكن تعذر فتح شاشة نتيجة العملية.",
            )

            self._show_pos()

            return

        if (
            invoice.invoice_number is None
            or isinstance(invoice.invoice_number, bool)
            or not isinstance(invoice.invoice_number, int)
            or invoice.invoice_number <= 0
        ):
            logger.error(
                "Completed invoice has invalid invoice number."
            )

            ArabicMessageBox.warning(
                self,
                "خطأ",
                "تم حفظ البيع ولكن رقم الفاتورة غير صحيح.",
            )

            self._show_pos()

            return

        self._show_sale_success(
            invoice
        )

    def _show_sale_success(
        self,
        invoice: Invoice,
    ) -> None:
        """
        Show the post-sale success flow.
        """

        user = self._get_current_user()

        if user is None:
            return

        if user.user_type != "Cashier":
            self._handle_logout()
            return

        screen = SaleSuccessScreen(
            current_user=user,
            invoice=invoice,
            print_service=self._print_service,
        )

        screen.new_sale_requested.connect(
            self._show_pos
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Change password
    # ==============================================================

    def _show_change_password(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = ChangePasswordScreen(
            user
        )

        screen.password_changed.connect(
            self._handle_password_changed
        )

        screen.back_requested.connect(
            self._return_to_role_home
        )

        self._set_screen(
            screen
        )

    def _handle_password_changed(
        self,
        user: object,
    ) -> None:
        if isinstance(user, User):
            self._current_user = user

    def _return_to_role_home(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        if user.user_type == "Manager":
            self._show_manager_dashboard()

        elif user.user_type == "Cashier":
            self._show_pos()

        else:
            self._handle_logout()

    # ==============================================================
    # User management
    # ==============================================================

    def _show_user_management(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = UserManagementScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Categories
    # ==============================================================

    def _show_category_management(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = CategoryManagementScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Products
    # ==============================================================

    def _show_product_management(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = ProductManagementScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Preparation sections
    # ==============================================================

    def _show_preparation_section_management(
        self,
    ) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = PreparationSectionManagementScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Invoices
    # ==============================================================

    def _show_invoice_management(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = InvoiceManagementScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        screen.invoice_details_requested.connect(
            self._show_invoice_details
        )

        self._set_screen(
            screen
        )

    def _show_invoice_details(
        self,
        invoice_number: int,
    ) -> None:
        user = self._get_current_user()

        if user is None:
            return

        if (
            isinstance(invoice_number, bool)
            or not isinstance(invoice_number, int)
            or invoice_number <= 0
        ):
            ArabicMessageBox.warning(
                self,
                "خطأ",
                "رقم الفاتورة غير صحيح.",
            )

            return

        screen = InvoiceDetailsScreen(
            current_user=user,
            invoice_number=invoice_number,
        )

        if user.user_type == "Manager":
            screen.back_requested.connect(
                self._show_invoice_management
            )

        else:
            screen.back_requested.connect(
                self._show_pos
            )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Reports
    # ==============================================================

    def _show_reports(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = ReportsScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Cafeteria settings
    # ==============================================================

    def _show_cafeteria_settings(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = CafeteriaSettingsScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Backup / Restore
    # ==============================================================

    def _show_backup_restore(self) -> None:
        user = self._get_current_user()

        if user is None:
            return

        screen = BackupRestoreScreen(
            user
        )

        screen.back_requested.connect(
            self._show_manager_dashboard
        )

        self._set_screen(
            screen
        )

    # ==============================================================
    # Logout
    # ==============================================================

    def _handle_logout(self) -> None:
        if self._current_user is not None:
            logger.info(
                "User logged out: user_id=%s",
                self._current_user.user_id,
            )

        self._current_user = None

        self._show_login()


def main() -> int:
    """
    Application entry point.
    """

    configure_logging()

    logger.info(
        "Starting %s version %s.",
        APP_NAME,
        APP_VERSION,
    )

    application = QApplication(
        sys.argv
    )

    application.setApplicationName(
        APP_NAME
    )

    application.setApplicationVersion(
        APP_VERSION
    )

    application.setLayoutDirection(
        Qt.LayoutDirection.RightToLeft
    )

    apply_application_style(
        application
    )

    window = CafeteriaMainWindow()

    window.showMaximized()

    exit_code = application.exec()

    logger.info(
        "Application closed with exit code %s.",
        exit_code,
    )

    return exit_code


if __name__ == "__main__":
    raise SystemExit(
        main()
    )