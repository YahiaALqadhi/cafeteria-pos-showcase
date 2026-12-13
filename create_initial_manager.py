from getpass import getpass

import mariadb

from app.database.connection import (
    DatabaseConnectionError,
    close_connection,
    get_connection,
)
from app.utils.security import (
    PasswordSecurityError,
    hash_password,
)
from app.utils.validators import (
    ValidationError,
    validate_required_text,
)


def manager_exists(
    connection,
) -> bool:
    """
    Return True when at least one Manager already exists.
    """

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM USER
            WHERE User_Type = 'Manager'
            """
        )

        row = cursor.fetchone()

        if row is None:
            return False

        return int(row[0]) > 0

    finally:
        if cursor is not None:
            cursor.close()


def username_exists(
    connection,
    username: str,
) -> bool:
    """
    Return True when the username already exists.
    """

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT 1
            FROM USER
            WHERE Username = ?
            LIMIT 1
            """,
            (
                username,
            ),
        )

        return cursor.fetchone() is not None

    finally:
        if cursor is not None:
            cursor.close()


def create_manager(
    connection,
    employee_name: str,
    username: str,
    password_hash: str,
) -> int:
    """
    Insert the first active Manager and return its User_ID.
    """

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO USER (
                Employee_Name,
                Username,
                Password_Hash,
                Account_Status,
                User_Type
            )
            VALUES (?, ?, ?, 'Active', 'Manager')
            """,
            (
                employee_name,
                username,
                password_hash,
            ),
        )

        connection.commit()

        user_id = cursor.lastrowid

        if user_id is None:
            raise RuntimeError(
                "تعذر الحصول على معرف المدير بعد الإنشاء."
            )

        return int(
            user_id
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()


def read_required_value(
    prompt: str,
    field_name: str,
) -> str:
    """
    Read and validate a required text value.
    """

    while True:
        value = input(
            prompt
        ).strip()

        try:
            return validate_required_text(
                value,
                field_name,
            )

        except ValidationError as error:
            print(
                f"خطأ: {error}"
            )


def read_password() -> str:
    """
    Read a password without displaying it on the terminal.

    No additional password-strength policy is introduced here
    because the current approved requirements do not define one.
    """

    while True:
        password = getpass(
            "كلمة المرور: "
        )

        confirm_password = getpass(
            "تأكيد كلمة المرور: "
        )

        if not password:
            print(
                "خطأ: كلمة المرور مطلوبة."
            )

            continue

        if password != confirm_password:
            print(
                "خطأ: كلمتا المرور غير متطابقتين."
            )

            continue

        return password


def main() -> int:
    """
    Create the application's first Manager account.

    This bootstrap utility refuses to create another Manager
    when a Manager account already exists.
    """

    connection = None

    print(
        "=" * 60
    )

    print(
        "إعداد أول حساب مدير لنظام إدارة ومبيعات الكافتيريا"
    )

    print(
        "=" * 60
    )

    try:
        connection = get_connection()

        if manager_exists(
            connection
        ):
            print()
            print(
                "يوجد حساب مدير في النظام بالفعل."
            )

            print(
                "تم إلغاء عملية الإعداد الأولي."
            )

            return 1

        print()
        print(
            "لا يوجد حساب مدير حاليًا."
        )

        print(
            "سيتم إنشاء أول حساب Manager للنظام."
        )

        print()

        employee_name = read_required_value(
            "اسم الموظف: ",
            "اسم الموظف",
        )

        while True:
            username = read_required_value(
                "اسم المستخدم: ",
                "اسم المستخدم",
            )

            if username_exists(
                connection,
                username,
            ):
                print(
                    "خطأ: اسم المستخدم مستخدم بالفعل."
                )

                continue

            break

        password = read_password()

        try:
            password_hash = hash_password(
                password
            )

        except PasswordSecurityError:
            print(
                "تعذر تشفير كلمة المرور."
            )

            return 1

        user_id = create_manager(
            connection=connection,
            employee_name=employee_name,
            username=username,
            password_hash=password_hash,
        )

        print()
        print(
            "=" * 60
        )

        print(
            "تم إنشاء أول حساب مدير بنجاح."
        )

        print(
            f"User_ID: {user_id}"
        )

        print(
            f"اسم الموظف: {employee_name}"
        )

        print(
            f"اسم المستخدم: {username}"
        )

        print(
            "الحالة: Active"
        )

        print(
            "نوع المستخدم: Manager"
        )

        print(
            "=" * 60
        )

        print()
        print(
            "يمكنك الآن تشغيل التطبيق وتسجيل الدخول بهذا الحساب."
        )

        return 0

    except DatabaseConnectionError as error:
        print()
        print(
            "تعذر الاتصال بقاعدة البيانات."
        )

        print(
            f"التفاصيل: {error}"
        )

        return 1

    except mariadb.IntegrityError:
        if connection is not None:
            connection.rollback()

        print()
        print(
            "تعذر إنشاء الحساب بسبب تعارض في بيانات المستخدم."
        )

        return 1

    except mariadb.Error as error:
        if connection is not None:
            connection.rollback()

        print()
        print(
            "حدث خطأ أثناء التعامل مع قاعدة البيانات."
        )

        print(
            f"التفاصيل: {error}"
        )

        return 1

    except Exception as error:
        if connection is not None:
            connection.rollback()

        print()
        print(
            "حدث خطأ غير متوقع أثناء إنشاء المدير."
        )

        print(
            f"التفاصيل: {error}"
        )

        return 1

    finally:
        close_connection(
            connection
        )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )