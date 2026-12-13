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

from app.models.category import Category
from app.models.preparation_section import PreparationSection
from app.models.product import Product
from app.models.user import User
from app.services.category_service import (
    CategoryPermissionError,
    CategoryService,
    CategoryServiceError,
)
from app.services.preparation_section_service import (
    PreparationSectionPermissionError,
    PreparationSectionService,
    PreparationSectionServiceError,
)
from app.services.product_service import (
    ProductNameAlreadyExistsError,
    ProductPermissionError,
    ProductService,
    ProductServiceError,
)
from app.ui.dialogs.add_product_dialog import (
    AddProductDialog,
)
from app.ui.dialogs.edit_product_dialog import (
    EditProductDialog,
)
from app.utils.formatters import format_money
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class ProductManagementScreen(QWidget):
    """
    Manager screen for product management.

    Responsibilities:
    - display all products,
    - display category and preparation-section names,
    - add products,
    - edit products,
    - manage product status and availability,
    - refresh product data.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
        product_service: ProductService | None = None,
        category_service: CategoryService | None = None,
        section_service: PreparationSectionService | None = None,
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

        self._product_service = (
            product_service
            if product_service is not None
            else ProductService()
        )

        self._category_service = (
            category_service
            if category_service is not None
            else CategoryService()
        )

        self._section_service = (
            section_service
            if section_service is not None
            else PreparationSectionService()
        )

        self._products_by_id: dict[int, Product] = {}
        self._categories_by_id: dict[int, Category] = {}
        self._sections_by_id: dict[
            int,
            PreparationSection,
        ] = {}

        self._categories: list[Category] = []
        self._sections: list[PreparationSection] = []

        self._build_ui()
        self._connect_signals()

        self.refresh_products()

    def _build_ui(self) -> None:
        """
        Build the complete product-management interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "productManagementScreen"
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
            "إدارة المنتجات"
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
            "إدارة المنتجات وأسعارها وتصنيفاتها "
            "وأقسام التحضير وحالة التوفر."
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
        # Message area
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
            "إضافة منتج"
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
            "تعديل المنتج"
        )

        self.edit_button.setMinimumWidth(
            150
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
        # Products table
        # ----------------------------------------------------------

        self.products_table = QTableWidget()

        self.products_table.setColumnCount(
            6
        )

        self.products_table.setHorizontalHeaderLabels(
            [
                "اسم المنتج",
                "السعر",
                "التصنيف",
                "قسم التحضير",
                "حالة المنتج",
                "التوفر",
            ]
        )

        self.products_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.products_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.products_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.products_table.setAlternatingRowColors(
            True
        )

        self.products_table.verticalHeader().setVisible(
            False
        )

        header = self.products_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        root_layout.addWidget(
            self.products_table,
            1,
        )

        # ----------------------------------------------------------
        # Footer
        # ----------------------------------------------------------

        footer_label = QLabel(
            "يظهر المنتج في شاشة المبيعات فقط إذا كان المنتج نشطًا، "
            "ومتاحًا، وكان التصنيف المرتبط به نشطًا."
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
        Connect screen controls.
        """

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.add_button.clicked.connect(
            self._handle_add_product
        )

        self.edit_button.clicked.connect(
            self._handle_edit_product
        )

        self.refresh_button.clicked.connect(
            self.refresh_products
        )

        self.products_table.itemSelectionChanged.connect(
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
        Disable controls while an operation runs.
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

        self.products_table.setEnabled(
            not busy
        )

        if busy:
            self.edit_button.setEnabled(
                False
            )

        else:
            self._update_action_buttons()

    # ==============================================================
    # Reference data
    # ==============================================================

    def _load_reference_data(self) -> None:
        """
        Load categories and preparation sections.

        All records are loaded for table display.
        Add/Edit dialogs themselves allow active references.
        """

        try:
            self._categories = (
                self._category_service.get_all(
                    self._current_user
                )
            )

            self._sections = (
                self._section_service.get_all(
                    self._current_user
                )
            )

        except (
            CategoryPermissionError,
            PreparationSectionPermissionError,
        ) as error:
            raise ProductPermissionError(
                str(error)
            ) from error

        except (
            CategoryServiceError,
            PreparationSectionServiceError,
        ) as error:
            raise ProductServiceError(
                "تعذر جلب البيانات المرتبطة بالمنتجات."
            ) from error

        self._categories_by_id = {
            category.category_id: category
            for category in self._categories
            if category.category_id is not None
        }

        self._sections_by_id = {
            section.section_id: section
            for section in self._sections
            if section.section_id is not None
        }

    # ==============================================================
    # Refresh products
    # ==============================================================

    def refresh_products(self) -> None:
        """
        Reload products and their reference data.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            self._load_reference_data()

            products = (
                self._product_service.get_all(
                    self._current_user
                )
            )

        except ProductPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductServiceError:
            logger.exception(
                "Failed to load product management data."
            )

            self._show_error(
                "تعذر جلب بيانات المنتجات."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._products_by_id.clear()

        self.products_table.setRowCount(
            len(products)
        )

        for row, product in enumerate(products):
            if product.product_id is None:
                continue

            self._products_by_id[
                product.product_id
            ] = product

            self.products_table.setRowHeight(
                row,
                58,
            )

            # ------------------------------------------------------
            # Product name
            # ------------------------------------------------------

            name_item = QTableWidgetItem(
                product.product_name
            )

            name_item.setData(
                Qt.ItemDataRole.UserRole,
                product.product_id,
            )

            self.products_table.setItem(
                row,
                0,
                name_item,
            )

            # ------------------------------------------------------
            # Price
            # ------------------------------------------------------

            price_item = QTableWidgetItem(
                format_money(
                    product.product_price
                )
            )

            price_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.products_table.setItem(
                row,
                1,
                price_item,
            )

            # ------------------------------------------------------
            # Category
            # ------------------------------------------------------

            category = (
                self._categories_by_id.get(
                    product.category_id
                )
            )

            category_name = (
                category.category_name
                if category is not None
                else "غير معروف"
            )

            category_item = QTableWidgetItem(
                category_name
            )

            self.products_table.setItem(
                row,
                2,
                category_item,
            )

            # ------------------------------------------------------
            # Preparation section
            # ------------------------------------------------------

            section = (
                self._sections_by_id.get(
                    product.section_id
                )
            )

            section_name = (
                section.section_name
                if section is not None
                else "غير معروف"
            )

            section_item = QTableWidgetItem(
                section_name
            )

            self.products_table.setItem(
                row,
                3,
                section_item,
            )

            # ------------------------------------------------------
            # Product status
            # ------------------------------------------------------

            product_status_text = (
                "نشط"
                if product.product_status == "Active"
                else "غير نشط"
            )

            product_status_item = QTableWidgetItem(
                product_status_text
            )

            product_status_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.products_table.setItem(
                row,
                4,
                product_status_item,
            )

            # ------------------------------------------------------
            # Availability
            # ------------------------------------------------------

            availability_text = (
                "متاح"
                if product.availability_status == "Available"
                else "غير متاح"
            )

            availability_item = QTableWidgetItem(
                availability_text
            )

            availability_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.products_table.setItem(
                row,
                5,
                availability_item,
            )

        self.products_table.clearSelection()

        self._update_action_buttons()

    # ==============================================================
    # Selection
    # ==============================================================

    def _get_selected_product(
        self,
    ) -> Product | None:
        """
        Return the currently selected product.
        """

        selected_rows = (
            self.products_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[0].row()

        item = self.products_table.item(
            row,
            0,
        )

        if item is None:
            return None

        product_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(product_id, int):
            return None

        return self._products_by_id.get(
            product_id
        )

    def _update_action_buttons(self) -> None:
        """
        Enable Edit only when a product is selected.
        """

        has_selection = (
            self._get_selected_product()
            is not None
        )

        table_enabled = (
            self.products_table.isEnabled()
        )

        self.edit_button.setEnabled(
            has_selection
            and table_enabled
        )

    # ==============================================================
    # Add product
    # ==============================================================

    def _handle_add_product(self) -> None:
        """
        Open AddProductDialog and create a product.
        """

        self._hide_message()

        try:
            self._load_reference_data()

        except ProductPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductServiceError:
            logger.exception(
                "Failed to load product reference data."
            )

            self._show_error(
                "تعذر جلب بيانات التصنيفات وأقسام التحضير."
            )

            return

        dialog = AddProductDialog(
            categories=self._categories,
            sections=self._sections,
            parent=self,
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        try:
            data = dialog.get_data()

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        self._set_busy(
            True
        )

        try:
            self._product_service.create(
                actor=self._current_user,
                product_name=data[
                    "product_name"
                ],
                product_price=data[
                    "product_price"
                ],
                availability_status=data[
                    "availability_status"
                ],
                category_id=data[
                    "category_id"
                ],
                section_id=data[
                    "section_id"
                ],
            )

        except ProductNameAlreadyExistsError as error:
            self._show_error(
                str(error)
            )

            return

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductServiceError:
            logger.exception(
                "Failed to create product."
            )

            self._show_error(
                "تعذر إضافة المنتج."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_products()

        self._show_success(
            "تمت إضافة المنتج بنجاح."
        )

    # ==============================================================
    # Edit product
    # ==============================================================

    def _handle_edit_product(self) -> None:
        """
        Open EditProductDialog for the selected product.
        """

        self._hide_message()

        product = self._get_selected_product()

        if product is None:
            self._show_error(
                "يجب اختيار منتج أولًا."
            )

            return

        try:
            self._load_reference_data()

        except ProductPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductServiceError:
            logger.exception(
                "Failed to load product reference data."
            )

            self._show_error(
                "تعذر جلب بيانات التصنيفات وأقسام التحضير."
            )

            return

        dialog = EditProductDialog(
            product=product,
            categories=self._categories,
            sections=self._sections,
            parent=self,
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        try:
            data = dialog.get_data()

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        self._set_busy(
            True
        )

        try:
            self._product_service.update(
                actor=self._current_user,
                product_id=data[
                    "product_id"
                ],
                product_name=data[
                    "product_name"
                ],
                product_price=data[
                    "product_price"
                ],
                product_status=data[
                    "product_status"
                ],
                availability_status=data[
                    "availability_status"
                ],
                category_id=data[
                    "category_id"
                ],
                section_id=data[
                    "section_id"
                ],
            )

        except ProductNameAlreadyExistsError as error:
            self._show_error(
                str(error)
            )

            return

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except ProductServiceError:
            logger.exception(
                "Failed to update product."
            )

            self._show_error(
                "تعذر تحديث المنتج."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_products()

        self._show_success(
            "تم تحديث المنتج بنجاح."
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