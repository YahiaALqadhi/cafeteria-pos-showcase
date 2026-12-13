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


class AddPreparationSectionDialog(QDialog):
    """
    Dialog used by a Manager to enter the name
    of a new preparation section.

    The actual database operation is performed
    by PreparationSectionService.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._build_ui()
        self._connect_signals()

        self.section_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete add-preparation-section dialog.
        """

        self.setWindowTitle(
            "إضافة قسم تحضير"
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
            "addPreparationSectionDialog"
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
            "إضافة قسم تحضير جديد"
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
        # Section name
        # ----------------------------------------------------------

        section_name_label = QLabel(
            "اسم قسم التحضير"
        )

        layout.addWidget(
            section_name_label
        )

        self.section_name_input = QLineEdit()

        self.section_name_input.setPlaceholderText(
            "أدخل اسم قسم التحضير"
        )

        self.section_name_input.setClearButtonEnabled(
            True
        )

        self.section_name_input.setMaxLength(
            150
        )

        self.section_name_input.setAccessibleName(
            "اسم قسم التحضير"
        )

        layout.addWidget(
            self.section_name_input
        )

        # ----------------------------------------------------------
        # Information
        # ----------------------------------------------------------

        info_label = QLabel(
            "سيتم إنشاء قسم التحضير بحالة نشطة. "
            "يُستخدم قسم التحضير لتحديد التذكرة التي "
            "سيظهر فيها المنتج عند طباعة الطلب."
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

        self.section_name_input.returnPressed.connect(
            self._handle_accept
        )

        self.section_name_input.textChanged.connect(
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
        Validate the section name before accepting.
        """

        self._hide_error()

        try:
            validate_required_text(
                self.section_name_input.text(),
                "اسم قسم التحضير",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        self.accept()

    def get_section_name(self) -> str:
        """
        Return the entered preparation-section name.
        """

        return (
            self.section_name_input
            .text()
            .strip()
        )

    def get_data(self) -> dict:
        """
        Return data required by
        PreparationSectionService.create().
        """

        return {
            "section_name": self.get_section_name(),
        }