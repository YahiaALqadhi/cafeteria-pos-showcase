from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class AddUserDialog(QDialog):
    """
    Dialog used by a Manager to enter the data
    required for creating a new Cashier account.

    This dialog only collects and validates input.
    The actual account creation is performed by UserService.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._build_ui()
        self._connect_signals()

        self.employee_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete add-user dialog.
        """

        self.setWindowTitle(
            "إضافة كاشير"
        )

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setModal(
            True
        )

        self.setMinimumWidth(
            480
        )

        self.setObjectName(
            "addUserDialog"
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
            "إضافة حساب كاشير جديد"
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
        # Employee name
        # ----------------------------------------------------------

        employee_name_label = QLabel(
            "اسم الموظف"
        )

        layout.addWidget(
            employee_name_label
        )

        self.employee_name_input = QLineEdit()

        self.employee_name_input.setPlaceholderText(
            "أدخل اسم الموظف"
        )

        self.employee_name_input.setClearButtonEnabled(
            True
        )

        self.employee_name_input.setMaxLength(
            150
        )

        self.employee_name_input.setAccessibleName(
            "اسم الموظف"
        )

        layout.addWidget(
            self.employee_name_input
        )

        # ----------------------------------------------------------
        # Username
        # ----------------------------------------------------------

        username_label = QLabel(
            "اسم المستخدم"
        )

        layout.addWidget(
            username_label
        )

        self.username_input = QLineEdit()

        self.username_input.setPlaceholderText(
            "أدخل اسم المستخدم"
        )

        self.username_input.setClearButtonEnabled(
            True
        )

        self.username_input.setMaxLength(
            100
        )

        self.username_input.setAccessibleName(
            "اسم المستخدم"
        )

        layout.addWidget(
            self.username_input
        )

        # ----------------------------------------------------------
        # Password
        # ----------------------------------------------------------

        password_label = QLabel(
            "كلمة المرور"
        )

        layout.addWidget(
            password_label
        )

        self.password_input = QLineEdit()

        self.password_input.setPlaceholderText(
            "أدخل كلمة المرور"
        )

        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.password_input.setMaxLength(
            256
        )

        self.password_input.setAccessibleName(
            "كلمة المرور"
        )

        layout.addWidget(
            self.password_input
        )

        # ----------------------------------------------------------
        # Confirm password
        # ----------------------------------------------------------

        confirm_password_label = QLabel(
            "تأكيد كلمة المرور"
        )

        layout.addWidget(
            confirm_password_label
        )

        self.confirm_password_input = QLineEdit()

        self.confirm_password_input.setPlaceholderText(
            "أعد إدخال كلمة المرور"
        )

        self.confirm_password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.confirm_password_input.setMaxLength(
            256
        )

        self.confirm_password_input.setAccessibleName(
            "تأكيد كلمة المرور"
        )

        layout.addWidget(
            self.confirm_password_input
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

        self.save_button = QPushButton(
            "حفظ"
        )

        self.save_button.setObjectName(
            "primaryButton"
        )

        self.save_button.setMinimumWidth(
            120
        )

        self.save_button.setCursor(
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
            self.save_button,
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

        self.save_button.clicked.connect(
            self._handle_accept
        )

        self.cancel_button.clicked.connect(
            self.reject
        )

        self.employee_name_input.returnPressed.connect(
            self.username_input.setFocus
        )

        self.username_input.returnPressed.connect(
            self.password_input.setFocus
        )

        self.password_input.returnPressed.connect(
            self.confirm_password_input.setFocus
        )

        self.confirm_password_input.returnPressed.connect(
            self._handle_accept
        )

        self.employee_name_input.textChanged.connect(
            self._hide_error
        )

        self.username_input.textChanged.connect(
            self._hide_error
        )

        self.password_input.textChanged.connect(
            self._hide_error
        )

        self.confirm_password_input.textChanged.connect(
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
        Validate dialog input before accepting it.
        """

        self._hide_error()

        try:
            validate_required_text(
                self.employee_name_input.text(),
                "اسم الموظف",
            )

            validate_required_text(
                self.username_input.text(),
                "اسم المستخدم",
            )

            validate_required_text(
                self.password_input.text(),
                "كلمة المرور",
            )

            validate_required_text(
                self.confirm_password_input.text(),
                "تأكيد كلمة المرور",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        if (
            self.password_input.text()
            != self.confirm_password_input.text()
        ):
            self._show_error(
                "كلمة المرور وتأكيدها غير متطابقين."
            )

            self.confirm_password_input.clear()

            self.confirm_password_input.setFocus()

            return

        self.accept()

    def get_employee_name(self) -> str:
        """
        Return the entered employee name.
        """

        return self.employee_name_input.text().strip()

    def get_username(self) -> str:
        """
        Return the entered username.
        """

        return self.username_input.text().strip()

    def get_password(self) -> str:
        """
        Return the entered password exactly as typed.
        """

        return self.password_input.text()

    def get_data(self) -> dict:
        """
        Return all data required by UserService.create_cashier().
        """

        return {
            "employee_name": self.get_employee_name(),
            "username": self.get_username(),
            "password": self.get_password(),
        }