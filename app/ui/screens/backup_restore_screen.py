from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.ui.widgets import ArabicMessageBox
from app.services.backup_service import (
    BackupPermissionError,
    BackupService,
    BackupServiceError,
    BackupToolNotFoundError,
    InvalidBackupFileError,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)


class BackupRestoreScreen(QWidget):
    """
    Manager screen for database backup and restore.

    Responsibilities:
    - create SQL backups,
    - display existing application backups,
    - restore a selected application backup,
    - restore an external SQL backup file,
    - require explicit confirmation before restore.
    """

    back_requested = Signal()

    def __init__(
        self,
        current_user: User,
        backup_service: BackupService | None = None,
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

        self._backup_service = (
            backup_service
            if backup_service is not None
            else BackupService()
        )

        self._build_ui()
        self._connect_signals()

        self.refresh_backups()

    def _build_ui(self) -> None:
        """
        Build the complete backup/restore interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "backupRestoreScreen"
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
            "النسخ الاحتياطي والاستعادة"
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
            "يمكن للمدير إنشاء نسخة احتياطية كاملة من قاعدة البيانات "
            "أو استعادة نسخة SQL سابقة عند الحاجة."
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
        # Warning
        # ----------------------------------------------------------

        warning_label = QLabel(
            "تنبيه: عملية الاستعادة قد تستبدل البيانات الحالية "
            "بمحتويات النسخة الاحتياطية المختارة. "
            "لن يتم تنفيذ الاستعادة دون تأكيد صريح."
        )

        warning_label.setWordWrap(
            True
        )

        warning_label.setStyleSheet(
            "color: #ED6C02; font-weight: 700;"
        )

        root_layout.addWidget(
            warning_label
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

        self.create_backup_button = QPushButton(
            "إنشاء نسخة احتياطية"
        )

        self.create_backup_button.setObjectName(
            "primaryButton"
        )

        self.create_backup_button.setMinimumWidth(
            190
        )

        self.create_backup_button.setMinimumHeight(
            56
        )

        self.create_backup_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.create_backup_button
        )

        self.restore_selected_button = QPushButton(
            "استعادة النسخة المحددة"
        )

        self.restore_selected_button.setObjectName(
            "dangerButton"
        )

        self.restore_selected_button.setMinimumWidth(
            190
        )

        self.restore_selected_button.setMinimumHeight(
            56
        )

        self.restore_selected_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.restore_selected_button.setEnabled(
            False
        )

        actions_layout.addWidget(
            self.restore_selected_button
        )

        self.restore_external_button = QPushButton(
            "استعادة من ملف..."
        )

        self.restore_external_button.setMinimumWidth(
            170
        )

        self.restore_external_button.setMinimumHeight(
            56
        )

        self.restore_external_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.restore_external_button
        )

        self.refresh_button = QPushButton(
            "تحديث القائمة"
        )

        self.refresh_button.setMinimumWidth(
            150
        )

        self.refresh_button.setMinimumHeight(
            56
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
        # Backup table
        # ----------------------------------------------------------

        self.backups_table = QTableWidget()

        self.backups_table.setColumnCount(
            3
        )

        self.backups_table.setHorizontalHeaderLabels(
            [
                "اسم النسخة الاحتياطية",
                "تاريخ الإنشاء / التعديل",
                "الحجم",
            ]
        )

        self.backups_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.backups_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.backups_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.backups_table.setAlternatingRowColors(
            True
        )

        self.backups_table.verticalHeader().setVisible(
            False
        )

        header = self.backups_table.horizontalHeader()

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

        root_layout.addWidget(
            self.backups_table,
            1,
        )

        # ----------------------------------------------------------
        # Footer
        # ----------------------------------------------------------

        footer_label = QLabel(
            "النسخ التي ينشئها النظام تحفظ بصيغة SQL داخل "
            "مجلد بيانات التطبيق المحلي (AppData)، وليس داخل مجلد المشروع."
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

        self.create_backup_button.clicked.connect(
            self._handle_create_backup
        )

        self.restore_selected_button.clicked.connect(
            self._handle_restore_selected
        )

        self.restore_external_button.clicked.connect(
            self._handle_restore_external
        )

        self.refresh_button.clicked.connect(
            self.refresh_backups
        )

        self.backups_table.itemSelectionChanged.connect(
            self._update_action_buttons
        )

    # ==============================================================
    # Messages
    # ==============================================================

    def _hide_message(self) -> None:
        """
        Hide the current feedback message.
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
        Disable controls while a backup/restore operation runs.
        """

        self.create_backup_button.setEnabled(
            not busy
        )

        self.restore_external_button.setEnabled(
            not busy
        )

        self.refresh_button.setEnabled(
            not busy
        )

        self.back_button.setEnabled(
            not busy
        )

        self.backups_table.setEnabled(
            not busy
        )

        if busy:
            self.restore_selected_button.setEnabled(
                False
            )

        else:
            self._update_action_buttons()

    # ==============================================================
    # Formatting
    # ==============================================================

    @staticmethod
    def _format_file_size(
        size_bytes: int,
    ) -> str:
        """
        Convert a file size to a readable value.
        """

        if size_bytes < 1024:
            return f"{size_bytes} B"

        size_kb = size_bytes / 1024

        if size_kb < 1024:
            return f"{size_kb:.2f} KB"

        size_mb = size_kb / 1024

        if size_mb < 1024:
            return f"{size_mb:.2f} MB"

        size_gb = size_mb / 1024

        return f"{size_gb:.2f} GB"

    # ==============================================================
    # Backup list
    # ==============================================================

    def refresh_backups(self) -> None:
        """
        Reload application backup files.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            backup_paths = (
                self._backup_service.list_backups(
                    self._current_user
                )
            )

        except BackupPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except BackupServiceError:
            logger.exception(
                "Failed to list database backups."
            )

            self._show_error(
                "تعذر جلب قائمة النسخ الاحتياطية."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.backups_table.setRowCount(
            len(backup_paths)
        )

        for row, backup_path in enumerate(backup_paths):
            try:
                file_stat = backup_path.stat()

                modified_datetime = (
                    datetime.fromtimestamp(
                        file_stat.st_mtime
                    )
                )

                modified_text = (
                    modified_datetime.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                )

                size_text = self._format_file_size(
                    file_stat.st_size
                )

            except OSError:
                modified_text = "غير معروف"
                size_text = "غير معروف"

            self.backups_table.setRowHeight(
                row,
                54,
            )

            name_item = QTableWidgetItem(
                backup_path.name
            )

            name_item.setData(
                Qt.ItemDataRole.UserRole,
                str(backup_path),
            )

            self.backups_table.setItem(
                row,
                0,
                name_item,
            )

            modified_item = QTableWidgetItem(
                modified_text
            )

            modified_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.backups_table.setItem(
                row,
                1,
                modified_item,
            )

            size_item = QTableWidgetItem(
                size_text
            )

            size_item.setTextAlignment(
                int(
                    Qt.AlignmentFlag.AlignCenter
                )
            )

            self.backups_table.setItem(
                row,
                2,
                size_item,
            )

        self.backups_table.clearSelection()

        self._update_action_buttons()

    # ==============================================================
    # Selection
    # ==============================================================

    def _get_selected_backup(
        self,
    ) -> Path | None:
        """
        Return the currently selected backup path.
        """

        selected_rows = (
            self.backups_table
            .selectionModel()
            .selectedRows()
        )

        if not selected_rows:
            return None

        row = selected_rows[0].row()

        item = self.backups_table.item(
            row,
            0,
        )

        if item is None:
            return None

        path_text = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(path_text, str):
            return None

        return Path(
            path_text
        )

    def _update_action_buttons(self) -> None:
        """
        Enable restore only when a backup is selected.
        """

        has_selection = (
            self._get_selected_backup()
            is not None
        )

        table_enabled = (
            self.backups_table.isEnabled()
        )

        self.restore_selected_button.setEnabled(
            has_selection
            and table_enabled
        )

    # ==============================================================
    # Create backup
    # ==============================================================

    def _handle_create_backup(self) -> None:
        """
        Create a new SQL database backup.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            backup_path = (
                self._backup_service.create_backup(
                    self._current_user
                )
            )

        except BackupPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except BackupToolNotFoundError as error:
            self._show_error(
                str(error)
            )

            return

        except BackupServiceError:
            logger.exception(
                "Failed to create database backup."
            )

            self._show_error(
                "تعذر إنشاء النسخة الاحتياطية."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_backups()

        self._show_success(
            "تم إنشاء النسخة الاحتياطية بنجاح:\n"
            + str(backup_path)
        )

    # ==============================================================
    # Restore confirmation
    # ==============================================================

    def _confirm_restore(
        self,
        backup_path: Path,
    ) -> bool:
        """
        Ask for explicit confirmation before restore.
        """

        return ArabicMessageBox.confirm(
            parent=self,
            title="تأكيد استعادة قاعدة البيانات",
            message=(
                "سيتم استعادة قاعدة البيانات من الملف:\n\n"
                f"{backup_path}\n\n"
                "قد يتم استبدال البيانات الحالية بمحتويات هذه النسخة.\n"
                "هل تريد المتابعة؟"
            ),
            confirm_text="استعادة النسخة",
            cancel_text="إلغاء",
            destructive=True,
        )

    # ==============================================================
    # Restore selected backup
    # ==============================================================

    def _handle_restore_selected(self) -> None:
        """
        Restore the backup selected in the table.
        """

        self._hide_message()

        backup_path = (
            self._get_selected_backup()
        )

        if backup_path is None:
            self._show_error(
                "يجب اختيار نسخة احتياطية أولًا."
            )

            return

        if not self._confirm_restore(
            backup_path
        ):
            return

        self._restore_backup(
            backup_path
        )

    # ==============================================================
    # Restore external backup
    # ==============================================================

    def _handle_restore_external(self) -> None:
        """
        Select an external SQL file and restore it.
        """

        self._hide_message()

        selected_path, _ = QFileDialog.getOpenFileName(
            self,
            "اختيار نسخة احتياطية",
            "",
            "ملفات النسخ الاحتياطي SQL (*.sql)",
        )

        if not selected_path:
            return

        backup_path = Path(
            selected_path
        )

        if not self._confirm_restore(
            backup_path
        ):
            return

        self._restore_backup(
            backup_path
        )

    # ==============================================================
    # Restore implementation
    # ==============================================================

    def _restore_backup(
        self,
        backup_path: Path,
    ) -> None:
        """
        Perform the actual database restore.
        """

        self._set_busy(
            True
        )

        try:
            self._backup_service.restore_backup(
                actor=self._current_user,
                backup_file=backup_path,
            )

        except BackupPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except InvalidBackupFileError as error:
            self._show_error(
                str(error)
            )

            return

        except BackupToolNotFoundError as error:
            self._show_error(
                str(error)
            )

            return

        except BackupServiceError:
            logger.exception(
                "Failed to restore database backup."
            )

            self._show_error(
                "تعذر استعادة النسخة الاحتياطية."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.refresh_backups()

        self._show_success(
            "تمت استعادة قاعدة البيانات بنجاح."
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