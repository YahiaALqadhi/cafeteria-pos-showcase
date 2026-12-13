"""Small tests for the public showcase: no database or GUI services required."""

import re
import unittest
from decimal import Decimal
from pathlib import Path

from app.models.invoice_item import InvoiceItem
from app.utils.formatters import format_invoice_number, format_money
from app.utils.validators import (
    ValidationError,
    validate_positive_decimal,
    validate_positive_integer,
    validate_required_text,
)


class ValidationTests(unittest.TestCase):
    def test_required_text_is_trimmed(self):
        self.assertEqual(validate_required_text("  وجبات  ", "Name"), "وجبات")

    def test_empty_required_text_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_required_text("  ", "Name")

    def test_bool_is_not_positive_integer(self):
        with self.assertRaises(ValidationError):
            validate_positive_integer(True, "Quantity")

    def test_negative_amount_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_positive_decimal(Decimal("-0.01"), "Price")

    def test_nan_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_positive_decimal(Decimal("NaN"), "Price")


class InvoiceTests(unittest.TestCase):
    def test_invoice_number_format(self):
        self.assertEqual(format_invoice_number(25), "000025")

    def test_money_format(self):
        self.assertEqual(format_money(Decimal("125.5")), "125.50")

    def test_line_total_preserves_decimal(self):
        item = InvoiceItem(invoice_number=1, line_no=1, product_id=2,
                           quantity=3, unit_price=Decimal("15.25"))
        self.assertEqual(item.line_total, Decimal("45.75"))


class SchemaContractTests(unittest.TestCase):
    def test_schema_tables_and_columns_match_repository_contract(self):
        schema = (Path(__file__).resolve().parents[2] / "database" / "schema.sql").read_text("utf-8")
        tables = {
            "USER": ["User_ID", "Employee_Name", "Username", "Password_Hash", "Account_Status", "User_Type"],
            "CATEGORY": ["Category_ID", "Category_Name", "Category_Status"],
            "PREPARATION_SECTION": ["Section_ID", "Section_Name", "Section_Status"],
            "PRODUCT": ["Product_ID", "Product_Name", "Product_Price", "Product_Status", "Availability_Status", "Category_ID", "Section_ID"],
            "CAFETERIA": ["Cafeteria_ID", "Cafeteria_Name", "Cafeteria_Logo", "Phone_Number", "Address"],
            "INVOICE": ["Invoice_Number", "Invoice_Date", "Invoice_Time", "User_ID", "Invoice_Status", "Paid_Amount"],
            "INVOICE_ITEM": ["Invoice_Number", "Line_No", "Product_ID", "Quantity", "Unit_Price"],
            "INVOICE_VOID": ["Invoice_Number", "Void_Reason", "Void_Date", "Void_Time", "Voided_By_User_ID"],
        }
        for table, columns in tables.items():
            with self.subTest(table=table):
                match = re.search(rf"CREATE TABLE `{table}` \((.*?)\) ENGINE=InnoDB", schema, re.S)
                self.assertIsNotNone(match)
                for name in columns:
                    self.assertRegex(match.group(1), rf"(?m)^    `{name}` ")
        self.assertEqual(len(re.findall(r"CREATE TABLE `", schema)), len(tables))

    def test_schema_does_not_seed_business_data(self):
        schema = (Path(__file__).resolve().parents[2] / "database" / "schema.sql").read_text("utf-8")
        self.assertNotRegex(schema, r"(?mi)^\s*INSERT\s+INTO\s+")


if __name__ == "__main__":
    unittest.main()
