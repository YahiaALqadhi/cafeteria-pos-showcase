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


class AddCategoryDialog(QDialog):
    """
    Dialog used by a Manager to enter
    the name of a new category.

    The actual category creation is performed
    by CategoryService.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._build_ui()
        self._connect_signals()

        self.category_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete add-category dialog.
        """

        self.setWindowTitle(
            "إضافة تصنيف"
        )

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setModal(
            True
        )

        self.setMinimumWidth(
            450
        )

        self.setObjectName(
            "addCategoryDialog"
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
            "إضافة تصنيف جديد"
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
        # Category name
        # ----------------------------------------------------------

        category_name_label = QLabel(
            "اسم التصنيف"
        )

        layout.addWidget(
            category_name_label
        )

        self.category_name_input = QLineEdit()

        self.category_name_input.setPlaceholderText(
            "أدخل اسم التصنيف"
        )

        self.category_name_input.setClearButtonEnabled(
            True
        )

        self.category_name_input.setMaxLength(
            150
        )

        self.category_name_input.setAccessibleName(
            "اسم التصنيف"
        )

        layout.addWidget(
            self.category_name_input
        )

        # ----------------------------------------------------------
        # Information
        # ----------------------------------------------------------

        info_label = QLabel(
            "سيتم إنشاء التصنيف بحالة نشطة، "
            "ويمكن تعطيله لاحقًا من شاشة إدارة التصنيفات."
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

        self.category_name_input.returnPressed.connect(
            self._handle_accept
        )

        self.category_name_input.textChanged.connect(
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
        Validate the category name before accepting.
        """

        self._hide_error()

        try:
            validate_required_text(
                self.category_name_input.text(),
                "اسم التصنيف",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        self.accept()

    def get_category_name(self) -> str:
        """
        Return the entered category name.
        """

        return (
            self.category_name_input
            .text()
            .strip()
        )

    def get_data(self) -> dict:
        """
        Return data required by CategoryService.create().
        """

        return {
            "category_name": self.get_category_name(),
        }