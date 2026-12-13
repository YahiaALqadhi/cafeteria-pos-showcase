import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)
from app.models.user import User


class UserRepositoryError(Exception):
    """Raised when a user database operation fails."""

    pass


class UserRepository:
    """
    Provides database operations for the USER table.
    """

    @staticmethod
    def _row_to_user(row) -> User:
        """
        Convert a database row into a User model.
        """

        return User(
            user_id=row[0],
            employee_name=row[1],
            username=row[2],
            password_hash=row[3],
            account_status=row[4],
            user_type=row[5],
        )

    def get_by_id(self, user_id: int) -> User | None:
        """
        Return a user by User_ID, or None if no user exists.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    User_ID,
                    Employee_Name,
                    Username,
                    Password_Hash,
                    Account_Status,
                    User_Type
                FROM `USER`
                WHERE User_ID = ?
                """,
                (user_id,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_user(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise UserRepositoryError(
                "تعذر جلب بيانات المستخدم."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_by_username(self, username: str) -> User | None:
        """
        Return a user by Username, or None if no user exists.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    User_ID,
                    Employee_Name,
                    Username,
                    Password_Hash,
                    Account_Status,
                    User_Type
                FROM `USER`
                WHERE Username = ?
                """,
                (username,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_user(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise UserRepositoryError(
                "تعذر جلب بيانات المستخدم."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_cashiers(self) -> list[User]:
        """
        Return all cashier accounts ordered by employee name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    User_ID,
                    Employee_Name,
                    Username,
                    Password_Hash,
                    Account_Status,
                    User_Type
                FROM `USER`
                WHERE User_Type = 'Cashier'
                ORDER BY Employee_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_user(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise UserRepositoryError(
                "تعذر جلب حسابات الكاشير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def create(self, user: User) -> User:
        """
        Insert a new user and return the user with its generated User_ID.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO `USER` (
                    Employee_Name,
                    Username,
                    Password_Hash,
                    Account_Status,
                    User_Type
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    user.employee_name,
                    user.username,
                    user.password_hash,
                    user.account_status,
                    user.user_type,
                ),
            )

            connection.commit()

            user.user_id = cursor.lastrowid

            return user

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise UserRepositoryError(
                "تعذر إضافة المستخدم."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update(self, user: User) -> None:
        """
        Update the basic data of an existing user.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE `USER`
                SET
                    Employee_Name = ?,
                    Username = ?,
                    Account_Status = ?,
                    User_Type = ?
                WHERE User_ID = ?
                """,
                (
                    user.employee_name,
                    user.username,
                    user.account_status,
                    user.user_type,
                    user.user_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise UserRepositoryError(
                "تعذر تحديث بيانات المستخدم."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update_password_hash(
        self,
        user_id: int,
        password_hash: str,
    ) -> None:
        """
        Update only the password hash of a user.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE `USER`
                SET Password_Hash = ?
                WHERE User_ID = ?
                """,
                (
                    password_hash,
                    user_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise UserRepositoryError(
                "تعذر تحديث كلمة مرور المستخدم."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)