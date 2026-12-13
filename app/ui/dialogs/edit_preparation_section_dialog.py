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

from app.models.preparation_section import PreparationSection
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


class EditPreparationSectionDialog(QDialog):
    """
    Dialog used by a Manager to edit
    an existing preparation section.

    The dialog allows editing:
    - section name,
    - section status.

    Business rules such as preventing deactivation
    while products are still assigned to the section
    are enforced by PreparationSectionService.
    """

    def __init__(
        self,
        section: PreparationSection,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if section.section_id is None:
            raise ValueError(
                "معرف قسم التحضير غير صحيح."
            )

        self._section = section

        self._build_ui()
        self._load_section_data()
        self._connect_signals()

        self.section_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete edit-preparation-section dialog.
        """

        self.setWindowTitle(
            "تعديل قسم التحضير"
        )

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setModal(
            True
        )

        self.setMinimumWidth(
            470
        )

        self.setObjectName(
            "editPreparationSectionDialog"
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
            "تعديل بيانات قسم التحضير"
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
        # Section status
        # ----------------------------------------------------------

        section_status_label = QLabel(
            "حالة قسم التحضير"
        )

        layout.addWidget(
            section_status_label
        )

        self.section_status_combo = QComboBox()

        self.section_status_combo.addItem(
            "نشط",
            "Active",
        )

        self.section_status_combo.addItem(
            "غير نشط",
            "Inactive",
        )

        self.section_status_combo.setAccessibleName(
            "حالة قسم التحضير"
        )

        layout.addWidget(
            self.section_status_combo
        )

        # ----------------------------------------------------------
        # Business-rule information
        # ----------------------------------------------------------

        info_label = QLabel(
            "لا يمكن تعطيل قسم التحضير إذا كانت هناك منتجات "
            "مرتبطة به. يجب إعادة تعيين تلك المنتجات إلى "
            "قسم تحضير آخر أولًا."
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

    def _load_section_data(self) -> None:
        """
        Load the existing section data into the dialog.
        """

        self.section_name_input.setText(
            self._section.section_name
        )

        status_index = (
            self.section_status_combo.findData(
                self._section.section_status
            )
        )

        if status_index >= 0:
            self.section_status_combo.setCurrentIndex(
                status_index
            )
        else:
            self.section_status_combo.setCurrentIndex(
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

        self.section_name_input.returnPressed.connect(
            self._handle_accept
        )

        self.section_name_input.textChanged.connect(
            self._hide_error
        )

        self.section_status_combo.currentIndexChanged.connect(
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
        Validate section data before accepting.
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

        section_status = (
            self.section_status_combo.currentData()
        )

        if section_status not in {
            "Active",
            "Inactive",
        }:
            self._show_error(
                "حالة قسم التحضير غير صحيحة."
            )

            return

        self.accept()

    def get_section_id(self) -> int:
        """
        Return the Section_ID.
        """

        if self._section.section_id is None:
            raise ValueError(
                "معرف قسم التحضير غير صحيح."
            )

        return self._section.section_id

    def get_section_name(self) -> str:
        """
        Return the edited preparation-section name.
        """

        return (
            self.section_name_input
            .text()
            .strip()
        )

    def get_section_status(self) -> str:
        """
        Return Active or Inactive.
        """

        return self.section_status_combo.currentData()

    def get_data(self) -> dict:
        """
        Return data required by
        PreparationSectionService.update().
        """

        return {
            "section_id": self.get_section_id(),
            "section_name": self.get_section_name(),
            "section_status": self.get_section_status(),
        }