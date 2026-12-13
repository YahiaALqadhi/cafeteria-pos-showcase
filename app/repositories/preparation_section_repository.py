import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)
from app.models.preparation_section import PreparationSection


class PreparationSectionRepositoryError(Exception):
    """Raised when a preparation section database operation fails."""

    pass


class PreparationSectionRepository:
    """
    Provides database operations for the PREPARATION_SECTION table.
    """

    @staticmethod
    def _row_to_section(row) -> PreparationSection:
        """
        Convert a database row into a PreparationSection model.
        """

        return PreparationSection(
            section_id=row[0],
            section_name=row[1],
            section_status=row[2],
        )

    def get_by_id(
        self,
        section_id: int,
    ) -> PreparationSection | None:
        """
        Return a preparation section by Section_ID,
        or None if it does not exist.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Section_ID,
                    Section_Name,
                    Section_Status
                FROM PREPARATION_SECTION
                WHERE Section_ID = ?
                """,
                (section_id,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_section(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise PreparationSectionRepositoryError(
                "تعذر جلب بيانات قسم التحضير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_all(self) -> list[PreparationSection]:
        """
        Return all preparation sections ordered by section name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Section_ID,
                    Section_Name,
                    Section_Status
                FROM PREPARATION_SECTION
                ORDER BY Section_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_section(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise PreparationSectionRepositoryError(
                "تعذر جلب أقسام التحضير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_active(self) -> list[PreparationSection]:
        """
        Return active preparation sections ordered by section name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Section_ID,
                    Section_Name,
                    Section_Status
                FROM PREPARATION_SECTION
                WHERE Section_Status = 'Active'
                ORDER BY Section_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_section(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise PreparationSectionRepositoryError(
                "تعذر جلب أقسام التحضير النشطة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def create(
        self,
        section: PreparationSection,
    ) -> PreparationSection:
        """
        Insert a new preparation section and return it
        with its generated Section_ID.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO PREPARATION_SECTION (
                    Section_Name,
                    Section_Status
                )
                VALUES (?, ?)
                """,
                (
                    section.section_name,
                    section.section_status,
                ),
            )

            connection.commit()

            section.section_id = cursor.lastrowid

            return section

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise PreparationSectionRepositoryError(
                "تعذر إضافة قسم التحضير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update(
        self,
        section: PreparationSection,
    ) -> None:
        """
        Update the name and status of an existing preparation section.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE PREPARATION_SECTION
                SET
                    Section_Name = ?,
                    Section_Status = ?
                WHERE Section_ID = ?
                """,
                (
                    section.section_name,
                    section.section_status,
                    section.section_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise PreparationSectionRepositoryError(
                "تعذر تحديث قسم التحضير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update_status(
        self,
        section_id: int,
        section_status: str,
    ) -> None:
        """
        Update only the status of a preparation section.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE PREPARATION_SECTION
                SET Section_Status = ?
                WHERE Section_ID = ?
                """,
                (
                    section_status,
                    section_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise PreparationSectionRepositoryError(
                "تعذر تحديث حالة قسم التحضير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)