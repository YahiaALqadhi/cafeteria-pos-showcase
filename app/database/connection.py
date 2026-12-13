import mariadb

from app.config.settings import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD,
    DB_CONNECT_TIMEOUT,
)


class DatabaseConnectionError(Exception):
    """Raised when the application cannot connect to the database."""

    pass


def get_connection():
    """
    Create and return a new MariaDB database connection.

    Autocommit is disabled so that transactions can be controlled
    explicitly using commit() and rollback().
    """

    try:
        connection = mariadb.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            connect_timeout=DB_CONNECT_TIMEOUT,
            autocommit=False,
        )

        return connection

    except mariadb.Error as error:
        raise DatabaseConnectionError(
            "تعذر الاتصال بقاعدة البيانات."
        ) from error


def close_connection(connection):
    """
    Close a database connection if it exists.
    """

    if connection is not None:
        connection.close()