from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.services.user_service import (
    CurrentPasswordIncorrectError,
    UserPermissionError,
    UserService,
    UserServiceError,
)
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class ChangePasswordScreen(QWidget):
    """
    Screen used by an authenticated Manager or Cashier
    to change their own password.
    """

    password_changed = Signal(object)
    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
        user_service: UserService | None = None,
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

        self._current_user = current_user

        self._user_service = (
            user_service
            if user_service is not None
            else UserService()
        )

        self._build_ui()
        self._connect_signals()

        self.current_password_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the password-change interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "changePasswordScreen"
        )

        root_layout = QVBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            40,
            40,
            40,
            40,
        )

        root_layout.setSpacing(
            16
        )

        # ----------------------------------------------------------
        # Title
        # ----------------------------------------------------------

        self.title_label = QLabel(
            "تغيير كلمة المرور"
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        self.title_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        root_layout.addWidget(
            self.title_label
        )

        self.user_label = QLabel(
            f"المستخدم: {self._current_user.employee_name}"
        )

        self.user_label.setObjectName(
            "secondaryLabel"
        )

        self.user_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        root_layout.addWidget(
            self.user_label
        )

        root_layout.addSpacing(
            12
        )

        # ----------------------------------------------------------
        # Current password
        # ----------------------------------------------------------

        self.current_password_label = QLabel(
            "كلمة المرور الحالية"
        )

        root_layout.addWidget(
            self.current_password_label
        )

        self.current_password_input = QLineEdit()

        self.current_password_input.setPlaceholderText(
            "أدخل كلمة المرور الحالية"
        )

        self.current_password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.current_password_input.setAccessibleName(
            "كلمة المرور الحالية"
        )

        root_layout.addWidget(
            self.current_password_input
        )

        # ----------------------------------------------------------
        # New password
        # ----------------------------------------------------------

        self.new_password_label = QLabel(
            "كلمة المرور الجديدة"
        )

        root_layout.addWidget(
            self.new_password_label
        )

        self.new_password_input = QLineEdit()

        self.new_password_input.setPlaceholderText(
            "أدخل كلمة المرور الجديدة"
        )

        self.new_password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.new_password_input.setAccessibleName(
            "كلمة المرور الجديدة"
        )

        root_layout.addWidget(
            self.new_password_input
        )

        # ----------------------------------------------------------
        # Confirm password
        # ----------------------------------------------------------

        self.confirm_password_label = QLabel(
            "تأكيد كلمة المرور الجديدة"
        )

        root_layout.addWidget(
            self.confirm_password_label
        )

        self.confirm_password_input = QLineEdit()

        self.confirm_password_input.setPlaceholderText(
            "أعد إدخال كلمة المرور الجديدة"
        )

        self.confirm_password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.confirm_password_input.setAccessibleName(
            "تأكيد كلمة المرور الجديدة"
        )

        root_layout.addWidget(
            self.confirm_password_input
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
        # Change button
        # ----------------------------------------------------------

        self.change_button = QPushButton(
            "حفظ كلمة المرور الجديدة"
        )

        self.change_button.setObjectName(
            "primaryButton"
        )

        self.change_button.setMinimumHeight(
            56
        )

        self.change_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.change_button.setAccessibleName(
            "حفظ كلمة المرور الجديدة"
        )

        root_layout.addWidget(
            self.change_button
        )

        # ----------------------------------------------------------
        # Back button
        # ----------------------------------------------------------

        self.back_button = QPushButton(
            "رجوع"
        )

        self.back_button.setMinimumHeight(
            52
        )

        self.back_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        root_layout.addWidget(
            self.back_button
        )

        root_layout.addStretch()

    def _connect_signals(self) -> None:
        """
        Connect controls to their handlers.
        """

        self.change_button.clicked.connect(
            self._handle_change_password
        )

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.current_password_input.returnPressed.connect(
            self.new_password_input.setFocus
        )

        self.new_password_input.returnPressed.connect(
            self.confirm_password_input.setFocus
        )

        self.confirm_password_input.returnPressed.connect(
            self._handle_change_password
        )

        self.current_password_input.textChanged.connect(
            self._hide_message
        )

        self.new_password_input.textChanged.connect(
            self._hide_message
        )

        self.confirm_password_input.textChanged.connect(
            self._hide_message
        )

    def _hide_message(self) -> None:
        """
        Hide the current feedback message.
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

    def _set_busy(
        self,
        busy: bool,
    ) -> None:
        """
        Disable password controls while saving.
        """

        self.current_password_input.setEnabled(
            not busy
        )

        self.new_password_input.setEnabled(
            not busy
        )

        self.confirm_password_input.setEnabled(
            not busy
        )

        self.change_button.setEnabled(
            not busy
        )

        self.back_button.setEnabled(
            not busy
        )

        if busy:
            self.change_button.setText(
                "جارٍ حفظ كلمة المرور..."
            )
        else:
            self.change_button.setText(
                "حفظ كلمة المرور الجديدة"
            )

    def _handle_change_password(self) -> None:
        """
        Validate fields and change the authenticated
        user's own password.
        """

        self._hide_message()

        current_password = (
            self.current_password_input.text()
        )

        new_password = (
            self.new_password_input.text()
        )

        confirm_password = (
            self.confirm_password_input.text()
        )

        if (
            not current_password
            or not new_password
            or not confirm_password
        ):
            self._show_error(
                "يجب تعبئة جميع الحقول."
            )

            return

        if new_password != confirm_password:
            self._show_error(
                "كلمة المرور الجديدة وتأكيدها غير متطابقين."
            )

            self.confirm_password_input.clear()

            self.confirm_password_input.setFocus()

            return

        if new_password == current_password:
            self._show_error(
                "يجب أن تختلف كلمة المرور الجديدة "
                "عن كلمة المرور الحالية."
            )

            return

        self._set_busy(
            True
        )

        try:
            self._user_service.change_own_password(
                user=self._current_user,
                current_password=current_password,
                new_password=new_password,
            )

        except CurrentPasswordIncorrectError as error:
            self._show_error(
                str(error)
            )

            self.current_password_input.clear()

            self.current_password_input.setFocus()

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
                "Failed to change the current user's password."
            )

            self._show_error(
                "تعذر تغيير كلمة المرور."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.current_password_input.clear()
        self.new_password_input.clear()
        self.confirm_password_input.clear()

        self._show_success(
            "تم تغيير كلمة المرور بنجاح."
        )

        self.password_changed.emit(
            self._current_user
        )

    def reset_form(self) -> None:
        """
        Clear all password fields.
        """

        self.current_password_input.clear()
        self.new_password_input.clear()
        self.confirm_password_input.clear()

        self._hide_message()

        self.current_password_input.setFocus()

    def update_current_user(
        self,
        user: User,
    ) -> None:
        """
        Replace the current authenticated user object.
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

        self.user_label.setText(
            f"المستخدم: {user.employee_name}"
        )

        self.reset_form()