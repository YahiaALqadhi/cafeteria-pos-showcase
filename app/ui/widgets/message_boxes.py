from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMessageBox,
    QPushButton,
    QWidget,
)


class ArabicMessageBox:
    """
    Centralized Arabic message boxes for the application.

    This class prevents the application's own dialogs from
    displaying Windows/Qt default English button labels such as:

    - Yes
    - No
    - OK
    - Cancel

    All application-controlled message boxes use explicit
    Arabic labels regardless of the Windows display language.
    """

    @staticmethod
    def _create_box(
        parent: QWidget | None,
        icon: QMessageBox.Icon,
        title: str,
        message: str,
    ) -> QMessageBox:
        """
        Create a right-to-left Arabic message box.
        """

        box = QMessageBox(
            parent
        )

        box.setWindowTitle(
            title
        )

        box.setText(
            message
        )

        box.setIcon(
            icon
        )

        box.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        box.setTextFormat(
            Qt.TextFormat.PlainText
        )

        box.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        return box

    # ==============================================================
    # Information
    # ==============================================================

    @classmethod
    def information(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
    ) -> None:
        """
        Show an informational message with an Arabic OK button.
        """

        box = cls._create_box(
            parent=parent,
            icon=QMessageBox.Icon.Information,
            title=title,
            message=message,
        )

        ok_button = box.addButton(
            "موافق",
            QMessageBox.ButtonRole.AcceptRole,
        )

        ok_button.setObjectName(
            "primaryButton"
        )

        ok_button.setMinimumWidth(
            110
        )

        ok_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        box.setDefaultButton(
            ok_button
        )

        box.exec()

    # ==============================================================
    # Warning
    # ==============================================================

    @classmethod
    def warning(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
    ) -> None:
        """
        Show a warning message with an Arabic OK button.
        """

        box = cls._create_box(
            parent=parent,
            icon=QMessageBox.Icon.Warning,
            title=title,
            message=message,
        )

        ok_button = box.addButton(
            "موافق",
            QMessageBox.ButtonRole.AcceptRole,
        )

        ok_button.setMinimumWidth(
            110
        )

        ok_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        box.setDefaultButton(
            ok_button
        )

        box.exec()

    # ==============================================================
    # Critical error
    # ==============================================================

    @classmethod
    def critical(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
    ) -> None:
        """
        Show an error message with an Arabic OK button.
        """

        box = cls._create_box(
            parent=parent,
            icon=QMessageBox.Icon.Critical,
            title=title,
            message=message,
        )

        ok_button = box.addButton(
            "موافق",
            QMessageBox.ButtonRole.AcceptRole,
        )

        ok_button.setObjectName(
            "dangerButton"
        )

        ok_button.setMinimumWidth(
            110
        )

        ok_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        box.setDefaultButton(
            ok_button
        )

        box.exec()

    # ==============================================================
    # Yes / No confirmation
    # ==============================================================

    @classmethod
    def question(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
        yes_text: str = "نعم",
        no_text: str = "لا",
    ) -> bool:
        """
        Ask a Yes/No question using explicit Arabic buttons.

        Returns:
            True  -> user selected Yes.
            False -> user selected No or closed the dialog.
        """

        box = cls._create_box(
            parent=parent,
            icon=QMessageBox.Icon.Question,
            title=title,
            message=message,
        )

        yes_button = box.addButton(
            yes_text,
            QMessageBox.ButtonRole.YesRole,
        )

        no_button = box.addButton(
            no_text,
            QMessageBox.ButtonRole.NoRole,
        )

        yes_button.setObjectName(
            "primaryButton"
        )

        yes_button.setMinimumWidth(
            110
        )

        no_button.setMinimumWidth(
            110
        )

        yes_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        no_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        box.setDefaultButton(
            no_button
        )

        box.setEscapeButton(
            no_button
        )

        box.exec()

        return (
            box.clickedButton()
            is yes_button
        )

    # ==============================================================
    # Confirm / Cancel
    # ==============================================================

    @classmethod
    def confirm(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
        confirm_text: str = "تأكيد",
        cancel_text: str = "إلغاء",
        destructive: bool = False,
    ) -> bool:
        """
        Show a confirmation dialog with customizable Arabic buttons.

        Useful for actions such as:
        - voiding an invoice,
        - restoring a backup,
        - cancelling a current sale,
        - disabling an account.

        When destructive=True, the confirmation button receives
        the application's danger-button style.
        """

        box = cls._create_box(
            parent=parent,
            icon=QMessageBox.Icon.Warning,
            title=title,
            message=message,
        )

        confirm_button = box.addButton(
            confirm_text,
            QMessageBox.ButtonRole.AcceptRole,
        )

        cancel_button = box.addButton(
            cancel_text,
            QMessageBox.ButtonRole.RejectRole,
        )

        if destructive:
            confirm_button.setObjectName(
                "dangerButton"
            )
        else:
            confirm_button.setObjectName(
                "primaryButton"
            )

        confirm_button.setMinimumWidth(
            130
        )

        cancel_button.setMinimumWidth(
            110
        )

        confirm_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        cancel_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        # For destructive operations, the safe action is the default.
        box.setDefaultButton(
            cancel_button
        )

        box.setEscapeButton(
            cancel_button
        )

        box.exec()

        return (
            box.clickedButton()
            is confirm_button
        )