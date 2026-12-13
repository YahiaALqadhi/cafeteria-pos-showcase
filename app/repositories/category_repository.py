import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)
from app.models.category import Category


class CategoryRepositoryError(Exception):
    """Raised when a category database operation fails."""

    pass


class CategoryRepository:
    """
    Provides database operations for the CATEGORY table.
    """

    @staticmethod
    def _row_to_category(row) -> Category:
        """
        Convert a database row into a Category model.
        """

        return Category(
            category_id=row[0],
            category_name=row[1],
            category_status=row[2],
        )

    def get_by_id(self, category_id: int) -> Category | None:
        """
        Return a category by Category_ID, or None if it does not exist.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Category_ID,
                    Category_Name,
                    Category_Status
                FROM CATEGORY
                WHERE Category_ID = ?
                """,
                (category_id,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_category(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise CategoryRepositoryError(
                "تعذر جلب بيانات التصنيف."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_all(self) -> list[Category]:
        """
        Return all categories ordered by category name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Category_ID,
                    Category_Name,
                    Category_Status
                FROM CATEGORY
                ORDER BY Category_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_category(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise CategoryRepositoryError(
                "تعذر جلب التصنيفات."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_active(self) -> list[Category]:
        """
        Return active categories ordered by category name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Category_ID,
                    Category_Name,
                    Category_Status
                FROM CATEGORY
                WHERE Category_Status = 'Active'
                ORDER BY Category_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_category(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise CategoryRepositoryError(
                "تعذر جلب التصنيفات النشطة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def create(self, category: Category) -> Category:
        """
        Insert a new category and return it with its generated Category_ID.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO CATEGORY (
                    Category_Name,
                    Category_Status
                )
                VALUES (?, ?)
                """,
                (
                    category.category_name,
                    category.category_status,
                ),
            )

            connection.commit()

            category.category_id = cursor.lastrowid

            return category

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise CategoryRepositoryError(
                "تعذر إضافة التصنيف."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update(self, category: Category) -> None:
        """
        Update the name and status of an existing category.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE CATEGORY
                SET
                    Category_Name = ?,
                    Category_Status = ?
                WHERE Category_ID = ?
                """,
                (
                    category.category_name,
                    category.category_status,
                    category.category_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise CategoryRepositoryError(
                "تعذر تحديث التصنيف."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update_status(
        self,
        category_id: int,
        category_status: str,
    ) -> None:
        """
        Update only the status of a category.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE CATEGORY
                SET Category_Status = ?
                WHERE Category_ID = ?
                """,
                (
                    category_status,
                    category_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise CategoryRepositoryError(
                "تعذر تحديث حالة التصنيف."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)