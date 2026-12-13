from pathlib import Path
import shutil
import uuid

from app.config.settings import (
    CAFETERIA_ASSETS_DIR,
)
from app.models.cafeteria import Cafeteria
from app.models.user import User
from app.repositories.cafeteria_repository import (
    CafeteriaRepository,
    CafeteriaRepositoryError,
)
from app.utils.validators import (
    validate_required_text,
)


class CafeteriaServiceError(Exception):
    """
    Raised when a cafeteria settings operation fails.
    """


class CafeteriaPermissionError(PermissionError):
    """
    Raised when the current user is not permitted
    to perform a cafeteria operation.
    """


class InvalidCafeteriaLogoError(ValueError):
    """
    Raised when the selected cafeteria logo is invalid.
    """


class CafeteriaService:
    """
    Business service for the single cafeteria record.

    Responsibilities:
    - allow active Manager/Cashier to read cafeteria data,
    - allow only an active Manager to modify it,
    - enforce the single-cafeteria-record rule,
    - store selected logos in persistent application storage.
    """

    _ALLOWED_LOGO_EXTENSIONS = {
        ".png",
        ".jpg",
        ".jpeg",
    }

    def __init__(
        self,
        repository: CafeteriaRepository | None = None,
    ):
        self._repository = (
            repository
            if repository is not None
            else CafeteriaRepository()
        )

    # ==============================================================
    # Permissions
    # ==============================================================

    @staticmethod
    def _require_active_user(
        actor: User,
    ) -> None:
        """
        Active Manager and Cashier may read cafeteria information.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type not in {
                "Manager",
                "Cashier",
            }
        ):
            raise CafeteriaPermissionError(
                "المستخدم غير مصرح له بالوصول إلى بيانات الكافتيريا."
            )

    @staticmethod
    def _require_manager(
        actor: User,
    ) -> None:
        """
        Only an active Manager may modify cafeteria information.
        """

        if (
            actor.account_status != "Active"
            or actor.user_type != "Manager"
        ):
            raise CafeteriaPermissionError(
                "هذه العملية متاحة للمدير فقط."
            )

    # ==============================================================
    # Normalization
    # ==============================================================

    @staticmethod
    def _normalize_optional_text(
        value: str | None,
    ) -> str | None:
        """
        Convert empty optional strings to None.
        """

        if value is None:
            return None

        normalized = value.strip()

        if not normalized:
            return None

        return normalized

    # ==============================================================
    # Logo helpers
    # ==============================================================

    @classmethod
    def _validate_logo_source(
        cls,
        logo_path: str | Path,
    ) -> Path:
        """
        Validate a logo selected by the Manager.
        """

        path = Path(
            logo_path
        ).expanduser()

        try:
            resolved_path = path.resolve(
                strict=True
            )

        except OSError as error:
            raise InvalidCafeteriaLogoError(
                "ملف شعار الكافتيريا غير موجود."
            ) from error

        if not resolved_path.is_file():
            raise InvalidCafeteriaLogoError(
                "مسار شعار الكافتيريا لا يشير إلى ملف صحيح."
            )

        if (
            resolved_path.suffix.lower()
            not in cls._ALLOWED_LOGO_EXTENSIONS
        ):
            raise InvalidCafeteriaLogoError(
                "صيغة شعار الكافتيريا غير مدعومة. "
                "الصيغ المدعومة هي PNG وJPG وJPEG."
            )

        return resolved_path

    @staticmethod
    def _is_managed_logo(
        logo_path: str | Path | None,
    ) -> bool:
        """
        Check whether a logo belongs to the application's
        managed assets directory.
        """

        if not logo_path:
            return False

        try:
            logo = Path(
                logo_path
            ).resolve()

            assets_dir = (
                CAFETERIA_ASSETS_DIR.resolve()
            )

            logo.relative_to(
                assets_dir
            )

            return True

        except (
            OSError,
            ValueError,
        ):
            return False

    @staticmethod
    def _paths_equal(
        first: str | Path,
        second: str | Path,
    ) -> bool:
        """
        Compare two filesystem paths.
        """

        try:
            return (
                Path(first).resolve()
                == Path(second).resolve()
            )

        except OSError:
            return False

    @classmethod
    def _paths_equal_optional(
        cls,
        first: str | Path | None,
        second: str | Path | None,
    ) -> bool:
        """
        Compare two optional filesystem paths.
        """

        if first is None and second is None:
            return True

        if first is None or second is None:
            return False

        return cls._paths_equal(
            first,
            second,
        )

    @classmethod
    def _delete_managed_logo(
        cls,
        logo_path: str | Path | None,
    ) -> None:
        """
        Delete an old logo only when it belongs to
        the application's managed storage.

        External user files are never deleted.
        """

        if not cls._is_managed_logo(
            logo_path
        ):
            return

        try:
            Path(
                logo_path
            ).unlink(
                missing_ok=True
            )

        except OSError:
            # Failure to clean an old logo should not invalidate
            # already-saved cafeteria settings.
            pass

    @classmethod
    def _copy_logo_to_managed_storage(
        cls,
        source_logo: str | Path,
    ) -> Path:
        """
        Copy a selected logo into persistent application storage.
        """

        source_path = cls._validate_logo_source(
            source_logo
        )

        try:
            CAFETERIA_ASSETS_DIR.mkdir(
                parents=True,
                exist_ok=True,
            )

        except OSError as error:
            raise CafeteriaServiceError(
                "تعذر إنشاء مجلد ملفات الكافتيريا."
            ) from error

        try:
            assets_dir = (
                CAFETERIA_ASSETS_DIR.resolve()
            )

        except OSError as error:
            raise CafeteriaServiceError(
                "تعذر الوصول إلى مجلد ملفات الكافتيريا."
            ) from error

        # The logo is already managed by the application.
        try:
            source_path.relative_to(
                assets_dir
            )

            return source_path

        except ValueError:
            pass

        extension = (
            source_path.suffix.lower()
        )

        destination = (
            assets_dir
            / (
                "cafeteria_logo_"
                + uuid.uuid4().hex
                + extension
            )
        )

        try:
            shutil.copy2(
                source_path,
                destination,
            )

        except OSError as error:
            raise CafeteriaServiceError(
                "تعذر حفظ شعار الكافتيريا داخل ملفات التطبيق."
            ) from error

        return destination

    # ==============================================================
    # Read
    # ==============================================================

    def get(
        self,
        actor: User,
    ) -> Cafeteria | None:
        """
        Return the single cafeteria record.
        """

        self._require_active_user(
            actor
        )

        try:
            return self._repository.get()

        except CafeteriaRepositoryError as error:
            raise CafeteriaServiceError(
                "تعذر جلب بيانات الكافتيريا."
            ) from error

    # ==============================================================
    # Create
    # ==============================================================

    def create(
        self,
        actor: User,
        cafeteria_name: str,
        cafeteria_logo: str | None = None,
        phone_number: str | None = None,
        address: str | None = None,
    ) -> Cafeteria:
        """
        Create the single cafeteria record.
        """

        self._require_manager(
            actor
        )

        cafeteria_name = validate_required_text(
            cafeteria_name,
            "اسم الكافتيريا",
        )

        phone_number = self._normalize_optional_text(
            phone_number
        )

        address = self._normalize_optional_text(
            address
        )

        try:
            current = self._repository.get()

        except CafeteriaRepositoryError as error:
            raise CafeteriaServiceError(
                "تعذر قراءة إعدادات الكافتيريا الحالية."
            ) from error

        if current is not None:
            raise CafeteriaServiceError(
                "إعدادات الكافتيريا موجودة بالفعل."
            )

        managed_logo_path: str | None = None
        copied_logo: Path | None = None

        if cafeteria_logo:
            copied_logo = (
                self._copy_logo_to_managed_storage(
                    cafeteria_logo
                )
            )

            managed_logo_path = str(
                copied_logo
            )

        cafeteria = Cafeteria(
            cafeteria_id=None,
            cafeteria_name=cafeteria_name,
            cafeteria_logo=managed_logo_path,
            phone_number=phone_number,
            address=address,
        )

        try:
            return self._repository.create(
                cafeteria
            )

        except CafeteriaRepositoryError as error:
            if copied_logo is not None:
                try:
                    copied_logo.unlink(
                        missing_ok=True
                    )
                except OSError:
                    pass

            raise CafeteriaServiceError(
                "تعذر إنشاء إعدادات الكافتيريا."
            ) from error

        except Exception:
            if copied_logo is not None:
                try:
                    copied_logo.unlink(
                        missing_ok=True
                    )
                except OSError:
                    pass

            raise

    # ==============================================================
    # Update
    # ==============================================================

    def update(
        self,
        actor: User,
        cafeteria_id: int,
        cafeteria_name: str,
        cafeteria_logo: str | None = None,
        phone_number: str | None = None,
        address: str | None = None,
    ) -> Cafeteria:
        """
        Update the existing cafeteria record.
        """

        self._require_manager(
            actor
        )

        if (
            isinstance(cafeteria_id, bool)
            or not isinstance(cafeteria_id, int)
            or cafeteria_id <= 0
        ):
            raise CafeteriaServiceError(
                "معرف الكافتيريا غير صحيح."
            )

        cafeteria_name = validate_required_text(
            cafeteria_name,
            "اسم الكافتيريا",
        )

        phone_number = self._normalize_optional_text(
            phone_number
        )

        address = self._normalize_optional_text(
            address
        )

        try:
            current = self._repository.get()

        except CafeteriaRepositoryError as error:
            raise CafeteriaServiceError(
                "تعذر قراءة إعدادات الكافتيريا الحالية."
            ) from error

        if current is None:
            raise CafeteriaServiceError(
                "إعدادات الكافتيريا غير موجودة."
            )

        if current.cafeteria_id != cafeteria_id:
            raise CafeteriaServiceError(
                "معرف الكافتيريا غير صحيح."
            )

        old_logo_path = (
            current.cafeteria_logo
        )

        new_logo_path: str | None = None
        copied_logo: Path | None = None

        # ----------------------------------------------------------
        # Keep existing managed logo
        # ----------------------------------------------------------

        if (
            cafeteria_logo
            and old_logo_path
            and self._paths_equal(
                cafeteria_logo,
                old_logo_path,
            )
            and self._is_managed_logo(
                old_logo_path
            )
        ):
            new_logo_path = str(
                Path(
                    old_logo_path
                ).resolve()
            )

        # ----------------------------------------------------------
        # New/replacement logo
        # ----------------------------------------------------------

        elif cafeteria_logo:
            copied_logo = (
                self._copy_logo_to_managed_storage(
                    cafeteria_logo
                )
            )

            new_logo_path = str(
                copied_logo
            )

        # ----------------------------------------------------------
        # No logo
        # ----------------------------------------------------------

        else:
            new_logo_path = None

        cafeteria = Cafeteria(
            cafeteria_id=cafeteria_id,
            cafeteria_name=cafeteria_name,
            cafeteria_logo=new_logo_path,
            phone_number=phone_number,
            address=address,
        )

        try:
            # Repository.update() receives the Cafeteria model.
            # It updates the database and returns None.
            self._repository.update(
                cafeteria
            )

        except CafeteriaRepositoryError as error:
            if copied_logo is not None:
                try:
                    copied_logo.unlink(
                        missing_ok=True
                    )
                except OSError:
                    pass

            raise CafeteriaServiceError(
                "تعذر تحديث إعدادات الكافتيريا."
            ) from error

        except Exception:
            if copied_logo is not None:
                try:
                    copied_logo.unlink(
                        missing_ok=True
                    )
                except OSError:
                    pass

            raise

        # Only delete the old managed logo after the DB update
        # has succeeded.
        if (
            old_logo_path
            and not self._paths_equal_optional(
                old_logo_path,
                new_logo_path,
            )
        ):
            self._delete_managed_logo(
                old_logo_path
            )

        return cafeteria

    # ==============================================================
    # Save
    # ==============================================================

    def save(
        self,
        actor: User,
        cafeteria_name: str,
        cafeteria_logo: str | None = None,
        phone_number: str | None = None,
        address: str | None = None,
    ) -> Cafeteria:
        """
        Create the cafeteria record when it does not exist,
        otherwise update the existing record.
        """

        self._require_manager(
            actor
        )

        try:
            current = self._repository.get()

        except CafeteriaRepositoryError as error:
            raise CafeteriaServiceError(
                "تعذر قراءة إعدادات الكافتيريا الحالية."
            ) from error

        if current is None:
            return self.create(
                actor=actor,
                cafeteria_name=cafeteria_name,
                cafeteria_logo=cafeteria_logo,
                phone_number=phone_number,
                address=address,
            )

        if current.cafeteria_id is None:
            raise CafeteriaServiceError(
                "معرف الكافتيريا غير صحيح."
            )

        return self.update(
            actor=actor,
            cafeteria_id=current.cafeteria_id,
            cafeteria_name=cafeteria_name,
            cafeteria_logo=cafeteria_logo,
            phone_number=phone_number,
            address=address,
        )