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

from app.models.user import User
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class ResetPasswordDialog(QDialog):
    """
    Dialog used by a Manager to reset a Cashier password.

    The Manager does not need the Cashier's current password.
    This dialog only collects and validates the new password.
    """

    def __init__(
        self,
        cashier: User,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if cashier.user_type != "Cashier":
            raise ValueError(
                "يمكن إعادة تعيين كلمة مرور حساب الكاشير فقط."
            )

        if cashier.user_id is None:
            raise ValueError(
                "معرف حساب الكاشير غير صحيح."
            )

        self._cashier = cashier

        self._build_ui()
        self._connect_signals()

        self.new_password_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete password-reset dialog.
        """

        self.setWindowTitle(
            "إعادة تعيين كلمة المرور"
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
            "resetPasswordDialog"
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
            "إعادة تعيين كلمة مرور الكاشير"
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
        # Cashier info
        # ----------------------------------------------------------

        self.cashier_name_label = QLabel(
            f"الموظف: {self._cashier.employee_name}"
        )

        self.cashier_name_label.setObjectName(
            "secondaryLabel"
        )

        self.cashier_name_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(
            self.cashier_name_label
        )

        self.username_label = QLabel(
            f"اسم المستخدم: {self._cashier.username}"
        )

        self.username_label.setObjectName(
            "secondaryLabel"
        )

        self.username_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(
            self.username_label
        )

        layout.addSpacing(
            10
        )

        # ----------------------------------------------------------
        # New password
        # ----------------------------------------------------------

        new_password_label = QLabel(
            "كلمة المرور الجديدة"
        )

        layout.addWidget(
            new_password_label
        )

        self.new_password_input = QLineEdit()

        self.new_password_input.setPlaceholderText(
            "أدخل كلمة المرور الجديدة"
        )

        self.new_password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.new_password_input.setMaxLength(
            256
        )

        self.new_password_input.setAccessibleName(
            "كلمة المرور الجديدة"
        )

        layout.addWidget(
            self.new_password_input
        )

        # ----------------------------------------------------------
        # Confirm password
        # ----------------------------------------------------------

        confirm_password_label = QLabel(
            "تأكيد كلمة المرور الجديدة"
        )

        layout.addWidget(
            confirm_password_label
        )

        self.confirm_password_input = QLineEdit()

        self.confirm_password_input.setPlaceholderText(
            "أعد إدخال كلمة المرور الجديدة"
        )

        self.confirm_password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.confirm_password_input.setMaxLength(
            256
        )

        self.confirm_password_input.setAccessibleName(
            "تأكيد كلمة المرور الجديدة"
        )

        layout.addWidget(
            self.confirm_password_input
        )

        # ----------------------------------------------------------
        # Information
        # ----------------------------------------------------------

        info_label = QLabel(
            "بعد الحفظ سيتم استبدال كلمة المرور السابقة، "
            "وسيستخدم الكاشير كلمة المرور الجديدة عند تسجيل الدخول."
        )

        info_label.setObjectName(
            "secondaryLabel"
        )

        info_label.setWordWrap(
            True
        )

        layout.addWidget(
            info_label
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
            "إعادة تعيين"
        )

        self.save_button.setObjectName(
            "primaryButton"
        )

        self.save_button.setMinimumWidth(
            150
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

        self.new_password_input.returnPressed.connect(
            self.confirm_password_input.setFocus
        )

        self.confirm_password_input.returnPressed.connect(
            self._handle_accept
        )

        self.new_password_input.textChanged.connect(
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
        Validate the new password before accepting.
        """

        self._hide_error()

        new_password = (
            self.new_password_input.text()
        )

        confirm_password = (
            self.confirm_password_input.text()
        )

        try:
            validate_required_text(
                new_password,
                "كلمة المرور الجديدة",
            )

            validate_required_text(
                confirm_password,
                "تأكيد كلمة المرور الجديدة",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        if new_password != confirm_password:
            self._show_error(
                "كلمة المرور الجديدة وتأكيدها غير متطابقين."
            )

            self.confirm_password_input.clear()

            self.confirm_password_input.setFocus()

            return

        self.accept()

    def get_user_id(self) -> int:
        """
        Return the Cashier User_ID.
        """

        if self._cashier.user_id is None:
            raise ValueError(
                "معرف حساب الكاشير غير صحيح."
            )

        return self._cashier.user_id

    def get_new_password(self) -> str:
        """
        Return the new password exactly as typed.
        """

        return self.new_password_input.text()

    def get_data(self) -> dict:
        """
        Return data required by UserService.reset_cashier_password().
        """

        return {
            "user_id": self.get_user_id(),
            "new_password": self.get_new_password(),
        }