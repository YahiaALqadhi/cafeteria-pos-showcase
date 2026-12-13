from decimal import Decimal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.models.category import Category
from app.models.preparation_section import PreparationSection
from app.utils.validators import (
    ValidationError,
    parse_positive_decimal,
    validate_required_text,
)


class AddProductDialog(QDialog):
    """
    Dialog used by a Manager to enter data
    for creating a new product.

    The form content is scrollable while the Save/Cancel
    buttons remain permanently visible at the bottom.
    """

    def __init__(
        self,
        categories: list[Category],
        sections: list[PreparationSection],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._categories = [
            category
            for category in categories
            if (
                category.category_id is not None
                and category.category_status == "Active"
            )
        ]

        self._sections = [
            section
            for section in sections
            if (
                section.section_id is not None
                and section.section_status == "Active"
            )
        ]

        self._build_ui()
        self._load_reference_data()
        self._connect_signals()
        self._update_save_state()

        self.product_name_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build a responsive, scrollable add-product dialog.
        """

        self.setWindowTitle(
            "إضافة منتج"
        )

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setModal(
            True
        )

        # ----------------------------------------------------------
        # Window behavior
        # ----------------------------------------------------------

        self.setMinimumSize(
            480,
            500,
        )

        self.resize(
            620,
            680,
        )

        self.setSizeGripEnabled(
            True
        )

        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )

        self.setObjectName(
            "addProductDialog"
        )

        # ==========================================================
        # Main layout
        # ==========================================================

        main_layout = QVBoxLayout(
            self
        )

        main_layout.setContentsMargins(
            18,
            18,
            18,
            18,
        )

        main_layout.setSpacing(
            12
        )

        # ==========================================================
        # Scroll area
        # ==========================================================

        self.scroll_area = QScrollArea()

        self.scroll_area.setWidgetResizable(
            True
        )

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.setFrameShape(
            QScrollArea.Shape.NoFrame
        )

        self.scroll_area.setObjectName(
            "productDialogScrollArea"
        )

        form_widget = QWidget()

        form_widget.setObjectName(
            "productDialogContent"
        )

        form_layout = QVBoxLayout(
            form_widget
        )

        form_layout.setContentsMargins(
            12,
            8,
            12,
            16,
        )

        form_layout.setSpacing(
            14
        )

        # ----------------------------------------------------------
        # Title
        # ----------------------------------------------------------

        title_label = QLabel(
            "إضافة منتج جديد"
        )

        title_label.setObjectName(
            "sectionTitleLabel"
        )

        title_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        form_layout.addWidget(
            title_label
        )

        # ----------------------------------------------------------
        # Product name
        # ----------------------------------------------------------

        product_name_label = QLabel(
            "اسم المنتج"
        )

        form_layout.addWidget(
            product_name_label
        )

        self.product_name_input = QLineEdit()

        self.product_name_input.setPlaceholderText(
            "أدخل اسم المنتج"
        )

        self.product_name_input.setClearButtonEnabled(
            True
        )

        self.product_name_input.setMaxLength(
            150
        )

        self.product_name_input.setAccessibleName(
            "اسم المنتج"
        )

        form_layout.addWidget(
            self.product_name_input
        )

        # ----------------------------------------------------------
        # Price
        # ----------------------------------------------------------

        product_price_label = QLabel(
            "سعر المنتج"
        )

        form_layout.addWidget(
            product_price_label
        )

        self.product_price_input = QLineEdit()

        self.product_price_input.setPlaceholderText(
            "مثال: 250.00"
        )

        self.product_price_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.product_price_input.setAccessibleName(
            "سعر المنتج"
        )

        form_layout.addWidget(
            self.product_price_input
        )

        # ----------------------------------------------------------
        # Category
        # ----------------------------------------------------------

        category_label = QLabel(
            "التصنيف"
        )

        form_layout.addWidget(
            category_label
        )

        self.category_combo = QComboBox()

        self.category_combo.setAccessibleName(
            "التصنيف"
        )

        form_layout.addWidget(
            self.category_combo
        )

        # ----------------------------------------------------------
        # Preparation section
        # ----------------------------------------------------------

        section_label = QLabel(
            "قسم التحضير"
        )

        form_layout.addWidget(
            section_label
        )

        self.section_combo = QComboBox()

        self.section_combo.setAccessibleName(
            "قسم التحضير"
        )

        form_layout.addWidget(
            self.section_combo
        )

        # ----------------------------------------------------------
        # Availability
        # ----------------------------------------------------------

        availability_label = QLabel(
            "حالة التوفر"
        )

        form_layout.addWidget(
            availability_label
        )

        self.availability_combo = QComboBox()

        self.availability_combo.addItem(
            "متاح",
            "Available",
        )

        self.availability_combo.addItem(
            "غير متاح",
            "Unavailable",
        )

        self.availability_combo.setAccessibleName(
            "حالة توفر المنتج"
        )

        form_layout.addWidget(
            self.availability_combo
        )

        # ----------------------------------------------------------
        # Information
        # ----------------------------------------------------------

        info_label = QLabel(
            "سيتم إنشاء المنتج بحالة نشطة. "
            "يجب أن يكون السعر أكبر من صفر، "
            "ويجب اختيار تصنيف وقسم تحضير نشطين."
        )

        info_label.setObjectName(
            "secondaryLabel"
        )

        info_label.setWordWrap(
            True
        )

        form_layout.addWidget(
            info_label
        )

        # ----------------------------------------------------------
        # Error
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

        form_layout.addWidget(
            self.error_label
        )

        form_layout.addStretch()

        self.scroll_area.setWidget(
            form_widget
        )

        main_layout.addWidget(
            self.scroll_area,
            1,
        )

        # ==========================================================
        # Fixed bottom buttons
        # ==========================================================

        self.button_box = QDialogButtonBox()

        self.save_button = QPushButton(
            "حفظ"
        )

        self.save_button.setObjectName(
            "primaryButton"
        )

        self.save_button.setMinimumWidth(
            140
        )

        self.save_button.setMinimumHeight(
            52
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

        self.cancel_button.setMinimumHeight(
            52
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

        main_layout.addWidget(
            self.button_box
        )

    def _load_reference_data(self) -> None:
        """
        Load active categories and preparation sections.
        """

        self.category_combo.clear()

        for category in self._categories:
            self.category_combo.addItem(
                category.category_name,
                category.category_id,
            )

        self.section_combo.clear()

        for section in self._sections:
            self.section_combo.addItem(
                section.section_name,
                section.section_id,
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

        self.product_name_input.returnPressed.connect(
            self.product_price_input.setFocus
        )

        self.product_price_input.returnPressed.connect(
            self._handle_accept
        )

        self.product_name_input.textChanged.connect(
            self._hide_error
        )

        self.product_price_input.textChanged.connect(
            self._hide_error
        )

        self.category_combo.currentIndexChanged.connect(
            self._hide_error
        )

        self.section_combo.currentIndexChanged.connect(
            self._hide_error
        )

        self.availability_combo.currentIndexChanged.connect(
            self._hide_error
        )

    def _update_save_state(self) -> None:
        """
        Disable saving when required reference data is unavailable.
        """

        has_categories = (
            self.category_combo.count() > 0
        )

        has_sections = (
            self.section_combo.count() > 0
        )

        can_save = (
            has_categories
            and has_sections
        )

        self.save_button.setEnabled(
            can_save
        )

        if not has_categories:
            self._show_error(
                "لا يوجد تصنيف نشط. "
                "يجب إضافة أو تنشيط تصنيف أولًا."
            )

        elif not has_sections:
            self._show_error(
                "لا يوجد قسم تحضير نشط. "
                "يجب إضافة أو تنشيط قسم تحضير أولًا."
            )

    def _hide_error(self) -> None:
        self.error_label.clear()
        self.error_label.hide()

    def _show_error(
        self,
        message: str,
    ) -> None:
        self.error_label.setText(
            message
        )

        self.error_label.show()

    def _handle_accept(self) -> None:
        """
        Validate the entered data before closing.
        """

        self._hide_error()

        try:
            validate_required_text(
                self.product_name_input.text(),
                "اسم المنتج",
            )

            parse_positive_decimal(
                self.product_price_input.text(),
                "سعر المنتج",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        category_id = (
            self.category_combo.currentData()
        )

        if not isinstance(category_id, int):
            self._show_error(
                "يجب اختيار تصنيف صحيح."
            )
            return

        section_id = (
            self.section_combo.currentData()
        )

        if not isinstance(section_id, int):
            self._show_error(
                "يجب اختيار قسم تحضير صحيح."
            )
            return

        availability_status = (
            self.availability_combo.currentData()
        )

        if availability_status not in {
            "Available",
            "Unavailable",
        }:
            self._show_error(
                "حالة توفر المنتج غير صحيحة."
            )
            return

        self.accept()

    def get_product_name(self) -> str:
        return (
            self.product_name_input
            .text()
            .strip()
        )

    def get_product_price(self) -> Decimal:
        return parse_positive_decimal(
            self.product_price_input.text(),
            "سعر المنتج",
        )

    def get_category_id(self) -> int:
        category_id = (
            self.category_combo.currentData()
        )

        if not isinstance(category_id, int):
            raise ValidationError(
                "يجب اختيار تصنيف صحيح."
            )

        return category_id

    def get_section_id(self) -> int:
        section_id = (
            self.section_combo.currentData()
        )

        if not isinstance(section_id, int):
            raise ValidationError(
                "يجب اختيار قسم تحضير صحيح."
            )

        return section_id

    def get_availability_status(self) -> str:
        availability_status = (
            self.availability_combo.currentData()
        )

        if availability_status not in {
            "Available",
            "Unavailable",
        }:
            raise ValidationError(
                "حالة توفر المنتج غير صحيحة."
            )

        return availability_status

    def get_data(self) -> dict:
        return {
            "product_name": self.get_product_name(),
            "product_price": self.get_product_price(),
            "availability_status": (
                self.get_availability_status()
            ),
            "category_id": self.get_category_id(),
            "section_id": self.get_section_id(),
        }