from datetime import date
from decimal import Decimal

import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)


class ReportRepositoryError(Exception):
    """Raised when a report database operation fails."""

    pass


class ReportRepository:
    """
    Provides read-only database queries used by system reports.

    Voided invoices are excluded from sales totals.
    They are counted separately where required.
    """

    def get_daily_summary(
        self,
        report_date: date,
    ) -> dict:
        """
        Return daily sales totals and invoice counts.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    COALESCE(
                        SUM(
                            CASE
                                WHEN i.Invoice_Status = 'Completed'
                                THEN item.Quantity * item.Unit_Price
                                ELSE 0
                            END
                        ),
                        0
                    ) AS Sales_Total,

                    COUNT(
                        DISTINCT CASE
                            WHEN i.Invoice_Status = 'Completed'
                            THEN i.Invoice_Number
                        END
                    ) AS Completed_Count,

                    COUNT(
                        DISTINCT CASE
                            WHEN i.Invoice_Status = 'Voided'
                            THEN i.Invoice_Number
                        END
                    ) AS Voided_Count

                FROM INVOICE AS i

                LEFT JOIN INVOICE_ITEM AS item
                    ON i.Invoice_Number = item.Invoice_Number

                WHERE i.Invoice_Date = ?
                """,
                (report_date,),
            )

            row = cursor.fetchone()

            return {
                "sales_total": (
                    row[0]
                    if row[0] is not None
                    else Decimal("0.00")
                ),
                "completed_count": row[1],
                "voided_count": row[2],
            }

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ReportRepositoryError(
                "تعذر جلب ملخص المبيعات اليومية."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_date_range_summary(
        self,
        start_date: date,
        end_date: date,
    ) -> dict:
        """
        Return sales totals and invoice counts
        for a custom date range.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    COALESCE(
                        SUM(
                            CASE
                                WHEN i.Invoice_Status = 'Completed'
                                THEN item.Quantity * item.Unit_Price
                                ELSE 0
                            END
                        ),
                        0
                    ) AS Sales_Total,

                    COUNT(
                        DISTINCT CASE
                            WHEN i.Invoice_Status = 'Completed'
                            THEN i.Invoice_Number
                        END
                    ) AS Completed_Count,

                    COUNT(
                        DISTINCT CASE
                            WHEN i.Invoice_Status = 'Voided'
                            THEN i.Invoice_Number
                        END
                    ) AS Voided_Count

                FROM INVOICE AS i

                LEFT JOIN INVOICE_ITEM AS item
                    ON i.Invoice_Number = item.Invoice_Number

                WHERE i.Invoice_Date BETWEEN ? AND ?
                """,
                (
                    start_date,
                    end_date,
                ),
            )

            row = cursor.fetchone()

            return {
                "sales_total": (
                    row[0]
                    if row[0] is not None
                    else Decimal("0.00")
                ),
                "completed_count": row[1],
                "voided_count": row[2],
            }

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ReportRepositoryError(
                "تعذر جلب تقرير الفترة المحددة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_sales_by_cashier(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """
        Return completed sales grouped by Cashier.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    u.User_ID,
                    u.Employee_Name,
                    COUNT(
                        DISTINCT i.Invoice_Number
                    ) AS Invoice_Count,
                    COALESCE(
                        SUM(
                            item.Quantity * item.Unit_Price
                        ),
                        0
                    ) AS Sales_Total

                FROM `USER` AS u

                INNER JOIN INVOICE AS i
                    ON u.User_ID = i.User_ID

                INNER JOIN INVOICE_ITEM AS item
                    ON i.Invoice_Number = item.Invoice_Number

                WHERE
                    u.User_Type = 'Cashier'
                    AND i.Invoice_Status = 'Completed'
                    AND i.Invoice_Date BETWEEN ? AND ?

                GROUP BY
                    u.User_ID,
                    u.Employee_Name

                ORDER BY
                    Sales_Total DESC,
                    u.Employee_Name
                """,
                (
                    start_date,
                    end_date,
                ),
            )

            rows = cursor.fetchall()

            return [
                {
                    "user_id": row[0],
                    "employee_name": row[1],
                    "invoice_count": row[2],
                    "sales_total": row[3],
                }
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ReportRepositoryError(
                "تعذر جلب تقرير المبيعات حسب الكاشير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_sales_by_product(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """
        Return completed sales grouped by Product.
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
                    SUM(item.Quantity) AS Quantity_Sold,
                    SUM(
                        item.Quantity * item.Unit_Price
                    ) AS Sales_Total

                FROM PRODUCT AS p

                INNER JOIN INVOICE_ITEM AS item
                    ON p.Product_ID = item.Product_ID

                INNER JOIN INVOICE AS i
                    ON item.Invoice_Number = i.Invoice_Number

                WHERE
                    i.Invoice_Status = 'Completed'
                    AND i.Invoice_Date BETWEEN ? AND ?

                GROUP BY
                    p.Product_ID,
                    p.Product_Name

                ORDER BY
                    Quantity_Sold DESC,
                    p.Product_Name
                """,
                (
                    start_date,
                    end_date,
                ),
            )

            rows = cursor.fetchall()

            return [
                {
                    "product_id": row[0],
                    "product_name": row[1],
                    "quantity_sold": row[2],
                    "sales_total": row[3],
                }
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ReportRepositoryError(
                "تعذر جلب تقرير المبيعات حسب المنتج."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_sales_by_category(
        self,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """
        Return completed sales grouped by Category.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    c.Category_ID,
                    c.Category_Name,
                    SUM(
                        item.Quantity * item.Unit_Price
                    ) AS Sales_Total

                FROM CATEGORY AS c

                INNER JOIN PRODUCT AS p
                    ON c.Category_ID = p.Category_ID

                INNER JOIN INVOICE_ITEM AS item
                    ON p.Product_ID = item.Product_ID

                INNER JOIN INVOICE AS i
                    ON item.Invoice_Number = i.Invoice_Number

                WHERE
                    i.Invoice_Status = 'Completed'
                    AND i.Invoice_Date BETWEEN ? AND ?

                GROUP BY
                    c.Category_ID,
                    c.Category_Name

                ORDER BY
                    Sales_Total DESC,
                    c.Category_Name
                """,
                (
                    start_date,
                    end_date,
                ),
            )

            rows = cursor.fetchall()

            return [
                {
                    "category_id": row[0],
                    "category_name": row[1],
                    "sales_total": row[2],
                }
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise ReportRepositoryError(
                "تعذر جلب تقرير المبيعات حسب التصنيف."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)