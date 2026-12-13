# Cafeteria POS & Management System

A desktop point-of-sale and cafeteria management application built as a training project with **Python**, **PySide6**, and **MariaDB**. The interface is Arabic and right-to-left, with support for touch, keyboard, and mouse interaction on Windows.

**Repository purpose:** a standalone public code showcase. It is not connected to a live business database. The project contains no real customer transactions, operational backups, employee accounts, or business content. New users configure their own local database, create the first Manager account, and add categories and products through the desktop interface.

## Features

- **Cashier POS:** product browsing, search, quantities, cart, payment validation, and checkout.
- **Receipt printing:** customer receipts, PDF export, and separate preparation-section tickets.
- **Manager dashboard:** account management, categories, products, preparation sections, and cafeteria settings.
- **Invoice history:** completed/voided invoices, void reasons, and employee accountability.
- **Reports:** daily/period totals, cashier performance, products, and categories; voided invoices are excluded from totals.
- **Operational utilities:** MariaDB backup and restore with explicit confirmation, log rotation, and permission checks in the service layer.
- **Security:** Argon2 password hashing, parameterized SQL, transactional invoice persistence, and Manager/Cashier permissions.

## Technology & architecture

| Layer | Technology |
| --- | --- |
| Desktop UI | Python, PySide6 / Qt Widgets |
| Database | MariaDB, MariaDB Connector/Python |
| Password hashing | argon2-cffi / Argon2id |
| Code organization | `app/models`, `app/repositories`, `app/services`, `app/ui`, `app/utils` |
| Local development | Windows and optionally XAMPP's MariaDB |

The original development target is **Python 3.13**. Pinned dependency versions are maintained in [`requirements.txt`](requirements.txt).

## Initial installation (Windows PowerShell)

### 1. Install dependencies

Ensure Python 3.13, a running MariaDB server, and any OS-level prerequisites for MariaDB Connector/Python are installed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

No Python virtual environment or external dependencies are committed to the repository.

### 2. Create a dedicated, empty database

Create a new **local development database** named `cafeteria_pos_showcase` using phpMyAdmin or a MariaDB client. Use UTF-8 (`utf8mb4`), and configure a database user with access only to this database. Do **not** import an existing company's database or backups.

SQL for creating just the database (run as a local database administrator):

```sql
CREATE DATABASE cafeteria_pos_showcase
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

The repository contains [`database/schema.sql`](database/schema.sql), an **empty schema reconstructed from the repository models and SQL operations**. It has eight tables and no sample users, invoices, or products. The schema has undergone source-level consistency checks, but has not been validated against the original production schema or a live MariaDB instance. Review and test it in a fresh local database before relying on it.

### 3. Configure your terminal session

The current application reads **process environment variables** using `os.getenv`; it does **not** load `.env` files automatically. In the PowerShell terminal where you will run setup and the application, set:

```powershell
$env:CAFETERIA_DB_HOST = "127.0.0.1"
$env:CAFETERIA_DB_PORT = "3306"
$env:CAFETERIA_DB_NAME = "cafeteria_pos_showcase"
$env:CAFETERIA_DB_USER = Read-Host "Local MariaDB username"
$secure = Read-Host "Local MariaDB password" -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $env:CAFETERIA_DB_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
}
Remove-Variable secure, ptr
```

Use **local development credentials only**. Environment variables apply to the current PowerShell session and its child processes; set them again in a new terminal.

### 4. Initialize the empty database

Run this only after creating a **new, empty** `cafeteria_pos_showcase` database:

```powershell
.\.venv\Scripts\python.exe -m scripts.init_database
```

The initializer refuses to run unless `CAFETERIA_DB_NAME` is explicitly set to a name ending in `_showcase`, and it refuses to modify a database that already contains tables. Do not retry automatically if DDL initialization is interrupted; inspect the schema first.

### 5. Create your first Manager account

```powershell
.\.venv\Scripts\python.exe create_initial_manager.py
```

Enter an employee name, username, and a **unique strong password** when prompted. No default admin account or password is shipped. Subsequent cashier accounts are created from the Manager interface. The bootstrap command refuses to create a second Manager through this one-time setup flow.

### 6. Run the application

```powershell
.\.venv\Scripts\python.exe -m app.main
```

Sign in as the local Manager; configure cafeteria information, preparation sections, categories, products, and cashier accounts using the interface. With no data entered yet, the catalog and invoices will be empty.

## Tests and checks

Run the included dependency-free unit tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests/unit -p "test_*.py" -v
```

Tests cover application validation, formatting, model behavior, and the schema's expected table/column names. They are **not** a substitute for integration testing against MariaDB, printing devices, or the Qt desktop interface.

## Data and backups

- No operational MariaDB dump or transaction history is provided.
- Log files, backups, and uploaded cafeteria logos are stored outside the repository under the local user data directory.
- The schema and initial Manager-creation tool are provided; all other business content is created through the desktop application.
- The project is configured for a local showcase database named `cafeteria_pos_showcase`; never point it at a production database.

## Development status and limitations

This is a training/portfolio project. The archived source contains all major interface and application modules, but the original bundle did not include an authoritative SQL schema or actual automated test cases. An inferred SQL schema and initial unit checks have been added here. Test the full POS/receipt/backup workflows with a local MariaDB database and appropriate devices before using it in any real operation.

## License and permissions

This repository is shared for source-code review and portfolio purposes. No open-source reuse or redistribution license is granted by repository visibility alone. Obtain permission from the relevant rights holder before reusing the code or associated assets. Third-party package licenses remain applicable.
