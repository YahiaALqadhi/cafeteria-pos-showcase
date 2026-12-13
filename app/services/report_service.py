from datetime import date, timedelta
from decimal import Decimal

from app.models.user import User
from app.repositories.report_repository import (
    ReportRepository,
    ReportRepositoryError,
)
from app.utils.validators import ValidationError


class ReportServiceError(Exception):
    """Raised when a report operation fails."""

    pass


class ReportPermissionError(PermissionError):
    """Raised when a user is not allowed to access reports."""

    pass


class ReportService:
    """
    Provides business logic for manager reports
    and dashboard sales metrics.
    """

    def __init__(
        self,
        report_repository: ReportRepository | None = None,
    ):
        self._report_repository = (
            report_repository
            if report_repository is not None
            else ReportRepository()
        )

    @staticmethod
    def _require_manager(actor: User) -> None:
        """
        Ensure that the acting user is an active Manager.
        """

        if (
            actor.user_type != "Manager"
            or actor.account_status != "Active"
        ):
            raise ReportPermissionError(
                "ليس لديك صلاحية للوصول إلى التقارير."
            )

    @staticmethod
    def _validate_date_range(
        start_date: date,
        end_date: date,
    ) -> None:
        """
        Ensure that the report date range is valid.
        """

        if not isinstance(start_date, date):
            raise ValidationError(
                "تاريخ البداية غير صحيح."
            )

        if not isinstance(end_date, date):
            raise ValidationError(
                "تاريخ النهاية غير صحيح."
            )

        if start_date > end_date:
            raise ValidationError(
                "تاريخ البداية يجب ألا يكون بعد تاريخ النهاية."
            )

    def get_daily_sales(
        self,
        actor: User,
        report_date: date,
    ) -> dict:
        """
        Return the daily sales summary for one date.
        """

        self._require_manager(actor)

        if not isinstance(report_date, date):
            raise ValidationError(
                "تاريخ التقرير غير صحيح."
            )

        try:
            return self._report_repository.get_daily_summary(
                report_date
            )

        except ReportRepositoryError as error:
            raise ReportServiceError(
                "تعذر جلب تقرير المبيعات اليومية."
            ) from error

    def get_date_range_sales(
        self,
        actor: User,
        start_date: date,
        end_date: date,
    ) -> dict:
        """
        Return the sales summary for a custom date range.
        """

        self._require_manager(actor)

        self._validate_date_range(
            start_date,
            end_date,
        )

        try:
            return (
                self._report_repository
                .get_date_range_summary(
                    start_date,
                    end_date,
                )
            )

        except ReportRepositoryError as error:
            raise ReportServiceError(
                "تعذر جلب تقرير الفترة المحددة."
            ) from error

    def get_sales_by_cashier(
        self,
        actor: User,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """
        Return completed sales grouped by Cashier.
        """

        self._require_manager(actor)

        self._validate_date_range(
            start_date,
            end_date,
        )

        try:
            return (
                self._report_repository
                .get_sales_by_cashier(
                    start_date,
                    end_date,
                )
            )

        except ReportRepositoryError as error:
            raise ReportServiceError(
                "تعذر جلب تقرير المبيعات حسب الكاشير."
            ) from error

    def get_sales_by_product(
        self,
        actor: User,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """
        Return completed sales grouped by Product.
        """

        self._require_manager(actor)

        self._validate_date_range(
            start_date,
            end_date,
        )

        try:
            return (
                self._report_repository
                .get_sales_by_product(
                    start_date,
                    end_date,
                )
            )

        except ReportRepositoryError as error:
            raise ReportServiceError(
                "تعذر جلب تقرير المبيعات حسب المنتج."
            ) from error

    def get_sales_by_category(
        self,
        actor: User,
        start_date: date,
        end_date: date,
    ) -> list[dict]:
        """
        Return completed sales grouped by Category.
        """

        self._require_manager(actor)

        self._validate_date_range(
            start_date,
            end_date,
        )

        try:
            return (
                self._report_repository
                .get_sales_by_category(
                    start_date,
                    end_date,
                )
            )

        except ReportRepositoryError as error:
            raise ReportServiceError(
                "تعذر جلب تقرير المبيعات حسب التصنيف."
            ) from error

    def get_dashboard_summary(
        self,
        actor: User,
        dashboard_date: date | None = None,
    ) -> dict:
        """
        Return the Manager dashboard metrics.

        Includes:
        - today's sales total,
        - completed invoice count,
        - voided invoice count,
        - top-selling product,
        - sales comparison with the previous day.
        """

        self._require_manager(actor)

        if dashboard_date is None:
            dashboard_date = date.today()

        if not isinstance(dashboard_date, date):
            raise ValidationError(
                "تاريخ لوحة التحكم غير صحيح."
            )

        previous_date = (
            dashboard_date
            - timedelta(days=1)
        )

        try:
            today_summary = (
                self._report_repository
                .get_daily_summary(
                    dashboard_date
                )
            )

            previous_summary = (
                self._report_repository
                .get_daily_summary(
                    previous_date
                )
            )

            products = (
                self._report_repository
                .get_sales_by_product(
                    dashboard_date,
                    dashboard_date,
                )
            )

        except ReportRepositoryError as error:
            raise ReportServiceError(
                "تعذر جلب بيانات لوحة التحكم."
            ) from error

        top_selling_product = (
            products[0]
            if products
            else None
        )

        current_sales = today_summary[
            "sales_total"
        ]

        previous_sales = previous_summary[
            "sales_total"
        ]

        sales_difference = (
            current_sales
            - previous_sales
        )

        if previous_sales > Decimal("0"):
            sales_change_percent = (
                sales_difference
                / previous_sales
                * Decimal("100")
            )
        elif current_sales > Decimal("0"):
            sales_change_percent = None
        else:
            sales_change_percent = Decimal("0")

        return {
            "date": dashboard_date,
            "sales_total": current_sales,
            "completed_count": today_summary[
                "completed_count"
            ],
            "voided_count": today_summary[
                "voided_count"
            ],
            "top_selling_product": (
                top_selling_product
            ),
            "previous_day_sales_total": (
                previous_sales
            ),
            "sales_difference": sales_difference,
            "sales_change_percent": (
                sales_change_percent
            ),
        }