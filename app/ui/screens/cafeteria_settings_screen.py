from pathlib import Path

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.models.user import User
from app.services.cafeteria_service import (
    CafeteriaPermissionError,
    CafeteriaService,
    CafeteriaServiceError,
    InvalidCafeteriaLogoError,
)
from app.utils.logger import get_logger
from app.utils.validators import ValidationError


logger = get_logger(__name__)


class CafeteriaSettingsScreen(QWidget):
    """
    Manager screen for cafeteria information.

    Responsibilities:
    - display current cafeteria settings,
    - create settings when no record exists,
    - update existing settings,
    - select or remove the cafeteria logo path.
    """

    back_requested = Signal()

    settings_saved = Signal(object)

    def __init__(
        self,
        current_user: User,
        cafeteria_service: CafeteriaService | None = None,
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

        self._cafeteria_service = (
            cafeteria_service
            if cafeteria_service is not None
            else CafeteriaService()
        )

        self._selected_logo_path: str | None = None

        self._build_ui()
        self._connect_signals()

        self.load_settings()

    def _build_ui(self) -> None:
        """
        Build the complete cafeteria-settings interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "cafeteriaSettingsScreen"
        )

        root_layout = QVBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            40,
            32,
            40,
            32,
        )

        root_layout.setSpacing(
            16
        )

        # ----------------------------------------------------------
        # Header
        # ----------------------------------------------------------

        header_layout = QHBoxLayout()

        self.title_label = QLabel(
            "إعدادات الكافتيريا"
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
            "تُستخدم هذه البيانات في الفواتير والطباعة "
            "وملفات PDF الخاصة بالكافتيريا."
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
        # Cafeteria name
        # ----------------------------------------------------------

        cafeteria_name_label = QLabel(
            "اسم الكافتيريا"
        )

        root_layout.addWidget(
            cafeteria_name_label
        )

        self.cafeteria_name_input = QLineEdit()

        self.cafeteria_name_input.setPlaceholderText(
            "أدخل اسم الكافتيريا"
        )

        self.cafeteria_name_input.setClearButtonEnabled(
            True
        )

        self.cafeteria_name_input.setMaxLength(
            150
        )

        self.cafeteria_name_input.setAccessibleName(
            "اسم الكافتيريا"
        )

        root_layout.addWidget(
            self.cafeteria_name_input
        )

        # ----------------------------------------------------------
        # Phone number
        # ----------------------------------------------------------

        phone_label = QLabel(
            "رقم الهاتف"
        )

        root_layout.addWidget(
            phone_label
        )

        self.phone_input = QLineEdit()

        self.phone_input.setPlaceholderText(
            "أدخل رقم الهاتف - اختياري"
        )

        self.phone_input.setClearButtonEnabled(
            True
        )

        self.phone_input.setMaxLength(
            50
        )

        self.phone_input.setAccessibleName(
            "رقم الهاتف"
        )

        root_layout.addWidget(
            self.phone_input
        )

        # ----------------------------------------------------------
        # Address
        # ----------------------------------------------------------

        address_label = QLabel(
            "العنوان"
        )

        root_layout.addWidget(
            address_label
        )

        self.address_input = QLineEdit()

        self.address_input.setPlaceholderText(
            "أدخل عنوان الكافتيريا - اختياري"
        )

        self.address_input.setClearButtonEnabled(
            True
        )

        self.address_input.setMaxLength(
            255
        )

        self.address_input.setAccessibleName(
            "عنوان الكافتيريا"
        )

        root_layout.addWidget(
            self.address_input
        )

        # ----------------------------------------------------------
        # Logo
        # ----------------------------------------------------------

        logo_label = QLabel(
            "شعار الكافتيريا"
        )

        root_layout.addWidget(
            logo_label
        )

        logo_layout = QHBoxLayout()

        logo_layout.setSpacing(
            10
        )

        self.logo_path_input = QLineEdit()

        self.logo_path_input.setPlaceholderText(
            "لم يتم اختيار شعار"
        )

        self.logo_path_input.setReadOnly(
            True
        )

        self.logo_path_input.setAccessibleName(
            "مسار شعار الكافتيريا"
        )

        logo_layout.addWidget(
            self.logo_path_input,
            1,
        )

        self.choose_logo_button = QPushButton(
            "اختيار شعار"
        )

        self.choose_logo_button.setMinimumWidth(
            140
        )

        self.choose_logo_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        logo_layout.addWidget(
            self.choose_logo_button
        )

        self.remove_logo_button = QPushButton(
            "إزالة الشعار"
        )

        self.remove_logo_button.setMinimumWidth(
            140
        )

        self.remove_logo_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        logo_layout.addWidget(
            self.remove_logo_button
        )

        root_layout.addLayout(
            logo_layout
        )

        logo_note = QLabel(
            "يمكن اختيار ملف صورة PNG أو JPG أو JPEG. "
            "إذا لم يتم تحديد شعار فلن يظهر شعار في الفاتورة."
        )

        logo_note.setObjectName(
            "secondaryLabel"
        )

        logo_note.setWordWrap(
            True
        )

        root_layout.addWidget(
            logo_note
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
        # Actions
        # ----------------------------------------------------------

        actions_layout = QHBoxLayout()

        actions_layout.setSpacing(
            10
        )

        self.save_button = QPushButton(
            "حفظ الإعدادات"
        )

        self.save_button.setObjectName(
            "primaryButton"
        )

        self.save_button.setMinimumWidth(
            170
        )

        self.save_button.setMinimumHeight(
            56
        )

        self.save_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.save_button
        )

        self.reload_button = QPushButton(
            "إعادة تحميل"
        )

        self.reload_button.setMinimumWidth(
            140
        )

        self.reload_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        actions_layout.addWidget(
            self.reload_button
        )

        actions_layout.addStretch()

        root_layout.addLayout(
            actions_layout
        )

        root_layout.addStretch()

    def _connect_signals(self) -> None:
        """
        Connect screen controls.
        """

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        self.choose_logo_button.clicked.connect(
            self._handle_choose_logo
        )

        self.remove_logo_button.clicked.connect(
            self._handle_remove_logo
        )

        self.save_button.clicked.connect(
            self._handle_save
        )

        self.reload_button.clicked.connect(
            self.load_settings
        )

        self.cafeteria_name_input.textChanged.connect(
            self._hide_message
        )

        self.phone_input.textChanged.connect(
            self._hide_message
        )

        self.address_input.textChanged.connect(
            self._hide_message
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
        Disable controls while loading or saving settings.
        """

        self.cafeteria_name_input.setEnabled(
            not busy
        )

        self.phone_input.setEnabled(
            not busy
        )

        self.address_input.setEnabled(
            not busy
        )

        self.choose_logo_button.setEnabled(
            not busy
        )

        self.remove_logo_button.setEnabled(
            not busy
        )

        self.save_button.setEnabled(
            not busy
        )

        self.reload_button.setEnabled(
            not busy
        )

        self.back_button.setEnabled(
            not busy
        )

        if busy:
            self.save_button.setText(
                "جارٍ الحفظ..."
            )
        else:
            self.save_button.setText(
                "حفظ الإعدادات"
            )

    # ==============================================================
    # Load settings
    # ==============================================================

    def load_settings(self) -> None:
        """
        Load current cafeteria settings from the service.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            cafeteria = (
                self._cafeteria_service.get(
                    self._current_user
                )
            )

        except CafeteriaPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except CafeteriaServiceError:
            logger.exception(
                "Failed to load cafeteria settings."
            )

            self._show_error(
                "تعذر جلب إعدادات الكافتيريا."
            )

            return

        finally:
            self._set_busy(
                False
            )

        if cafeteria is None:
            self.cafeteria_name_input.clear()
            self.phone_input.clear()
            self.address_input.clear()

            self._selected_logo_path = None

            self.logo_path_input.clear()

            return

        self.cafeteria_name_input.setText(
            cafeteria.cafeteria_name
        )

        self.phone_input.setText(
            cafeteria.phone_number
            or ""
        )

        self.address_input.setText(
            cafeteria.address
            or ""
        )

        self._selected_logo_path = (
            cafeteria.cafeteria_logo
        )

        self.logo_path_input.setText(
            cafeteria.cafeteria_logo
            or ""
        )

    # ==============================================================
    # Logo
    # ==============================================================

    def _handle_choose_logo(self) -> None:
        """
        Ask the Manager to select an image file.
        """

        self._hide_message()

        selected_path, _ = QFileDialog.getOpenFileName(
            self,
            "اختيار شعار الكافتيريا",
            "",
            (
                "Image Files (*.png *.jpg *.jpeg);;"
                "PNG Files (*.png);;"
                "JPEG Files (*.jpg *.jpeg)"
            ),
        )

        if not selected_path:
            return

        logo_path = Path(
            selected_path
        )

        if not logo_path.is_file():
            self._show_error(
                "ملف الشعار المحدد غير موجود."
            )

            return

        if logo_path.suffix.lower() not in {
            ".png",
            ".jpg",
            ".jpeg",
        }:
            self._show_error(
                "صيغة ملف الشعار غير مدعومة."
            )

            return

        resolved_path = str(
            logo_path.resolve()
        )

        self._selected_logo_path = (
            resolved_path
        )

        self.logo_path_input.setText(
            resolved_path
        )

    def _handle_remove_logo(self) -> None:
        """
        Remove the currently selected logo.
        """

        self._hide_message()

        self._selected_logo_path = None

        self.logo_path_input.clear()

    # ==============================================================
    # Save
    # ==============================================================

    def _handle_save(self) -> None:
        """
        Create or update the cafeteria settings.
        """

        self._hide_message()

        self._set_busy(
            True
        )

        try:
            cafeteria = (
                self._cafeteria_service.save(
                    actor=self._current_user,
                    cafeteria_name=(
                        self.cafeteria_name_input.text()
                    ),
                    cafeteria_logo=(
                        self._selected_logo_path
                    ),
                    phone_number=(
                        self.phone_input.text()
                    ),
                    address=(
                        self.address_input.text()
                    ),
                )
            )

        except ValidationError as error:
            self._show_error(
                str(error)
            )

            return

        except InvalidCafeteriaLogoError as error:
            self._show_error(
                str(error)
            )

            return

        except CafeteriaPermissionError as error:
            self._show_error(
                str(error)
            )

            return

        except CafeteriaServiceError:
            logger.exception(
                "Failed to save cafeteria settings."
            )

            self._show_error(
                "تعذر حفظ إعدادات الكافتيريا."
            )

            return

        finally:
            self._set_busy(
                False
            )

        self.cafeteria_name_input.setText(
            cafeteria.cafeteria_name
        )

        self.phone_input.setText(
            cafeteria.phone_number
            or ""
        )

        self.address_input.setText(
            cafeteria.address
            or ""
        )

        self._selected_logo_path = (
            cafeteria.cafeteria_logo
        )

        self.logo_path_input.setText(
            cafeteria.cafeteria_logo
            or ""
        )

        self._show_success(
            "تم حفظ إعدادات الكافتيريا بنجاح."
        )

        self.settings_saved.emit(
            cafeteria
        )

    # ==============================================================
    # Current user
    # ==============================================================

    def update_current_user(
        self,
        user: User,
    ) -> None:
        """
        Replace the current authenticated Manager.
        """

        if (
            user.user_type != "Manager"
            or user.account_status != "Active"
        ):
            raise ValueError(
                "يجب أن يكون المستخدم مديرًا نشطًا."
            )

        self._current_user = user