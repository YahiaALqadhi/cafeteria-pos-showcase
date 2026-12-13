from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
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


class EditUserDialog(QDialog):
    """
    Dialog used by a Manager to edit an existing Cashier account.

    The dialog allows editing:
    - employee name,
    - username,
    - account status.

    Password changes are handled by a separate dialog.
    """

    def __init__(
        self,
        cashier: User,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if cashier.user_type != "Cashier":
            raise ValueError(
                "يمكن تعديل حسابات الكاشير فقط من هذه النافذة."
            )

        if cashier.user_id is None:
            raise ValueError(
                "معرف حساب الكاشير غير صحيح."
            )

        self._cashier = cashier

        self._build_ui()
        self._load_user_data()
        self._connect_signals()

        self.employee_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete edit-user dialog.
        """

        self.setWindowTitle(
            "تعديل حساب الكاشير"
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
            "editUserDialog"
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
            "تعديل بيانات حساب الكاشير"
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
        # Account status
        # ----------------------------------------------------------

        account_status_label = QLabel(
            "حالة الحساب"
        )

        layout.addWidget(
            account_status_label
        )

        self.account_status_combo = QComboBox()

        self.account_status_combo.addItem(
            "نشط",
            "Active",
        )

        self.account_status_combo.addItem(
            "غير نشط",
            "Inactive",
        )

        self.account_status_combo.setAccessibleName(
            "حالة الحساب"
        )

        layout.addWidget(
            self.account_status_combo
        )

        # ----------------------------------------------------------
        # Information
        # ----------------------------------------------------------

        info_label = QLabel(
            "عند جعل الحساب غير نشط، لن يتمكن الكاشير "
            "من تسجيل الدخول إلى النظام."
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
            "حفظ التعديلات"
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

    def _load_user_data(self) -> None:
        """
        Load the existing Cashier data into the dialog.
        """

        self.employee_name_input.setText(
            self._cashier.employee_name
        )

        self.username_input.setText(
            self._cashier.username
        )

        status_index = (
            self.account_status_combo.findData(
                self._cashier.account_status
            )
        )

        if status_index >= 0:
            self.account_status_combo.setCurrentIndex(
                status_index
            )
        else:
            self.account_status_combo.setCurrentIndex(
                0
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
            self._handle_accept
        )

        self.employee_name_input.textChanged.connect(
            self._hide_error
        )

        self.username_input.textChanged.connect(
            self._hide_error
        )

        self.account_status_combo.currentIndexChanged.connect(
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
        Validate the edited data before accepting.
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

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        account_status = (
            self.account_status_combo.currentData()
        )

        if account_status not in {
            "Active",
            "Inactive",
        }:
            self._show_error(
                "حالة الحساب غير صحيحة."
            )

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

    def get_employee_name(self) -> str:
        """
        Return the edited employee name.
        """

        return (
            self.employee_name_input
            .text()
            .strip()
        )

    def get_username(self) -> str:
        """
        Return the edited username.
        """

        return (
            self.username_input
            .text()
            .strip()
        )

    def get_account_status(self) -> str:
        """
        Return Active or Inactive.
        """

        return self.account_status_combo.currentData()

    def get_data(self) -> dict:
        """
        Return all data required by UserService.update_cashier().
        """

        return {
            "user_id": self.get_user_id(),
            "employee_name": self.get_employee_name(),
            "username": self.get_username(),
            "account_status": self.get_account_status(),
        }