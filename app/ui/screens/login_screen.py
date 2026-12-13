from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

from app.config.settings import (
    APP_NAME,
)
from app.models.user import User
from app.services.auth_service import (
    AuthService,
    AuthServiceError,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)


class LoginScreen(QWidget):
    """
    Application login screen.

    Responsibilities:
    - collect username and password,
    - authenticate through AuthService,
    - show the generic invalid-login message,
    - emit the authenticated User on success.
    """

    login_succeeded = Signal(object)

    def __init__(
        self,
        auth_service: AuthService | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._auth_service = (
            auth_service
            if auth_service is not None
            else AuthService()
        )

        self._build_ui()
        self._connect_signals()

        self.username_input.setFocus()

    def _build_ui(self) -> None:
        """
        Build the complete login interface.
        """

        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.setObjectName(
            "loginScreen"
        )

        root_layout = QHBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            32,
            32,
            32,
            32,
        )

        root_layout.setSpacing(
            0
        )

        # ----------------------------------------------------------
        # Horizontal centering
        # ----------------------------------------------------------

        root_layout.addSpacerItem(
            QSpacerItem(
                20,
                20,
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum,
            )
        )

        # ----------------------------------------------------------
        # Login card
        # ----------------------------------------------------------

        self.login_card = QFrame()

        self.login_card.setObjectName(
            "card"
        )

        self.login_card.setMinimumWidth(
            430
        )

        self.login_card.setMaximumWidth(
            520
        )

        card_layout = QVBoxLayout(
            self.login_card
        )

        card_layout.setContentsMargins(
            36,
            36,
            36,
            36,
        )

        card_layout.setSpacing(
            16
        )

        # ----------------------------------------------------------
        # Title
        # ----------------------------------------------------------

        self.title_label = QLabel(
            APP_NAME
        )

        self.title_label.setObjectName(
            "titleLabel"
        )

        self.title_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.title_label.setWordWrap(
            True
        )

        card_layout.addWidget(
            self.title_label
        )

        # ----------------------------------------------------------
        # Subtitle
        # ----------------------------------------------------------

        self.subtitle_label = QLabel(
            "تسجيل الدخول إلى النظام"
        )

        self.subtitle_label.setObjectName(
            "secondaryLabel"
        )

        self.subtitle_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        card_layout.addWidget(
            self.subtitle_label
        )

        card_layout.addSpacing(
            12
        )

        # ----------------------------------------------------------
        # Username
        # ----------------------------------------------------------

        self.username_label = QLabel(
            "اسم المستخدم"
        )

        card_layout.addWidget(
            self.username_label
        )

        self.username_input = QLineEdit()

        self.username_input.setPlaceholderText(
            "أدخل اسم المستخدم"
        )

        self.username_input.setClearButtonEnabled(
            True
        )

        self.username_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.username_input.setMaxLength(
            100
        )

        self.username_input.setAccessibleName(
            "اسم المستخدم"
        )

        card_layout.addWidget(
            self.username_input
        )

        # ----------------------------------------------------------
        # Password
        # ----------------------------------------------------------

        self.password_label = QLabel(
            "كلمة المرور"
        )

        card_layout.addWidget(
            self.password_label
        )

        self.password_input = QLineEdit()

        self.password_input.setPlaceholderText(
            "أدخل كلمة المرور"
        )

        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.password_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.password_input.setMaxLength(
            256
        )

        self.password_input.setAccessibleName(
            "كلمة المرور"
        )

        card_layout.addWidget(
            self.password_input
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

        card_layout.addWidget(
            self.error_label
        )

        # ----------------------------------------------------------
        # Login button
        # ----------------------------------------------------------

        self.login_button = QPushButton(
            "تسجيل الدخول"
        )

        self.login_button.setObjectName(
            "primaryButton"
        )

        self.login_button.setDefault(
            True
        )

        self.login_button.setAutoDefault(
            True
        )

        self.login_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.login_button.setAccessibleName(
            "تسجيل الدخول"
        )

        card_layout.addWidget(
            self.login_button
        )

        # ----------------------------------------------------------
        # Keyboard hint
        # ----------------------------------------------------------

        self.keyboard_hint_label = QLabel(
            "يمكنك الضغط على Enter لتسجيل الدخول"
        )

        self.keyboard_hint_label.setObjectName(
            "secondaryLabel"
        )

        self.keyboard_hint_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        card_layout.addWidget(
            self.keyboard_hint_label
        )

        root_layout.addWidget(
            self.login_card
        )

        root_layout.addSpacerItem(
            QSpacerItem(
                20,
                20,
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum,
            )
        )

    def _connect_signals(self) -> None:
        """
        Connect UI events to their handlers.
        """

        self.login_button.clicked.connect(
            self._handle_login
        )

        self.password_input.returnPressed.connect(
            self._handle_login
        )

        self.username_input.returnPressed.connect(
            self._focus_password
        )

        self.username_input.textChanged.connect(
            self._hide_error
        )

        self.password_input.textChanged.connect(
            self._hide_error
        )

    def _focus_password(self) -> None:
        """
        Move keyboard focus from username to password.
        """

        self.password_input.setFocus()

    def _hide_error(self) -> None:
        """
        Hide any previous error when the user edits the fields.
        """

        self.error_label.clear()

        self.error_label.hide()

    def _show_error(
        self,
        message: str,
    ) -> None:
        """
        Display a login error message.
        """

        self.error_label.setText(
            message
        )

        self.error_label.show()

    def _set_busy(
        self,
        busy: bool,
    ) -> None:
        """
        Temporarily disable controls while authentication runs.
        """

        self.username_input.setEnabled(
            not busy
        )

        self.password_input.setEnabled(
            not busy
        )

        self.login_button.setEnabled(
            not busy
        )

        if busy:
            self.login_button.setText(
                "جارٍ تسجيل الدخول..."
            )
        else:
            self.login_button.setText(
                "تسجيل الدخول"
            )

    def _handle_login(self) -> None:
        """
        Validate the form and authenticate the entered credentials.

        Empty fields receive specific guidance.

        Authentication failures intentionally use one generic
        message so the screen does not reveal whether a username
        exists or whether only the password is incorrect.
        """

        username = (
            self.username_input
            .text()
            .strip()
        )

        password = (
            self.password_input
            .text()
        )

        self._hide_error()

        # ----------------------------------------------------------
        # Local form validation
        # ----------------------------------------------------------

        if not username and not password:
            self._show_error(
                "يرجى إدخال اسم المستخدم وكلمة المرور."
            )

            self.username_input.setFocus()

            return

        if not username:
            self._show_error(
                "يرجى إدخال اسم المستخدم."
            )

            self.username_input.setFocus()

            return

        if not password:
            self._show_error(
                "يرجى إدخال كلمة المرور."
            )

            self.password_input.setFocus()

            return

        # ----------------------------------------------------------
        # Authentication
        # ----------------------------------------------------------

        self._set_busy(
            True
        )

        try:
            user = self._auth_service.authenticate(
                username,
                password,
            )

        except AuthServiceError:
            logger.exception(
                "Login operation failed because of "
                "an application or database error."
            )

            self._show_error(
                "تعذر تسجيل الدخول حاليًا. "
                "يرجى المحاولة مرة أخرى."
            )

            self.password_input.clear()

            self.password_input.setFocus()

            return

        finally:
            self._set_busy(
                False
            )

        if user is None:
            self._show_error(
                "اسم المستخدم أو كلمة المرور غير صحيحة."
            )

            self.password_input.clear()

            self.password_input.setFocus()

            return

        self._complete_successful_login(
            user
        )

    def _complete_successful_login(
        self,
        user: User,
    ) -> None:
        """
        Clear sensitive input and notify the application
        that authentication succeeded.
        """

        self.password_input.clear()

        self.login_succeeded.emit(
            user
        )

    def reset_form(self) -> None:
        """
        Reset the screen for a new login session.

        This will be used after logout.
        """

        self.username_input.clear()

        self.password_input.clear()

        self._hide_error()

        self.username_input.setFocus()