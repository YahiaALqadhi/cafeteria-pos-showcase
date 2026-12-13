from pathlib import Path
import os


# ==============================================================
# Application
# ==============================================================

APP_NAME = "نظام إدارة ومبيعات الكافتيريا"
APP_VERSION = "1.0.0"
APP_LANGUAGE = "ar"
APP_LAYOUT_DIRECTION = "RTL"


# ==============================================================
# Application source / bundled resources
# ==============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

APP_DIR = BASE_DIR / "app"

RESOURCES_DIR = APP_DIR / "resources"
ICONS_DIR = RESOURCES_DIR / "icons"
IMAGES_DIR = RESOURCES_DIR / "images"
FONTS_DIR = RESOURCES_DIR / "fonts"


# ==============================================================
# Writable user data
# ==============================================================

_local_app_data = os.getenv(
    "LOCALAPPDATA"
)

if _local_app_data:
    USER_DATA_ROOT = Path(
        _local_app_data
    )
else:
    USER_DATA_ROOT = (
        Path.home()
        / "AppData"
        / "Local"
    )


APP_DATA_DIR = (
    USER_DATA_ROOT
    / "CafeteriaManagementSales"
)

LOGS_DIR = (
    APP_DATA_DIR
    / "logs"
)

BACKUPS_DIR = (
    APP_DATA_DIR
    / "backups"
)

CAFETERIA_ASSETS_DIR = (
    APP_DATA_DIR
    / "assets"
)


# ==============================================================
# Database
# ==============================================================

DB_HOST = os.getenv(
    "CAFETERIA_DB_HOST",
    "127.0.0.1",
)

DB_PORT = int(
    os.getenv(
        "CAFETERIA_DB_PORT",
        "3306",
    )
)

DB_NAME = os.getenv(
    "CAFETERIA_DB_NAME",
    "cafeteria_pos_showcase",
)

DB_USER = os.getenv(
    "CAFETERIA_DB_USER",
    "",
)

DB_PASSWORD = os.getenv(
    "CAFETERIA_DB_PASSWORD",
    "",
)

DB_CONNECT_TIMEOUT = 5


# ==============================================================
# MariaDB command-line tools
# ==============================================================

# Optional explicit paths.
#
# During development these may point to XAMPP if desired.
# In production they can point to an official MariaDB
# installation.
#
# If empty, BackupService automatically searches:
# - system PATH,
# - standard MariaDB installation directories.

MARIADB_CLIENT_PATH = os.getenv(
    "CAFETERIA_MARIADB_CLIENT_PATH",
    "",
).strip()

MARIADB_DUMP_PATH = os.getenv(
    "CAFETERIA_MARIADB_DUMP_PATH",
    "",
).strip()


# ==============================================================
# User interface
# ==============================================================

SCREEN_MIN_WIDTH = 1366
SCREEN_MIN_HEIGHT = 768

TOUCH_SUPPORT_ENABLED = True

MIN_TOUCH_TARGET_SIZE = 48


# ==============================================================
# Formatting
# ==============================================================

INVOICE_DISPLAY_DIGITS = 6

DEFAULT_CURRENCY_DECIMAL_PLACES = 2