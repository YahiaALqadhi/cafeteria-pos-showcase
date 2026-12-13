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
from app.models.user import User
from app.services.category_service import (
    CategoryPermissionError,
    CategoryService,
    CategoryServiceError,
)
from app.ui.dialogs.add_category_dialog import (
    AddCategoryDialog,
)
from app.ui.dialogs.edit_category_dialog import (
    EditCategoryDialog,
)
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class CategoryManagementScreen(QWidget):
    """
    Manager screen for category management.

    Responsibilities:
    - display all categories,
    - add a category,
    - edit a category,
    - activate or deactivate categories,
    - refresh category data.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
        category_service: CategoryService | None = None,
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

        self._category_service = (
            category_service
            if category_service is not None
            else CategoryService()
        )

        self._categories_by_id: dict[int, Category] = {}

        self._build_ui()
        self._connect_signals()

        self.refresh_categories()

    def _build_ui(self) -> None:
        """
        Build the complete category-management interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "categoryManagementScreen"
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
            "إدارة التصنيفات"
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
            "إدارة تصنيفات المنتجات التي تظهر في شاشة المبيعات."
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
        # Message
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
            "إضافة تصنيف"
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
            "تعديل"
        )

        self.edit_button.setMinimumWidth(
            120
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
        # Categories table
        # ----------------------------------------------------------

        self.categories_table = QTableWidget()

        self.categories_table.setColumnCount(
            2
        )

        self.categories_table.setHorizontalHeaderLabels(
            [
                "اسم التصنيف",
                "الحالة",
            ]
        )

        self.categories_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.categories_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.categories_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.categories_table.setAlternatingRowColors(
            True
        )

        self.categories_table.verticalHeader().setVisible(
            False
        )

        header = self.categories_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        root_layout.addWidget(
            self.categories_table,
            1,
        )

        # ----------------------------------------------------------
        # Footer note
        # ----------------------------------------------------------

        footer_label = QLabel(
            "عند تعطيل تصنيف، لا يتم تغيير حالة المنتجات المرتبطة به، "
            "لكن منتجاته لن تظهر في شاشة المبيعات حتى يتم تنشيطه مرة أخرى."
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
            self._handle_add_category
        )

        self.edit_button.clicked.connect(
            self._handle_edit_category
        )

        self.refresh_button.clicked.connect(
            self.refresh_categories
        )

        self.categories_table.itemSelectionChanged.connect(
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

        self.categories_table.setEnabled(
            not busy
        )

        if busy:
            self.edit_button.setEnabled(
                False
            )

        else:
            self._update_action_buttons()

    # ==============================================================
    # Refresh table
    # ==============================================================

    def refresh_categories(self) -> None:
        """
        Reload all categories from CategoryService.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            categories = (
                self._category_service.get_all(
                    self._current_user
                )
            )

        except CategoryPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except CategoryServiceError:
            logger.exception(
                "Failed to load categories."
            )

            self._show_error(
                "تعذر جلب التصنيفات."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._categories_by_id.clear()

        self.categories_table.setRowCount(
            len(categories)
        )

        for row, category in enumerate(categories):
            if category.category_id is None:
                continue

            self._categories_by_id[
                category.category_id
            ] = category

            self.categories_table.setRowHeight(
                row,
                54,
            )

            # ------------------------------------------------------
            # Category name
            # ------------------------------------------------------

            name_item = QTableWidgetItem(
                category.category_name
            )

            name_item.setData(
                Qt.ItemDataRole.UserRole,
                category.category_id,
            )

            self.categories_table.setItem(
                row,
                0,
                name_item,
            )

            # ------------------------------------------------------
            # Status
            # ------------------------------------------------------

            status_text = (
                "نشط"
                if category.category_status == "Active"
                else "غير نشط"
            )

            status_item = QTableWidgetItem(
                status_text
            )

            status_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.categories_table.setItem(
                row,
                1,
                status_item,
            )

        self.categories_table.clearSelection()

        self._update_action_buttons()

    # ==============================================================
    # Selection
    # ==============================================================

    def _get_selected_category(
        self,
    ) -> Category | None:
        """
        Return the currently selected category.
        """

        selected_rows = (
            self.categories_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[0].row()

        item = self.categories_table.item(
            row,
            0,
        )

        if item is None:
            return None

        category_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(category_id, int):
            return None

        return self._categories_by_id.get(
            category_id
        )

    def _update_action_buttons(self) -> None:
        """
        Enable Edit only when a category is selected.
        """

        has_selection = (
            self._get_selected_category()
            is not None
        )

        table_enabled = (
            self.categories_table.isEnabled()
        )

        self.edit_button.setEnabled(
            has_selection
            and table_enabled
        )

    # ==============================================================
    # Add category
    # ==============================================================

    def _handle_add_category(self) -> None:
        """
        Open AddCategoryDialog and create a category.
        """

        self._hide_message()

        dialog = AddCategoryDialog(
            self
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        self._set_busy(
            True
        )

        try:
            self._category_service.create(
                actor=self._current_user,
                category_name=data[
                    "category_name"
                ],
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except CategoryPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except CategoryServiceError:
            logger.exception(
                "Failed to create category."
            )

            self._show_error(
                "تعذر إضافة التصنيف."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_categories()

        self._show_success(
            "تمت إضافة التصنيف بنجاح."
        )

    # ==============================================================
    # Edit category
    # ==============================================================

    def _handle_edit_category(self) -> None:
        """
        Open EditCategoryDialog for the selected category.
        """

        self._hide_message()

        category = self._get_selected_category()

        if category is None:
            self._show_error(
                "يجب اختيار تصنيف أولًا."
            )

            return

        dialog = EditCategoryDialog(
            category=category,
            parent=self,
        )

        result = dialog.exec()

        if result != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()

        self._set_busy(
            True
        )

        try:
            self._category_service.update(
                actor=self._current_user,
                category_id=data[
                    "category_id"
                ],
                category_name=data[
                    "category_name"
                ],
                category_status=data[
                    "category_status"
                ],
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except CategoryPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except CategoryServiceError:
            logger.exception(
                "Failed to update category."
            )

            self._show_error(
                "تعذر تحديث التصنيف."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_categories()

        self._show_success(
            "تم تحديث التصنيف بنجاح."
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