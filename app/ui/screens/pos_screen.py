from decimal import Decimal

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.product import Product
from app.models.user import User
from app.services.category_service import (
    CategoryPermissionError,
    CategoryService,
    CategoryServiceError,
)
from app.services.product_service import (
    ProductPermissionError,
    ProductService,
    ProductServiceError,
)
from app.services.sale_service import (
    CartItemNotFoundError,
    EmptyCartError,
    PaidAmountMismatchError,
    ProductNotSellableError,
    SalePermissionError,
    SaleService,
    SaleServiceError,
)
from app.ui.widgets import ArabicMessageBox
from app.utils.formatters import (
    format_invoice_number,
    format_money,
)
from app.utils.logger import get_logger
from app.utils.validators import (
    ValidationError,
    parse_positive_decimal,
)


logger = get_logger(__name__)


class PosScreen(QWidget):
    """
    Main Point-of-Sale screen used by an active Cashier.

    Responsibilities:
    - show active categories,
    - show sellable products,
    - search products by name,
    - manage the current cart,
    - edit quantities,
    - remove cart items,
    - cancel the current sale,
    - validate the manually entered paid amount,
    - complete the sale,
    - emit the completed invoice for printing.
    """

    sale_completed = Signal(object)
    change_password_requested = Signal()
    logout_requested = Signal()

    def __init__(
        self,
        current_user: User,
        category_service: CategoryService | None = None,
        product_service: ProductService | None = None,
        sale_service: SaleService | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        if (
            current_user.user_type != "Cashier"
            or current_user.account_status != "Active"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم كاشير نشطًا."
            )

        self._current_user = current_user

        self._category_service = (
            category_service
            if category_service is not None
            else CategoryService()
        )

        self._product_service = (
            product_service
            if product_service is not None
            else ProductService()
        )

        self._sale_service = (
            sale_service
            if sale_service is not None
            else SaleService()
        )

        self._selected_category_id: int | None = None

        self._category_buttons: list[QPushButton] = []

        self._build_ui()
        self._connect_signals()

        self.refresh_sale_screen()

    def _build_ui(self) -> None:
        """
        Build the complete POS interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "posScreen"
        )

        root_layout = QVBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            16,
            16,
            16,
            16,
        )

        root_layout.setSpacing(
            14
        )

        # ==========================================================
        # Header
        # ==========================================================

        header_layout = QHBoxLayout()

        header_layout.setSpacing(
            12
        )

        title_container = QVBoxLayout()

        self.title_label = QLabel(
            "شاشة المبيعات"
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        title_container.addWidget(
            self.title_label
        )

        self.cashier_label = QLabel(
            f"الكاشير: {self._current_user.employee_name}"
        )

        self.cashier_label.setObjectName(
            "secondaryLabel"
        )

        title_container.addWidget(
            self.cashier_label
        )

        header_layout.addLayout(
            title_container
        )

        header_layout.addStretch()

        self.refresh_button = QPushButton(
            "تحديث المنتجات"
        )

        self.refresh_button.setMinimumWidth(
            150
        )

        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        header_layout.addWidget(
            self.refresh_button
        )

        self.change_password_button = QPushButton(
            "تغيير كلمة المرور"
        )

        self.change_password_button.setMinimumWidth(
            170
        )

        self.change_password_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        header_layout.addWidget(
            self.change_password_button
        )

        self.logout_button = QPushButton(
            "تسجيل الخروج"
        )

        self.logout_button.setObjectName(
            "dangerButton"
        )

        self.logout_button.setMinimumWidth(
            130
        )

        self.logout_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        header_layout.addWidget(
            self.logout_button
        )

        root_layout.addLayout(
            header_layout
        )

        # ==========================================================
        # Status / error area
        # ==========================================================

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

        # ==========================================================
        # Main content
        # ==========================================================

        content_layout = QHBoxLayout()

        content_layout.setSpacing(
            16
        )

        # ==========================================================
        # Products area
        # ==========================================================

        products_frame = QFrame()

        products_frame.setObjectName(
            "card"
        )

        products_frame.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        products_layout = QVBoxLayout(
            products_frame
        )

        products_layout.setContentsMargins(
            16,
            16,
            16,
            16,
        )

        products_layout.setSpacing(
            12
        )

        products_title = QLabel(
            "المنتجات"
        )

        products_title.setObjectName(
            "sectionTitleLabel"
        )

        products_layout.addWidget(
            products_title
        )

        # ----------------------------------------------------------
        # Search
        # ----------------------------------------------------------

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "ابحث عن منتج بالاسم..."
        )

        self.search_input.setClearButtonEnabled(
            True
        )

        self.search_input.setAccessibleName(
            "البحث عن منتج"
        )

        products_layout.addWidget(
            self.search_input
        )

        # ----------------------------------------------------------
        # Categories
        # ----------------------------------------------------------

        categories_title = QLabel(
            "التصنيفات"
        )

        categories_title.setObjectName(
            "secondaryLabel"
        )

        products_layout.addWidget(
            categories_title
        )

        self.categories_scroll = QScrollArea()

        self.categories_scroll.setWidgetResizable(
            True
        )

        self.categories_scroll.setFixedHeight(
            82
        )

        self.categories_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.categories_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.categories_container = QWidget()

        self.categories_layout = QHBoxLayout(
            self.categories_container
        )

        self.categories_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.categories_layout.setSpacing(
            8
        )

        self.categories_scroll.setWidget(
            self.categories_container
        )

        products_layout.addWidget(
            self.categories_scroll
        )

        # ----------------------------------------------------------
        # Product grid
        # ----------------------------------------------------------

        self.products_scroll = QScrollArea()

        self.products_scroll.setWidgetResizable(
            True
        )

        self.products_container = QWidget()

        self.products_grid = QGridLayout(
            self.products_container
        )

        self.products_grid.setContentsMargins(
            4,
            4,
            4,
            4,
        )

        self.products_grid.setSpacing(
            10
        )

        self.products_scroll.setWidget(
            self.products_container
        )

        products_layout.addWidget(
            self.products_scroll,
            1,
        )

        # ==========================================================
        # Cart area
        # ==========================================================

        cart_frame = QFrame()

        cart_frame.setObjectName(
            "card"
        )

        cart_frame.setMinimumWidth(
            560
        )

        cart_frame.setMaximumWidth(
            700
        )

        cart_layout = QVBoxLayout(
            cart_frame
        )

        cart_layout.setContentsMargins(
            16,
            16,
            16,
            16,
        )

        cart_layout.setSpacing(
            12
        )

        cart_title = QLabel(
            "الطلب الحالي"
        )

        cart_title.setObjectName(
            "sectionTitleLabel"
        )

        cart_layout.addWidget(
            cart_title
        )

        # ----------------------------------------------------------
        # Cart table
        # ----------------------------------------------------------

        self.cart_table = QTableWidget()

        self.cart_table.setColumnCount(
            5
        )

        self.cart_table.setHorizontalHeaderLabels(
            [
                "المنتج",
                "الكمية",
                "السعر",
                "الإجمالي",
                "التحكم",
            ]
        )

        self.cart_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.cart_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.cart_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.cart_table.setAlternatingRowColors(
            True
        )

        self.cart_table.verticalHeader().setVisible(
            False
        )

        header = self.cart_table.horizontalHeader()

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
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        cart_layout.addWidget(
            self.cart_table,
            1,
        )

        # ----------------------------------------------------------
        # Total
        # ----------------------------------------------------------

        total_frame = QFrame()

        total_frame.setObjectName(
            "summaryCard"
        )

        total_layout = QHBoxLayout(
            total_frame
        )

        total_layout.setContentsMargins(
            16,
            12,
            16,
            12,
        )

        total_title = QLabel(
            "الإجمالي"
        )

        total_title.setStyleSheet(
            "font-size: 15pt; font-weight: 700;"
        )

        total_layout.addWidget(
            total_title
        )

        total_layout.addStretch()

        self.total_value_label = QLabel(
            "0.00"
        )

        self.total_value_label.setStyleSheet(
            "font-size: 22pt; font-weight: 700;"
        )

        total_layout.addWidget(
            self.total_value_label
        )

        cart_layout.addWidget(
            total_frame
        )

        # ----------------------------------------------------------
        # Paid amount
        # ----------------------------------------------------------

        paid_label = QLabel(
            "المبلغ المدفوع"
        )

        cart_layout.addWidget(
            paid_label
        )

        self.paid_amount_input = QLineEdit()

        self.paid_amount_input.setPlaceholderText(
            "أدخل المبلغ المدفوع يدويًا"
        )

        self.paid_amount_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.paid_amount_input.setAccessibleName(
            "المبلغ المدفوع"
        )

        cart_layout.addWidget(
            self.paid_amount_input
        )

        # ----------------------------------------------------------
        # Sale actions
        # ----------------------------------------------------------

        actions_layout = QHBoxLayout()

        actions_layout.setSpacing(
            10
        )

        self.cancel_sale_button = QPushButton(
            "إلغاء البيع"
        )

        self.cancel_sale_button.setObjectName(
            "dangerButton"
        )

        self.cancel_sale_button.setMinimumHeight(
            60
        )

        self.cancel_sale_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.cancel_sale_button
        )

        self.complete_sale_button = QPushButton(
            "إتمام البيع"
        )

        self.complete_sale_button.setObjectName(
            "successButton"
        )

        self.complete_sale_button.setMinimumHeight(
            60
        )

        self.complete_sale_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.complete_sale_button
        )

        cart_layout.addLayout(
            actions_layout
        )

        # ==========================================================
        # Main split
        # ==========================================================

        content_layout.addWidget(
            products_frame,
            3,
        )

        content_layout.addWidget(
            cart_frame,
            2,
        )

        root_layout.addLayout(
            content_layout,
            1,
        )

    def _connect_signals(self) -> None:
        """
        Connect all POS controls.
        """

        self.refresh_button.clicked.connect(
            self.refresh_sale_screen
        )

        self.search_input.textChanged.connect(
            self._handle_search_changed
        )

        self.paid_amount_input.returnPressed.connect(
            self._handle_complete_sale
        )

        self.complete_sale_button.clicked.connect(
            self._handle_complete_sale
        )

        self.cancel_sale_button.clicked.connect(
            self._handle_cancel_sale
        )

        self.change_password_button.clicked.connect(
            self.change_password_requested.emit
        )

        self.logout_button.clicked.connect(
            self._handle_logout
        )

    # ==============================================================
    # Messages
    # ==============================================================

    def _hide_message(self) -> None:
        """
        Hide the current status/error message.
        """

        self.message_label.clear()

        self.message_label.hide()

    def _show_error(
        self,
        message: str,
    ) -> None:
        """
        Show an error message.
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
        Show a success message.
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
    # Loading categories
    # ==============================================================

    def _clear_categories(self) -> None:
        """
        Remove all category buttons.
        """

        while self.categories_layout.count():
            item = self.categories_layout.takeAt(
                0
            )

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self._category_buttons.clear()

    def _load_categories(self) -> None:
        """
        Load active categories available to the Cashier.
        """

        self._clear_categories()

        try:
            categories = (
                self._category_service.get_active(
                    self._current_user
                )
            )

        except (
            CategoryServiceError,
            CategoryPermissionError,
        ):
            logger.exception(
                "Failed to load active POS categories."
            )

            self._show_error(
                "تعذر جلب التصنيفات."
            )

            return

        all_button = QPushButton(
            "الكل"
        )

        all_button.setObjectName(
            "categoryButton"
        )

        all_button.setCheckable(
            True
        )

        all_button.setChecked(
            self._selected_category_id is None
        )

        all_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        all_button.clicked.connect(
            lambda checked=False: self._select_category(
                None
            )
        )

        self.categories_layout.addWidget(
            all_button
        )

        self._category_buttons.append(
            all_button
        )

        for category in categories:
            button = QPushButton(
                category.category_name
            )

            button.setObjectName(
                "categoryButton"
            )

            button.setCheckable(
                True
            )

            button.setChecked(
                category.category_id
                == self._selected_category_id
            )

            button.setCursor(
                Qt.CursorShape.PointingHandCursor
            )

            category_id = category.category_id

            button.clicked.connect(
                lambda checked=False, value=category_id:
                self._select_category(value)
            )

            self.categories_layout.addWidget(
                button
            )

            self._category_buttons.append(
                button
            )

        self.categories_layout.addStretch()

    def _select_category(
        self,
        category_id: int | None,
    ) -> None:
        """
        Select one category filter.
        """

        self._selected_category_id = (
            category_id
        )

        self._load_categories()
        self._load_products()

    # ==============================================================
    # Products
    # ==============================================================

    def _clear_product_grid(self) -> None:
        """
        Remove all current product buttons.
        """

        while self.products_grid.count():
            item = self.products_grid.takeAt(
                0
            )

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def _load_products(self) -> None:
        """
        Load products according to search text
        and selected category.
        """

        self._clear_product_grid()

        search_text = (
            self.search_input
            .text()
            .strip()
        )

        try:
            if search_text:
                products = (
                    self._product_service
                    .search_sellable_by_name(
                        self._current_user,
                        search_text,
                    )
                )

                if self._selected_category_id is not None:
                    products = [
                        product
                        for product in products
                        if product.category_id
                        == self._selected_category_id
                    ]

            elif self._selected_category_id is not None:
                products = (
                    self._product_service
                    .get_sellable_by_category(
                        self._current_user,
                        self._selected_category_id,
                    )
                )

            else:
                products = (
                    self._product_service
                    .get_sellable(
                        self._current_user
                    )
                )

        except (
            ProductServiceError,
            ProductPermissionError,
        ):
            logger.exception(
                "Failed to load sellable POS products."
            )

            self._show_error(
                "تعذر جلب المنتجات."
            )

            return

        if not products:
            empty_label = QLabel(
                "لا توجد منتجات متاحة للبيع."
            )

            empty_label.setObjectName(
                "secondaryLabel"
            )

            empty_label.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            self.products_grid.addWidget(
                empty_label,
                0,
                0,
            )

            return

        columns = 3

        for index, product in enumerate(products):
            row = index // columns
            column = index % columns

            button = self._create_product_button(
                product
            )

            self.products_grid.addWidget(
                button,
                row,
                column,
            )

        for column in range(columns):
            self.products_grid.setColumnStretch(
                column,
                1,
            )

    def _create_product_button(
        self,
        product: Product,
    ) -> QPushButton:
        """
        Create a large touch-friendly product button.
        """

        button = QPushButton(
            f"{product.product_name}\n"
            f"{format_money(product.product_price)}"
        )

        button.setObjectName(
            "posProductButton"
        )

        button.setMinimumHeight(
            100
        )

        button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        button.setAccessibleName(
            product.product_name
        )

        product_id = product.product_id

        button.clicked.connect(
            lambda checked=False, value=product_id:
            self._handle_add_product(value)
        )

        return button

    def _handle_search_changed(
        self,
    ) -> None:
        """
        Refresh products as the search text changes.
        """

        self._hide_message()
        self._load_products()

    # ==============================================================
    # Cart
    # ==============================================================

    def _refresh_cart(self) -> None:
        """
        Refresh the cart table and total.
        """

        try:
            cart_lines = (
                self._sale_service.get_cart(
                    self._current_user
                )
            )

            total = (
                self._sale_service.get_total(
                    self._current_user
                )
            )

        except SalePermissionError:
            logger.exception(
                "Cashier lost permission to access POS cart."
            )

            self._show_error(
                "ليس لديك صلاحية لاستخدام شاشة المبيعات."
            )

            return

        self.cart_table.setRowCount(
            len(cart_lines)
        )

        for row, line in enumerate(cart_lines):
            self.cart_table.setRowHeight(
                row,
                64,
            )

            product_item = QTableWidgetItem(
                line.product_name
            )

            product_item.setData(
                Qt.ItemDataRole.UserRole,
                line.product_id,
            )

            self.cart_table.setItem(
                row,
                0,
                product_item,
            )

            quantity_item = QTableWidgetItem(
                str(line.quantity)
            )

            quantity_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.cart_table.setItem(
                row,
                1,
                quantity_item,
            )

            price_item = QTableWidgetItem(
                format_money(
                    line.unit_price
                )
            )

            price_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.cart_table.setItem(
                row,
                2,
                price_item,
            )

            total_item = QTableWidgetItem(
                format_money(
                    line.line_total
                )
            )

            total_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.cart_table.setItem(
                row,
                3,
                total_item,
            )

            controls = self._create_cart_controls(
                line.product_id
            )

            self.cart_table.setCellWidget(
                row,
                4,
                controls,
            )

        self.total_value_label.setText(
            format_money(
                total
            )
        )

    def _create_cart_controls(
        self,
        product_id: int,
    ) -> QWidget:
        """
        Create +, -, and delete buttons for one cart line.
        """

        container = QWidget()

        layout = QHBoxLayout(
            container
        )

        layout.setContentsMargins(
            2,
            2,
            2,
            2,
        )

        layout.setSpacing(
            5
        )

        increase_button = QPushButton(
            "+"
        )

        increase_button.setObjectName(
            "quantityButton"
        )

        increase_button.setFixedSize(
            48,
            48,
        )

        increase_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        increase_button.clicked.connect(
            lambda checked=False, value=product_id:
            self._handle_increase_quantity(value)
        )

        decrease_button = QPushButton(
            "−"
        )

        decrease_button.setObjectName(
            "quantityButton"
        )

        decrease_button.setFixedSize(
            48,
            48,
        )

        decrease_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        decrease_button.clicked.connect(
            lambda checked=False, value=product_id:
            self._handle_decrease_quantity(value)
        )

        remove_button = QPushButton(
            "حذف"
        )

        remove_button.setObjectName(
            "dangerButton"
        )

        remove_button.setMinimumWidth(
            70
        )

        remove_button.setFixedHeight(
            48
        )

        remove_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        remove_button.clicked.connect(
            lambda checked=False, value=product_id:
            self._handle_remove_product(value)
        )

        layout.addWidget(
            increase_button
        )

        layout.addWidget(
            decrease_button
        )

        layout.addWidget(
            remove_button
        )

        return container

    # ==============================================================
    # Cart operations
    # ==============================================================

    def _handle_add_product(
        self,
        product_id: int | None,
    ) -> None:
        """
        Add one product unit to the cart.
        """

        self._hide_message()

        if product_id is None:
            self._show_error(
                "معرف المنتج غير صحيح."
            )

            return

        try:
            self._sale_service.add_product(
                self._current_user,
                product_id,
            )

        except ProductNotSellableError as error:
            self._show_error(
                str(error)
            )

            self._load_products()

            return

        except (
            SaleServiceError,
            SalePermissionError,
            ValidationError,
        ):
            logger.exception(
                "Failed to add product to POS cart."
            )

            self._show_error(
                "تعذر إضافة المنتج إلى الطلب."
            )

            return

        self._refresh_cart()

    def _handle_increase_quantity(
        self,
        product_id: int,
    ) -> None:
        """
        Increase one cart line quantity.
        """

        self._hide_message()

        try:
            self._sale_service.increase_quantity(
                self._current_user,
                product_id,
            )

        except ProductNotSellableError as error:
            self._show_error(
                str(error)
            )

            self._load_products()

            return

        except (
            SaleServiceError,
            SalePermissionError,
            ValidationError,
        ):
            logger.exception(
                "Failed to increase cart quantity."
            )

            self._show_error(
                "تعذر زيادة الكمية."
            )

            return

        self._refresh_cart()

    def _handle_decrease_quantity(
        self,
        product_id: int,
    ) -> None:
        """
        Decrease one cart line quantity.
        """

        self._hide_message()

        try:
            self._sale_service.decrease_quantity(
                self._current_user,
                product_id,
            )

        except (
            ValidationError,
            CartItemNotFoundError,
        ) as error:
            self._show_error(
                str(error)
            )

            return

        except (
            SaleServiceError,
            SalePermissionError,
        ):
            logger.exception(
                "Failed to decrease cart quantity."
            )

            self._show_error(
                "تعذر تقليل الكمية."
            )

            return

        self._refresh_cart()

    def _handle_remove_product(
        self,
        product_id: int,
    ) -> None:
        """
        Remove a product completely from the cart.
        """

        self._hide_message()

        try:
            self._sale_service.remove_product(
                self._current_user,
                product_id,
            )

        except CartItemNotFoundError as error:
            self._show_error(
                str(error)
            )

            return

        except (
            SaleServiceError,
            SalePermissionError,
        ):
            logger.exception(
                "Failed to remove product from cart."
            )

            self._show_error(
                "تعذر حذف المنتج من الطلب."
            )

            return

        self._refresh_cart()

    # ==============================================================
    # Cancel sale
    # ==============================================================

    def _handle_cancel_sale(self) -> None:
        """
        Confirm and cancel the current sale.
        """

        self._hide_message()

        try:
            cart = self._sale_service.get_cart(
                self._current_user
            )

        except SalePermissionError:
            self._show_error(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

            return

        if not cart:
            self._show_error(
                "لا توجد عملية بيع حالية لإلغائها."
            )

            return

        confirmed = ArabicMessageBox.confirm(
            self,
            "تأكيد إلغاء البيع",
            (
                "هل تريد إلغاء عملية البيع الحالية؟\n"
                "لن يتم حفظ الطلب."
            ),
            confirm_text="إلغاء البيع",
            cancel_text="العودة",
            destructive=True,
        )

        if not confirmed:
            return

        try:
            self._sale_service.cancel_sale(
                self._current_user
            )

        except SalePermissionError:
            self._show_error(
                "ليس لديك صلاحية لتنفيذ هذه العملية."
            )

            return

        self.paid_amount_input.clear()

        self._refresh_cart()

        self._show_success(
            "تم إلغاء عملية البيع الحالية."
        )

    # ==============================================================
    # Complete sale
    # ==============================================================

    def _set_sale_busy(
        self,
        busy: bool,
    ) -> None:
        """
        Disable sale completion controls while saving.
        """

        self.complete_sale_button.setEnabled(
            not busy
        )

        self.cancel_sale_button.setEnabled(
            not busy
        )

        self.paid_amount_input.setEnabled(
            not busy
        )

        if busy:
            self.complete_sale_button.setText(
                "جارٍ إتمام البيع..."
            )
        else:
            self.complete_sale_button.setText(
                "إتمام البيع"
            )

    def _handle_complete_sale(self) -> None:
        """
        Validate Paid Amount and complete the current sale.
        """

        self._hide_message()

        try:
            paid_amount = parse_positive_decimal(
                self.paid_amount_input.text(),
                "المبلغ المدفوع",
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            self.paid_amount_input.setFocus()

            return

        self._set_sale_busy(
            True
        )

        try:
            invoice = (
                self._sale_service.complete_sale(
                    self._current_user,
                    paid_amount,
                )
            )

        except (
            ValidationError,
            EmptyCartError,
            ProductNotSellableError,
            PaidAmountMismatchError,
        ) as error:
            self._show_error(
                str(error)
            )

            return

        except SalePermissionError:
            self._show_error(
                "ليس لديك صلاحية لتنفيذ عملية البيع."
            )

            return

        except SaleServiceError:
            logger.exception(
                "Failed to complete POS sale."
            )

            self._show_error(
                "تعذر إكمال عملية البيع."
            )

            return

        finally:
            self._set_sale_busy(
                False
            )

        self.paid_amount_input.clear()

        self._refresh_cart()
        self._load_products()

        invoice_number = (
            invoice.invoice_number
        )

        if invoice_number is None:
            invoice_number_text = "غير معروف"
        else:
            invoice_number_text = (
                format_invoice_number(
                    invoice_number
                )
            )

        self._show_success(
            "تم إكمال عملية البيع بنجاح. "
            f"رقم الفاتورة: {invoice_number_text}"
        )

        self.sale_completed.emit(
            invoice
        )

    # ==============================================================
    # Logout
    # ==============================================================

    def _handle_logout(self) -> None:
        """
        Protect the current cart before logout.
        """

        try:
            cart = self._sale_service.get_cart(
                self._current_user
            )

        except SalePermissionError:
            self.logout_requested.emit()

            return

        if cart:
            confirmed = ArabicMessageBox.confirm(
                self,
                "تأكيد تسجيل الخروج",
                (
                    "يوجد طلب غير مكتمل حاليًا.\n"
                    "سيتم إلغاء الطلب عند تسجيل الخروج.\n\n"
                    "هل تريد المتابعة؟"
                ),
                confirm_text="تسجيل الخروج",
                cancel_text="العودة",
                destructive=True,
            )

            if not confirmed:
                return

            try:
                self._sale_service.cancel_sale(
                    self._current_user
                )

            except SalePermissionError:
                pass

        self.logout_requested.emit()

    # ==============================================================
    # Public refresh
    # ==============================================================

    def refresh_sale_screen(self) -> None:
        """
        Refresh categories, products, cart, and total.
        """

        self._hide_message()

        self._load_categories()
        self._load_products()
        self._refresh_cart()

    def update_current_user(
        self,
        user: User,
    ) -> None:
        """
        Update the local authenticated Cashier object.
        """

        if (
            user.user_type != "Cashier"
            or user.account_status != "Active"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم كاشير نشطًا."
            )

        self._current_user = user

        self.cashier_label.setText(
            f"الكاشير: {user.employee_name}"
        )