import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)
from app.models.cafeteria import Cafeteria


class CafeteriaRepositoryError(Exception):
    """Raised when a cafeteria database operation fails."""

    pass


class CafeteriaRepository:
    """
    Provides database operations for the CAFETERIA table.

    The current system is designed to manage one cafeteria only.
    """

    @staticmethod
    def _row_to_cafeteria(row) -> Cafeteria:
        """
        Convert a database row into a Cafeteria model.
        """

        return Cafeteria(
            cafeteria_id=row[0],
            cafeteria_name=row[1],
            cafeteria_logo=row[2],
            phone_number=row[3],
            address=row[4],
        )

    def get(self) -> Cafeteria | None:
        """
        Return the cafeteria settings record,
        or None if it has not been created yet.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Cafeteria_ID,
                    Cafeteria_Name,
                    Cafeteria_Logo,
                    Phone_Number,
                    Address
                FROM CAFETERIA
                ORDER BY Cafeteria_ID
                LIMIT 1
                """
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_cafeteria(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise CafeteriaRepositoryError(
                "تعذر جلب إعدادات الكافتيريا."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def create(
        self,
        cafeteria: Cafeteria,
    ) -> Cafeteria:
        """
        Insert the cafeteria settings record and return it
        with its generated Cafeteria_ID.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO CAFETERIA (
                    Cafeteria_Name,
                    Cafeteria_Logo,
                    Phone_Number,
                    Address
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    cafeteria.cafeteria_name,
                    cafeteria.cafeteria_logo,
                    cafeteria.phone_number,
                    cafeteria.address,
                ),
            )

            connection.commit()

            cafeteria.cafeteria_id = cursor.lastrowid

            return cafeteria

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise CafeteriaRepositoryError(
                "تعذر إنشاء إعدادات الكافتيريا."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update(
        self,
        cafeteria: Cafeteria,
    ) -> None:
        """
        Update the cafeteria settings record.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE CAFETERIA
                SET
                    Cafeteria_Name = ?,
                    Cafeteria_Logo = ?,
                    Phone_Number = ?,
                    Address = ?
                WHERE Cafeteria_ID = ?
                """,
                (
                    cafeteria.cafeteria_name,
                    cafeteria.cafeteria_logo,
                    cafeteria.phone_number,
                    cafeteria.address,
                    cafeteria.cafeteria_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise CafeteriaRepositoryError(
                "تعذر تحديث إعدادات الكافتيريا."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)