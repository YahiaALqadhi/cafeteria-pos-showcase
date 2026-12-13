import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)
from app.models.product import Product


class ProductRepositoryError(Exception):
    """Raised when a product database operation fails."""

    pass


class ProductRepository:
    """
    Provides database operations for the PRODUCT table.
    """

    @staticmethod
    def _row_to_product(row) -> Product:
        """
        Convert a database row into a Product model.
        """

        return Product(
            product_id=row[0],
            product_name=row[1],
            product_price=row[2],
            availability_status=row[4],
            category_id=row[5],
            section_id=row[6],
            product_status=row[3],
        )

    def get_by_id(self, product_id: int) -> Product | None:
        """
        Return a product by Product_ID, or None if it does not exist.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Product_ID,
                    Product_Name,
                    Product_Price,
                    Product_Status,
                    Availability_Status,
                    Category_ID,
                    Section_ID
                FROM PRODUCT
                WHERE Product_ID = ?
                """,
                (product_id,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_product(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ProductRepositoryError(
                "تعذر جلب بيانات المنتج."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_all(self) -> list[Product]:
        """
        Return all products ordered by product name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Product_ID,
                    Product_Name,
                    Product_Price,
                    Product_Status,
                    Availability_Status,
                    Category_ID,
                    Section_ID
                FROM PRODUCT
                ORDER BY Product_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_product(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ProductRepositoryError(
                "تعذر جلب المنتجات."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_sellable(self) -> list[Product]:
        """
        Return products that are sellable in the POS screen.

        A product is sellable only when:
        - the product is Active,
        - the product is Available,
        - its category is Active.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    p.Product_ID,
                    p.Product_Name,
                    p.Product_Price,
                    p.Product_Status,
                    p.Availability_Status,
                    p.Category_ID,
                    p.Section_ID
                FROM PRODUCT AS p
                INNER JOIN CATEGORY AS c
                    ON p.Category_ID = c.Category_ID
                WHERE
                    p.Product_Status = 'Active'
                    AND p.Availability_Status = 'Available'
                    AND c.Category_Status = 'Active'
                ORDER BY p.Product_Name
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_product(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ProductRepositoryError(
                "تعذر جلب المنتجات المتاحة للبيع."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_sellable_by_category(
        self,
        category_id: int,
    ) -> list[Product]:
        """
        Return sellable products that belong to one active category.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    p.Product_ID,
                    p.Product_Name,
                    p.Product_Price,
                    p.Product_Status,
                    p.Availability_Status,
                    p.Category_ID,
                    p.Section_ID
                FROM PRODUCT AS p
                INNER JOIN CATEGORY AS c
                    ON p.Category_ID = c.Category_ID
                WHERE
                    p.Category_ID = ?
                    AND p.Product_Status = 'Active'
                    AND p.Availability_Status = 'Available'
                    AND c.Category_Status = 'Active'
                ORDER BY p.Product_Name
                """,
                (category_id,),
            )

            rows = cursor.fetchall()

            return [
                self._row_to_product(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ProductRepositoryError(
                "تعذر جلب منتجات التصنيف."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def search_sellable_by_name(
        self,
        search_text: str,
    ) -> list[Product]:
        """
        Search sellable products by product name.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    p.Product_ID,
                    p.Product_Name,
                    p.Product_Price,
                    p.Product_Status,
                    p.Availability_Status,
                    p.Category_ID,
                    p.Section_ID
                FROM PRODUCT AS p
                INNER JOIN CATEGORY AS c
                    ON p.Category_ID = c.Category_ID
                WHERE
                    p.Product_Status = 'Active'
                    AND p.Availability_Status = 'Available'
                    AND c.Category_Status = 'Active'
                    AND p.Product_Name LIKE ?
                ORDER BY p.Product_Name
                """,
                (f"%{search_text}%",),
            )

            rows = cursor.fetchall()

            return [
                self._row_to_product(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ProductRepositoryError(
                "تعذر البحث عن المنتجات."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def create(self, product: Product) -> Product:
        """
        Insert a new product and return it with its generated Product_ID.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO PRODUCT (
                    Product_Name,
                    Product_Price,
                    Product_Status,
                    Availability_Status,
                    Category_ID,
                    Section_ID
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    product.product_name,
                    product.product_price,
                    product.product_status,
                    product.availability_status,
                    product.category_id,
                    product.section_id,
                ),
            )

            connection.commit()

            product.product_id = cursor.lastrowid

            return product

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise ProductRepositoryError(
                "تعذر إضافة المنتج."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update(self, product: Product) -> None:
        """
        Update all editable fields of an existing product.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE PRODUCT
                SET
                    Product_Name = ?,
                    Product_Price = ?,
                    Product_Status = ?,
                    Availability_Status = ?,
                    Category_ID = ?,
                    Section_ID = ?
                WHERE Product_ID = ?
                """,
                (
                    product.product_name,
                    product.product_price,
                    product.product_status,
                    product.availability_status,
                    product.category_id,
                    product.section_id,
                    product.product_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise ProductRepositoryError(
                "تعذر تحديث المنتج."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update_status(
        self,
        product_id: int,
        product_status: str,
    ) -> None:
        """
        Update only Product_Status.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE PRODUCT
                SET Product_Status = ?
                WHERE Product_ID = ?
                """,
                (
                    product_status,
                    product_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise ProductRepositoryError(
                "تعذر تحديث حالة المنتج."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def update_availability(
        self,
        product_id: int,
        availability_status: str,
    ) -> None:
        """
        Update only Availability_Status.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE PRODUCT
                SET Availability_Status = ?
                WHERE Product_ID = ?
                """,
                (
                    availability_status,
                    product_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise ProductRepositoryError(
                "تعذر تحديث توفر المنتج."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def count_by_section(self, section_id: int) -> int:
        """
        Return the number of products linked to a preparation section.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM PRODUCT
                WHERE Section_ID = ?
                """,
                (section_id,),
            )

            row = cursor.fetchone()

            return row[0]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ProductRepositoryError(
                "تعذر التحقق من منتجات قسم التحضير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)