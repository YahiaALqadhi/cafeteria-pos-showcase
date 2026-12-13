from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.services.user_service import (
    UserPermissionError,
    UserService,
    UserServiceError,
    UsernameAlreadyExistsError,
)
from app.ui.dialogs.add_user_dialog import (
    AddUserDialog,
)
from app.ui.dialogs.edit_user_dialog import (
    EditUserDialog,
)
from app.ui.dialogs.reset_password_dialog import (
    ResetPasswordDialog,
)
from app.ui.widgets import ArabicMessageBox
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class UserManagementScreen(QWidget):
    """
    Manager screen for Cashier account management.

    Responsibilities:
    - display Cashier accounts,
    - create a new Cashier,
    - edit Cashier information,
    - activate or deactivate Cashier accounts,
    - reset Cashier passwords,
    - refresh account data.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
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

        self._user_service = (
            user_service
            if user_service is not None
            else UserService()
        )

        self._cashiers_by_id: dict[int, User] = {}

        self._build_ui()
        self._connect_signals()

        self.refresh_users()

    def _build_ui(self) -> None:
        """
        Build the complete user-management interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "userManagementScreen"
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
            "إدارة المستخدمين"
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
            "إدارة حسابات الكاشير وإضافة الحسابات "
            "وتعديلها وإعادة تعيين كلمات المرور."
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
        # Action buttons
        # ----------------------------------------------------------

        actions_layout = QHBoxLayout()

        actions_layout.setSpacing(
            10
        )

        self.add_button = QPushButton(
            "إضافة كاشير"
        )

        self.add_button.setObjectName(
            "primaryButton"
        )

        self.add_button.setMinimumWidth(
            150
        )

        self.add_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.add_button
        )

        self.edit_button = QPushButton(
            "تعديل"
        )

        self.edit_button.setMinimumWidth(
            120
        )

        self.edit_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.edit_button.setEnabled(
            False
        )

        actions_layout.addWidget(
            self.edit_button
        )

        self.reset_password_button = QPushButton(
            "إعادة تعيين كلمة المرور"
        )

        self.reset_password_button.setMinimumWidth(
            210
        )

        self.reset_password_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.reset_password_button.setEnabled(
            False
        )

        actions_layout.addWidget(
            self.reset_password_button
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
        # Users table
        # ----------------------------------------------------------

        self.users_table = QTableWidget()

        self.users_table.setColumnCount(
            4
        )

        self.users_table.setHorizontalHeaderLabels(
            [
                "اسم الموظف",
                "اسم المستخدم",
                "حالة الحساب",
                "نوع المستخدم",
            ]
        )

        self.users_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.users_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.users_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.users_table.setAlternatingRowColors(
            True
        )

        self.users_table.verticalHeader().setVisible(
            False
        )

        header = self.users_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        root_layout.addWidget(
            self.users_table,
            1,
        )

        # ----------------------------------------------------------
        # Footer note
        # ----------------------------------------------------------

        footer_label = QLabel(
            "الحساب غير النشط لا يستطيع تسجيل الدخول. "
            "لا يتم حذف حسابات الكاشير من النظام."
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
        Connect screen controls to handlers.
        """

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.add_button.clicked.connect(
            self._handle_add_user
        )

        self.edit_button.clicked.connect(
            self._handle_edit_user
        )

        self.reset_password_button.clicked.connect(
            self._handle_reset_password
        )

        self.refresh_button.clicked.connect(
            self.refresh_users
        )

        self.users_table.itemSelectionChanged.connect(
            self._update_action_buttons
        )

    # ==============================================================
    # Messages
    # ==============================================================

    def _hide_message(self) -> None:
        """
        Hide the current screen message.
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
        Disable management controls while an operation runs.
        """

        self.add_button.setEnabled(
            not busy
        )

        self.refresh_button.setEnabled(
            not busy
        )

        self.back_button.setEnabled(
            not busy
        )

        self.users_table.setEnabled(
            not busy
        )

        if busy:
            self.edit_button.setEnabled(
                False
            )

            self.reset_password_button.setEnabled(
                False
            )

        else:
            self._update_action_buttons()

    # ==============================================================
    # Table loading
    # ==============================================================

    def refresh_users(self) -> None:
        """
        Reload all Cashier accounts from UserService.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            cashiers = (
                self._user_service.get_cashiers(
                    self._current_user
                )
            )

        except UserPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except UserServiceError:
            logger.exception(
                "Failed to load Cashier accounts."
            )

            self._show_error(
                "تعذر جلب حسابات الكاشير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._cashiers_by_id.clear()

        self.users_table.setRowCount(
            len(cashiers)
        )

        for row, cashier in enumerate(cashiers):
            if cashier.user_id is None:
                continue

            self._cashiers_by_id[
                cashier.user_id
            ] = cashier

            self.users_table.setRowHeight(
                row,
                54,
            )

            # ------------------------------------------------------
            # Employee name
            # ------------------------------------------------------

            employee_item = QTableWidgetItem(
                cashier.employee_name
            )

            employee_item.setData(
                Qt.ItemDataRole.UserRole,
                cashier.user_id,
            )

            self.users_table.setItem(
                row,
                0,
                employee_item,
            )

            # ------------------------------------------------------
            # Username
            # ------------------------------------------------------

            username_item = QTableWidgetItem(
                cashier.username
            )

            self.users_table.setItem(
                row,
                1,
                username_item,
            )

            # ------------------------------------------------------
            # Account status
            # ------------------------------------------------------

            status_text = (
                "نشط"
                if cashier.account_status == "Active"
                else "غير نشط"
            )

            status_item = QTableWidgetItem(
                status_text
            )

            status_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.users_table.setItem(
                row,
                2,
                status_item,
            )

            # ------------------------------------------------------
            # User type
            # ------------------------------------------------------

            user_type_item = QTableWidgetItem(
                "كاشير"
            )

            user_type_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.users_table.setItem(
                row,
                3,
                user_type_item,
            )

        self.users_table.clearSelection()

        self._update_action_buttons()

    # ==============================================================
    # Selection
    # ==============================================================

    def _get_selected_cashier(
        self,
    ) -> User | None:
        """
        Return the currently selected Cashier.
        """

        selected_rows = (
            self.users_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[0].row()

        item = self.users_table.item(
            row,
            0,
        )

        if item is None:
            return None

        user_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(user_id, int):
            return None

        return self._cashiers_by_id.get(
            user_id
        )

    def _update_action_buttons(self) -> None:
        """
        Enable edit/reset buttons only when a Cashier is selected.
        """

        has_selection = (
            self._get_selected_cashier()
            is not None
        )

        table_enabled = (
            self.users_table.isEnabled()
        )

        self.edit_button.setEnabled(
            has_selection
            and table_enabled
        )

        self.reset_password_button.setEnabled(
            has_selection
            and table_enabled
        )

    # ==============================================================
    # Add Cashier
    # ==============================================================

    def _handle_add_user(self) -> None:
        """
        Open AddUserDialog and create a new Cashier.
        """

        self._hide_message()

        dialog = AddUserDialog(
            self
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        self._set_busy(
            True
        )

        try:
            self._user_service.create_cashier(
                actor=self._current_user,
                employee_name=data[
                    "employee_name"
                ],
                username=data[
                    "username"
                ],
                password=data[
                    "password"
                ],
            )

        except UsernameAlreadyExistsError as error:
            self._show_error(
                str(error)
            )

            return

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except UserPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except UserServiceError:
            logger.exception(
                "Failed to create Cashier account."
            )

            self._show_error(
                "تعذر إنشاء حساب الكاشير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_users()

        self._show_success(
            "تم إنشاء حساب الكاشير بنجاح."
        )

    # ==============================================================
    # Edit Cashier
    # ==============================================================

    def _handle_edit_user(self) -> None:
        """
        Open EditUserDialog for the selected Cashier.
        """

        self._hide_message()

        cashier = self._get_selected_cashier()

        if cashier is None:
            self._show_error(
                "يجب اختيار حساب كاشير أولًا."
            )

            return

        dialog = EditUserDialog(
            cashier=cashier,
            parent=self,
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        self._set_busy(
            True
        )

        try:
            self._user_service.update_cashier(
                actor=self._current_user,
                user_id=data[
                    "user_id"
                ],
                employee_name=data[
                    "employee_name"
                ],
                username=data[
                    "username"
                ],
                account_status=data[
                    "account_status"
                ],
            )

        except UsernameAlreadyExistsError as error:
            self._show_error(
                str(error)
            )

            return

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except UserPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except UserServiceError:
            logger.exception(
                "Failed to update Cashier account."
            )

            self._show_error(
                "تعذر تحديث حساب الكاشير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_users()

        self._show_success(
            "تم تحديث حساب الكاشير بنجاح."
        )

    # ==============================================================
    # Reset Cashier password
    # ==============================================================

    def _handle_reset_password(self) -> None:
        """
        Reset the selected Cashier's password.
        """

        self._hide_message()

        cashier = self._get_selected_cashier()

        if cashier is None:
            self._show_error(
                "يجب اختيار حساب كاشير أولًا."
            )

            return

        dialog = ResetPasswordDialog(
            cashier=cashier,
            parent=self,
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        confirmed = ArabicMessageBox.confirm(
            parent=self,
            title="تأكيد إعادة تعيين كلمة المرور",
            message=(
                "هل تريد إعادة تعيين كلمة مرور "
                f"الكاشير «{cashier.employee_name}»؟"
            ),
            confirm_text="إعادة تعيين",
            cancel_text="إلغاء",
            destructive=False,
        )

        if not confirmed:
            return

        self._set_busy(
            True
        )

        try:
            self._user_service.reset_cashier_password(
                actor=self._current_user,
                user_id=data[
                    "user_id"
                ],
                new_password=data[
                    "new_password"
                ],
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except UserPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except UserServiceError:
            logger.exception(
                "Failed to reset Cashier password."
            )

            self._show_error(
                "تعذر إعادة تعيين كلمة مرور الكاشير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._show_success(
            "تمت إعادة تعيين كلمة مرور الكاشير بنجاح."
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