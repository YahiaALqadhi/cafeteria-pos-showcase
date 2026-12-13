"""
Application configuration package.

Configuration values are defined in app.config.settings and
may be overridden by supported environment variables where
appropriate.
"""

from app.config.settings import (
    APP_DATA_DIR,
    APP_DIR,
    APP_LANGUAGE,
    APP_LAYOUT_DIRECTION,
    APP_NAME,
    APP_VERSION,
    BACKUPS_DIR,
    BASE_DIR,
    CAFETERIA_ASSETS_DIR,
    DB_CONNECT_TIMEOUT,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
    DEFAULT_CURRENCY_DECIMAL_PLACES,
    FONTS_DIR,
    ICONS_DIR,
    IMAGES_DIR,
    INVOICE_DISPLAY_DIGITS,
    LOGS_DIR,
    MARIADB_CLIENT_PATH,
    MARIADB_DUMP_PATH,
    MIN_TOUCH_TARGET_SIZE,
    RESOURCES_DIR,
    SCREEN_MIN_HEIGHT,
    SCREEN_MIN_WIDTH,
    TOUCH_SUPPORT_ENABLED,
    USER_DATA_ROOT,
)


__all__ = [
    "APP_NAME",
    "APP_VERSION",
    "APP_LANGUAGE",
    "APP_LAYOUT_DIRECTION",

    "BASE_DIR",
    "APP_DIR",

    "RESOURCES_DIR",
    "ICONS_DIR",
    "IMAGES_DIR",
    "FONTS_DIR",

    "USER_DATA_ROOT",
    "APP_DATA_DIR",
    "LOGS_DIR",
    "BACKUPS_DIR",
    "CAFETERIA_ASSETS_DIR",

    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_CONNECT_TIMEOUT",

    "MARIADB_CLIENT_PATH",
    "MARIADB_DUMP_PATH",

    "SCREEN_MIN_WIDTH",
    "SCREEN_MIN_HEIGHT",
    "TOUCH_SUPPORT_ENABLED",
    "MIN_TOUCH_TARGET_SIZE",

    "INVOICE_DISPLAY_DIGITS",
    "DEFAULT_CURRENCY_DECIMAL_PLACES",
]