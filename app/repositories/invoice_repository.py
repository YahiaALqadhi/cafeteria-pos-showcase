import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    get_connection,
    close_connection,
)
from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.invoice_void import InvoiceVoid


class InvoiceRepositoryError(Exception):
    """Raised when an invoice database operation fails."""

    pass


class InvoiceRepository:
    """
    Provides database operations for INVOICE,
    INVOICE_ITEM, and INVOICE_VOID.
    """

    @staticmethod
    def _row_to_invoice(row) -> Invoice:
        """
        Convert a database row into an Invoice model.
        """

        return Invoice(
            invoice_number=row[0],
            invoice_date=row[1],
            invoice_time=row[2],
            user_id=row[3],
            paid_amount=row[5],
            invoice_status=row[4],
        )

    @staticmethod
    def _row_to_invoice_item(row) -> InvoiceItem:
        """
        Convert a database row into an InvoiceItem model.
        """

        return InvoiceItem(
            invoice_number=row[0],
            line_no=row[1],
            product_id=row[2],
            quantity=row[3],
            unit_price=row[4],
        )

    @staticmethod
    def _row_to_invoice_void(row) -> InvoiceVoid:
        """
        Convert a database row into an InvoiceVoid model.
        """

        return InvoiceVoid(
            invoice_number=row[0],
            void_reason=row[1],
            void_date=row[2],
            void_time=row[3],
            voided_by_user_id=row[4],
        )

    def get_by_number(
        self,
        invoice_number: int,
    ) -> Invoice | None:
        """
        Return an invoice by Invoice_Number,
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
                    Invoice_Number,
                    Invoice_Date,
                    Invoice_Time,
                    User_ID,
                    Invoice_Status,
                    Paid_Amount
                FROM INVOICE
                WHERE Invoice_Number = ?
                """,
                (invoice_number,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_invoice(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise InvoiceRepositoryError(
                "تعذر جلب بيانات الفاتورة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_all(self) -> list[Invoice]:
        """
        Return all invoices ordered from newest to oldest.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Invoice_Number,
                    Invoice_Date,
                    Invoice_Time,
                    User_ID,
                    Invoice_Status,
                    Paid_Amount
                FROM INVOICE
                ORDER BY
                    Invoice_Date DESC,
                    Invoice_Time DESC,
                    Invoice_Number DESC
                """
            )

            rows = cursor.fetchall()

            return [
                self._row_to_invoice(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise InvoiceRepositoryError(
                "تعذر جلب الفواتير."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_items(
        self,
        invoice_number: int,
    ) -> list[InvoiceItem]:
        """
        Return all items belonging to an invoice,
        ordered by Line_No.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Invoice_Number,
                    Line_No,
                    Product_ID,
                    Quantity,
                    Unit_Price
                FROM INVOICE_ITEM
                WHERE Invoice_Number = ?
                ORDER BY Line_No
                """,
                (invoice_number,),
            )

            rows = cursor.fetchall()

            return [
                self._row_to_invoice_item(row)
                for row in rows
            ]

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise InvoiceRepositoryError(
                "تعذر جلب عناصر الفاتورة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def get_void_info(
        self,
        invoice_number: int,
    ) -> InvoiceVoid | None:
        """
        Return void information for an invoice,
        or None if the invoice has not been voided.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    Invoice_Number,
                    Void_Reason,
                    Void_Date,
                    Void_Time,
                    Voided_By_User_ID
                FROM INVOICE_VOID
                WHERE Invoice_Number = ?
                """,
                (invoice_number,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return self._row_to_invoice_void(row)

        except (mariadb.Error, DatabaseConnectionError) as error:
            raise InvoiceRepositoryError(
                "تعذر جلب بيانات إبطال الفاتورة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def create_with_items(
        self,
        invoice: Invoice,
        items: list[InvoiceItem],
    ) -> Invoice:
        """
        Insert an invoice and all of its items
        in one database transaction.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO INVOICE (
                    Invoice_Date,
                    Invoice_Time,
                    User_ID,
                    Invoice_Status,
                    Paid_Amount
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    invoice.invoice_date,
                    invoice.invoice_time,
                    invoice.user_id,
                    invoice.invoice_status,
                    invoice.paid_amount,
                ),
            )

            invoice.invoice_number = cursor.lastrowid

            for line_no, item in enumerate(
                items,
                start=1,
            ):
                cursor.execute(
                    """
                    INSERT INTO INVOICE_ITEM (
                        Invoice_Number,
                        Line_No,
                        Product_ID,
                        Quantity,
                        Unit_Price
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        invoice.invoice_number,
                        line_no,
                        item.product_id,
                        item.quantity,
                        item.unit_price,
                    ),
                )

                item.invoice_number = invoice.invoice_number
                item.line_no = line_no

            connection.commit()

            return invoice

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise InvoiceRepositoryError(
                "تعذر حفظ الفاتورة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)

    def void_invoice(
        self,
        invoice_void: InvoiceVoid,
    ) -> None:
        """
        Mark an invoice as Voided and create its INVOICE_VOID
        record in one database transaction.
        """

        connection = None
        cursor = None

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE INVOICE
                SET Invoice_Status = 'Voided'
                WHERE Invoice_Number = ?
                """,
                (invoice_void.invoice_number,),
            )

            cursor.execute(
                """
                INSERT INTO INVOICE_VOID (
                    Invoice_Number,
                    Void_Reason,
                    Void_Date,
                    Void_Time,
                    Voided_By_User_ID
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    invoice_void.invoice_number,
                    invoice_void.void_reason,
                    invoice_void.void_date,
                    invoice_void.void_time,
                    invoice_void.voided_by_user_id,
                ),
            )

            connection.commit()

        except (mariadb.Error, DatabaseConnectionError) as error:
            if connection is not None:
                connection.rollback()

            raise InvoiceRepositoryError(
                "تعذر إبطال الفاتورة."
            ) from error

        finally:
            if cursor is not None:
                cursor.close()

            close_connection(connection)