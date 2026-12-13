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

from app.models.preparation_section import PreparationSection
from app.models.user import User
from app.services.preparation_section_service import (
    PreparationSectionPermissionError,
    PreparationSectionService,
    PreparationSectionServiceError,
    SectionHasProductsError,
)
from app.ui.dialogs.add_preparation_section_dialog import (
    AddPreparationSectionDialog,
)
from app.ui.dialogs.edit_preparation_section_dialog import (
    EditPreparationSectionDialog,
)
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class PreparationSectionManagementScreen(QWidget):
    """
    Manager screen for preparation-section management.

    Responsibilities:
    - display all preparation sections,
    - add a preparation section,
    - edit section name and status,
    - prevent invalid deactivation through the service layer,
    - refresh section data.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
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

        self._section_service = (
            section_service
            if section_service is not None
            else PreparationSectionService()
        )

        self._sections_by_id: dict[int, PreparationSection] = {}

        self._build_ui()
        self._connect_signals()

        self.refresh_sections()

    def _build_ui(self) -> None:
        """
        Build the complete preparation-section management interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "preparationSectionManagementScreen"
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
            "إدارة أقسام التحضير"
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
            "إدارة أقسام التحضير المستخدمة لتقسيم "
            "تذاكر الطلبات عند الطباعة."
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
            "إضافة قسم تحضير"
        )

        self.add_button.setObjectName(
            "primaryButton"
        )

        self.add_button.setMinimumWidth(
            170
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
        # Sections table
        # ----------------------------------------------------------

        self.sections_table = QTableWidget()

        self.sections_table.setColumnCount(
            2
        )

        self.sections_table.setHorizontalHeaderLabels(
            [
                "اسم قسم التحضير",
                "الحالة",
            ]
        )

        self.sections_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.sections_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.sections_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.sections_table.setAlternatingRowColors(
            True
        )

        self.sections_table.verticalHeader().setVisible(
            False
        )

        header = self.sections_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        root_layout.addWidget(
            self.sections_table,
            1,
        )

        # ----------------------------------------------------------
        # Footer note
        # ----------------------------------------------------------

        footer_label = QLabel(
            "لا يمكن تعطيل قسم تحضير توجد منتجات مرتبطة به. "
            "يجب نقل تلك المنتجات إلى قسم آخر أولًا."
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
            self._handle_add_section
        )

        self.edit_button.clicked.connect(
            self._handle_edit_section
        )

        self.refresh_button.clicked.connect(
            self.refresh_sections
        )

        self.sections_table.itemSelectionChanged.connect(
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

        self.sections_table.setEnabled(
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

    def refresh_sections(self) -> None:
        """
        Reload all preparation sections from the service.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            sections = (
                self._section_service.get_all(
                    self._current_user
                )
            )

        except PreparationSectionPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except PreparationSectionServiceError:
            logger.exception(
                "Failed to load preparation sections."
            )

            self._show_error(
                "تعذر جلب أقسام التحضير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self._sections_by_id.clear()

        self.sections_table.setRowCount(
            len(sections)
        )

        for row, section in enumerate(sections):
            if section.section_id is None:
                continue

            self._sections_by_id[
                section.section_id
            ] = section

            self.sections_table.setRowHeight(
                row,
                54,
            )

            # ------------------------------------------------------
            # Section name
            # ------------------------------------------------------

            name_item = QTableWidgetItem(
                section.section_name
            )

            name_item.setData(
                Qt.ItemDataRole.UserRole,
                section.section_id,
            )

            self.sections_table.setItem(
                row,
                0,
                name_item,
            )

            # ------------------------------------------------------
            # Status
            # ------------------------------------------------------

            status_text = (
                "نشط"
                if section.section_status == "Active"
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

            self.sections_table.setItem(
                row,
                1,
                status_item,
            )

        self.sections_table.clearSelection()

        self._update_action_buttons()

    # ==============================================================
    # Selection
    # ==============================================================

    def _get_selected_section(
        self,
    ) -> PreparationSection | None:
        """
        Return the currently selected preparation section.
        """

        selected_rows = (
            self.sections_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[0].row()

        item = self.sections_table.item(
            row,
            0,
        )

        if item is None:
            return None

        section_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(section_id, int):
            return None

        return self._sections_by_id.get(
            section_id
        )

    def _update_action_buttons(self) -> None:
        """
        Enable Edit only when a section is selected.
        """

        has_selection = (
            self._get_selected_section()
            is not None
        )

        table_enabled = (
            self.sections_table.isEnabled()
        )

        self.edit_button.setEnabled(
            has_selection
            and table_enabled
        )

    # ==============================================================
    # Add section
    # ==============================================================

    def _handle_add_section(self) -> None:
        """
        Open the add dialog and create a preparation section.
        """

        self._hide_message()

        dialog = AddPreparationSectionDialog(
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
            self._section_service.create(
                actor=self._current_user,
                section_name=data[
                    "section_name"
                ],
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except PreparationSectionPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except PreparationSectionServiceError:
            logger.exception(
                "Failed to create preparation section."
            )

            self._show_error(
                "تعذر إضافة قسم التحضير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_sections()

        self._show_success(
            "تمت إضافة قسم التحضير بنجاح."
        )

    # ==============================================================
    # Edit section
    # ==============================================================

    def _handle_edit_section(self) -> None:
        """
        Open the edit dialog for the selected section.
        """

        self._hide_message()

        section = self._get_selected_section()

        if section is None:
            self._show_error(
                "يجب اختيار قسم تحضير أولًا."
            )

            return

        dialog = EditPreparationSectionDialog(
            section=section,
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
            self._section_service.update(
                actor=self._current_user,
                section_id=data[
                    "section_id"
                ],
                section_name=data[
                    "section_name"
                ],
                section_status=data[
                    "section_status"
                ],
            )

        except SectionHasProductsError as error:
            self._show_error(
                str(error)
            )

            return

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except PreparationSectionPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except PreparationSectionServiceError:
            logger.exception(
                "Failed to update preparation section."
            )

            self._show_error(
                "تعذر تحديث قسم التحضير."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_sections()

        self._show_success(
            "تم تحديث قسم التحضير بنجاح."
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