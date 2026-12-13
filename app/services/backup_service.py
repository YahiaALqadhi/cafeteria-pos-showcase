from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
import shutil
import subprocess

from app.config.settings import (
    BACKUPS_DIR,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
    MARIADB_CLIENT_PATH,
    MARIADB_DUMP_PATH,
)
from app.models.user import User


class BackupServiceError(Exception):
    """
    Base exception for backup and restore operations.
    """


class BackupPermissionError(PermissionError):
    """
    Raised when a non-Manager attempts to perform
    a backup or restore operation.
    """


class BackupToolNotFoundError(BackupServiceError):
    """
    Raised when MariaDB command-line tools cannot be found.
    """


class InvalidBackupFileError(ValueError):
    """
    Raised when a selected backup file is invalid.
    """


class BackupService:
    """
    Service responsible for MariaDB backup and restore.

    The service does not require XAMPP.

    XAMPP may be used as a development fallback when available.

    MariaDB tools are resolved in this order:

    1. Explicit environment/configuration path.
    2. System PATH.
    3. Standard MariaDB installation folders on Windows.
    4. XAMPP development installation, when available.

    Preferred modern commands:
        mariadb.exe
        mariadb-dump.exe

    Legacy compatible aliases are also accepted:
        mysql.exe
        mysqldump.exe
    """

    def __init__(
        self,
        mariadb_client_path: str | Path | None = None,
        mariadb_dump_path: str | Path | None = None,
    ):
        self._configured_client_path = (
            str(mariadb_client_path).strip()
            if mariadb_client_path
            else MARIADB_CLIENT_PATH
        )

        self._configured_dump_path = (
            str(mariadb_dump_path).strip()
            if mariadb_dump_path
            else MARIADB_DUMP_PATH
        )

    # ==============================================================
    # Permissions
    # ==============================================================

    @staticmethod
    def _require_manager(
        actor: User,
    ) -> None:
        """
        Allow backup and restore only for an active Manager.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type != "Manager"
        ):
            raise BackupPermissionError(
                "هذه العملية متاحة للمدير فقط."
            )

    # ==============================================================
    # Backup directory
    # ==============================================================

    @staticmethod
    def _ensure_backup_directory() -> None:
        """
        Create the persistent backup directory when necessary.
        """

        try:
            BACKUPS_DIR.mkdir(
                parents=True,
                exist_ok=True,
            )

        except OSError as error:
            raise BackupServiceError(
                "تعذر إنشاء مجلد النسخ الاحتياطية."
            ) from error

    # ==============================================================
    # MariaDB tool discovery
    # ==============================================================

    @staticmethod
    def _validate_explicit_tool(
        configured_path: str,
        tool_description: str,
    ) -> Path | None:
        """
        Validate an explicitly configured executable path.

        Empty configuration means automatic discovery.
        """

        if not configured_path:
            return None

        path = Path(
            configured_path
        ).expanduser()

        try:
            path = path.resolve(
                strict=True
            )

        except OSError as error:
            raise BackupToolNotFoundError(
                f"مسار {tool_description} المحدد غير موجود."
            ) from error

        if not path.is_file():
            raise BackupToolNotFoundError(
                f"مسار {tool_description} لا يشير إلى ملف صحيح."
            )

        return path

    @staticmethod
    def _find_in_path(
        executable_names: tuple[str, ...],
    ) -> Path | None:
        """
        Search for an executable using the Windows/system PATH.
        """

        for executable_name in executable_names:
            resolved = shutil.which(
                executable_name
            )

            if resolved:
                return Path(
                    resolved
                ).resolve()

        return None

    @staticmethod
    def _standard_mariadb_bin_directories() -> list[Path]:
        """
        Return likely MariaDB bin directories on Windows.

        Search order inside this fallback:
        1. Official MariaDB installations.
        2. XAMPP development installation.

        XAMPP is supported only as a development fallback;
        production does not depend on it.
        """

        candidates: list[Path] = []

        # ----------------------------------------------------------
        # Official MariaDB installations
        # ----------------------------------------------------------

        program_files_values = [
            os.getenv("PROGRAMFILES"),
            os.getenv("PROGRAMFILES(X86)"),
        ]

        for base_value in program_files_values:
            if not base_value:
                continue

            base_path = Path(
                base_value
            )

            if not base_path.is_dir():
                continue

            try:
                installations = list(
                    base_path.glob(
                        "MariaDB *"
                    )
                )

            except OSError:
                continue

            installations.sort(
                key=lambda path: path.name.lower(),
                reverse=True,
            )

            for installation in installations:
                bin_directory = (
                    installation
                    / "bin"
                )

                if (
                    bin_directory.is_dir()
                    and bin_directory not in candidates
                ):
                    candidates.append(
                        bin_directory
                    )

        # ----------------------------------------------------------
        # XAMPP development fallback
        # ----------------------------------------------------------

        xampp_bin_directory = Path(
            r"C:\xampp\mysql\bin"
        )

        if (
            xampp_bin_directory.is_dir()
            and xampp_bin_directory not in candidates
        ):
            candidates.append(
                xampp_bin_directory
            )

        return candidates

    @classmethod
    def _find_in_standard_installations(
        cls,
        executable_names: tuple[str, ...],
    ) -> Path | None:
        """
        Search standard MariaDB installation locations
        and the XAMPP development fallback.
        """

        for bin_directory in (
            cls._standard_mariadb_bin_directories()
        ):
            for executable_name in executable_names:
                candidate = (
                    bin_directory
                    / executable_name
                )

                if candidate.is_file():
                    try:
                        return candidate.resolve()

                    except OSError:
                        return candidate

        return None

    def _resolve_client_tool(self) -> Path:
        """
        Locate the MariaDB command-line client.
        """

        explicit = self._validate_explicit_tool(
            self._configured_client_path,
            "أداة MariaDB Client",
        )

        if explicit is not None:
            return explicit

        executable_names = (
            "mariadb.exe",
            "mariadb",
            "mysql.exe",
            "mysql",
        )

        # ----------------------------------------------------------
        # System PATH
        # ----------------------------------------------------------

        path_result = self._find_in_path(
            executable_names
        )

        if path_result is not None:
            return path_result

        # ----------------------------------------------------------
        # Official MariaDB installation / XAMPP fallback
        # ----------------------------------------------------------

        installation_result = (
            self._find_in_standard_installations(
                executable_names
            )
        )

        if installation_result is not None:
            return installation_result

        raise BackupToolNotFoundError(
            "تعذر العثور على أداة MariaDB Client. "
            "يجب تثبيت أدوات MariaDB أو تحديد مسارها "
            "في إعدادات النظام."
        )

    def _resolve_dump_tool(self) -> Path:
        """
        Locate the MariaDB dump utility.
        """

        explicit = self._validate_explicit_tool(
            self._configured_dump_path,
            "أداة MariaDB Dump",
        )

        if explicit is not None:
            return explicit

        executable_names = (
            "mariadb-dump.exe",
            "mariadb-dump",
            "mysqldump.exe",
            "mysqldump",
        )

        # ----------------------------------------------------------
        # System PATH
        # ----------------------------------------------------------

        path_result = self._find_in_path(
            executable_names
        )

        if path_result is not None:
            return path_result

        # ----------------------------------------------------------
        # Official MariaDB installation / XAMPP fallback
        # ----------------------------------------------------------

        installation_result = (
            self._find_in_standard_installations(
                executable_names
            )
        )

        if installation_result is not None:
            return installation_result

        raise BackupToolNotFoundError(
            "تعذر العثور على أداة MariaDB Dump. "
            "يجب تثبيت أدوات MariaDB أو تحديد مسارها "
            "في إعدادات النظام."
        )

    # ==============================================================
    # Subprocess environment
    # ==============================================================

    @staticmethod
    def _build_process_environment() -> dict[str, str]:
        """
        Build the child-process environment.

        The database password is passed through MYSQL_PWD
        rather than as a visible command-line argument.
        """

        process_environment = os.environ.copy()

        if DB_PASSWORD:
            process_environment[
                "MYSQL_PWD"
            ] = DB_PASSWORD

        else:
            process_environment.pop(
                "MYSQL_PWD",
                None,
            )

        return process_environment

    @staticmethod
    def _windows_startup_kwargs() -> dict:
        """
        Hide command windows when running in the packaged
        Windows application.

        On non-Windows platforms this returns no extra options.
        """

        if os.name != "nt":
            return {}

        creation_flags = getattr(
            subprocess,
            "CREATE_NO_WINDOW",
            0,
        )

        return {
            "creationflags": creation_flags,
        }

    # ==============================================================
    # Backup listing
    # ==============================================================

    def list_backups(
        self,
        actor: User,
    ) -> list[Path]:
        """
        Return SQL backups created in the application
        backup directory, newest first.
        """

        self._require_manager(
            actor
        )

        self._ensure_backup_directory()

        try:
            backup_files = [
                path
                for path in BACKUPS_DIR.glob(
                    "*.sql"
                )
                if path.is_file()
            ]

            backup_files.sort(
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )

            return backup_files

        except OSError as error:
            raise BackupServiceError(
                "تعذر قراءة النسخ الاحتياطية."
            ) from error

    # ==============================================================
    # Create backup
    # ==============================================================

    def create_backup(
        self,
        actor: User,
    ) -> Path:
        """
        Create a complete SQL backup of the application database.
        """

        self._require_manager(
            actor
        )

        self._ensure_backup_directory()

        dump_tool = (
            self._resolve_dump_tool()
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        output_path = (
            BACKUPS_DIR
            / (
                f"{DB_NAME}_"
                f"{timestamp}.sql"
            )
        )

        command = [
            str(dump_tool),

            "--host",
            DB_HOST,

            "--port",
            str(DB_PORT),

            "--user",
            DB_USER,

            "--single-transaction",
            "--skip-lock-tables",
            "--add-drop-table",
            "--default-character-set=utf8mb4",

            "--result-file",
            str(output_path),

            DB_NAME,
        ]

        try:
            result = subprocess.run(
                command,
                env=self._build_process_environment(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
                **self._windows_startup_kwargs(),
            )

        except OSError as error:
            raise BackupServiceError(
                "تعذر تشغيل أداة إنشاء النسخة الاحتياطية."
            ) from error

        if result.returncode != 0:
            try:
                output_path.unlink(
                    missing_ok=True
                )

            except OSError:
                pass

            raise BackupServiceError(
                "فشل إنشاء النسخة الاحتياطية."
            )

        try:
            backup_is_valid = (
                output_path.is_file()
                and output_path.stat().st_size > 0
            )

        except OSError:
            backup_is_valid = False

        if not backup_is_valid:
            try:
                output_path.unlink(
                    missing_ok=True
                )

            except OSError:
                pass

            raise BackupServiceError(
                "لم يتم إنشاء ملف النسخة الاحتياطية بصورة صحيحة."
            )

        return output_path

    # ==============================================================
    # Backup validation
    # ==============================================================

    @staticmethod
    def _validate_backup_file(
        backup_file: str | Path,
    ) -> Path:
        """
        Validate a SQL backup before restore.
        """

        path = Path(
            backup_file
        ).expanduser()

        try:
            path = path.resolve(
                strict=True
            )

        except OSError as error:
            raise InvalidBackupFileError(
                "ملف النسخة الاحتياطية غير موجود."
            ) from error

        if not path.is_file():
            raise InvalidBackupFileError(
                "مسار النسخة الاحتياطية غير صحيح."
            )

        if path.suffix.lower() != ".sql":
            raise InvalidBackupFileError(
                "يجب أن تكون النسخة الاحتياطية بصيغة SQL."
            )

        try:
            if path.stat().st_size <= 0:
                raise InvalidBackupFileError(
                    "ملف النسخة الاحتياطية فارغ."
                )

        except OSError as error:
            raise InvalidBackupFileError(
                "تعذر قراءة ملف النسخة الاحتياطية."
            ) from error

        return path

    # ==============================================================
    # Restore
    # ==============================================================

    def restore_backup(
        self,
        actor: User,
        backup_file: str | Path,
    ) -> None:
        """
        Restore the application database from a SQL backup.

        The caller/UI is responsible for obtaining explicit
        confirmation from the Manager before invoking this method.
        """

        self._require_manager(
            actor
        )

        backup_path = (
            self._validate_backup_file(
                backup_file
            )
        )

        client_tool = (
            self._resolve_client_tool()
        )

        command = [
            str(client_tool),

            "--host",
            DB_HOST,

            "--port",
            str(DB_PORT),

            "--user",
            DB_USER,

            "--default-character-set=utf8mb4",

            DB_NAME,
        ]

        try:
            with backup_path.open(
                "rb"
            ) as backup_stream:
                result = subprocess.run(
                    command,
                    stdin=backup_stream,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    env=self._build_process_environment(),
                    check=False,
                    **self._windows_startup_kwargs(),
                )

        except OSError as error:
            raise BackupServiceError(
                "تعذر تنفيذ استعادة قاعدة البيانات."
            ) from error

        if result.returncode != 0:
            raise BackupServiceError(
                "فشلت عملية استعادة قاعدة البيانات."
            )