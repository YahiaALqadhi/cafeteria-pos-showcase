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

from app.models.category import Category
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class EditCategoryDialog(QDialog):
    """
    Dialog used by a Manager to edit an existing category.

    The dialog allows editing:
    - category name,
    - category status.

    The actual database update is performed by CategoryService.
    """

    def __init__(
        self,
        category: Category,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if category.category_id is None:
            raise ValueError(
                "معرف التصنيف غير صحيح."
            )

        self._category = category

        self._build_ui()
        self._load_category_data()
        self._connect_signals()

        self.category_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete edit-category dialog.
        """

        self.setWindowTitle(
            "تعديل التصنيف"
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
            "editCategoryDialog"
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
            "تعديل بيانات التصنيف"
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
        # Category status
        # ----------------------------------------------------------

        category_status_label = QLabel(
            "حالة التصنيف"
        )

        layout.addWidget(
            category_status_label
        )

        self.category_status_combo = QComboBox()

        self.category_status_combo.addItem(
            "نشط",
            "Active",
        )

        self.category_status_combo.addItem(
            "غير نشط",
            "Inactive",
        )

        self.category_status_combo.setAccessibleName(
            "حالة التصنيف"
        )

        layout.addWidget(
            self.category_status_combo
        )

        # ----------------------------------------------------------
        # Information
        # ----------------------------------------------------------

        info_label = QLabel(
            "عند تعطيل التصنيف، لن تظهر منتجاته في شاشة المبيعات "
            "حتى يتم تنشيط التصنيف مرة أخرى."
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

    def _load_category_data(self) -> None:
        """
        Load the existing category data into the dialog.
        """

        self.category_name_input.setText(
            self._category.category_name
        )

        status_index = (
            self.category_status_combo.findData(
                self._category.category_status
            )
        )

        if status_index >= 0:
            self.category_status_combo.setCurrentIndex(
                status_index
            )
        else:
            self.category_status_combo.setCurrentIndex(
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

        self.category_name_input.returnPressed.connect(
            self._handle_accept
        )

        self.category_name_input.textChanged.connect(
            self._hide_error
        )

        self.category_status_combo.currentIndexChanged.connect(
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
        Validate category data before accepting.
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

        category_status = (
            self.category_status_combo.currentData()
        )

        if category_status not in {
            "Active",
            "Inactive",
        }:
            self._show_error(
                "حالة التصنيف غير صحيحة."
            )

            return

        self.accept()

    def get_category_id(self) -> int:
        """
        Return the Category_ID.
        """

        if self._category.category_id is None:
            raise ValueError(
                "معرف التصنيف غير صحيح."
            )

        return self._category.category_id

    def get_category_name(self) -> str:
        """
        Return the edited category name.
        """

        return (
            self.category_name_input
            .text()
            .strip()
        )

    def get_category_status(self) -> str:
        """
        Return Active or Inactive.
        """

        return self.category_status_combo.currentData()

    def get_data(self) -> dict:
        """
        Return data required by CategoryService.update().
        """

        return {
            "category_id": self.get_category_id(),
            "category_name": self.get_category_name(),
            "category_status": self.get_category_status(),
        }