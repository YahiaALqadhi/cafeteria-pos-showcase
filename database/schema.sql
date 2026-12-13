-- Cafeteria POS showcase: empty MariaDB schema inferred from application models
-- and repository SQL queries. Review and test against a local MariaDB instance.
-- Import ONLY into a newly created, empty development database.
-- There are intentionally no seeded users, products or business records.

CREATE TABLE `USER` (
    `User_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Employee_Name` VARCHAR(150) NOT NULL,
    `Username` VARCHAR(100) NOT NULL,
    `Password_Hash` VARCHAR(255) NOT NULL,
    `Account_Status` ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    `User_Type` ENUM('Manager', 'Cashier') NOT NULL,
    PRIMARY KEY (`User_ID`),
    UNIQUE KEY `ux_user_username` (`Username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `CATEGORY` (
    `Category_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Category_Name` VARCHAR(150) NOT NULL,
    `Category_Status` ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    PRIMARY KEY (`Category_ID`),
    UNIQUE KEY `ux_category_name` (`Category_Name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `PREPARATION_SECTION` (
    `Section_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Section_Name` VARCHAR(150) NOT NULL,
    `Section_Status` ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    PRIMARY KEY (`Section_ID`),
    UNIQUE KEY `ux_section_name` (`Section_Name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `CAFETERIA` (
    `Cafeteria_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Cafeteria_Name` VARCHAR(200) NOT NULL,
    `Cafeteria_Logo` VARCHAR(1024) DEFAULT NULL,
    `Phone_Number` VARCHAR(40) DEFAULT NULL,
    `Address` TEXT DEFAULT NULL,
    PRIMARY KEY (`Cafeteria_ID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `PRODUCT` (
    `Product_ID` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Product_Name` VARCHAR(150) NOT NULL,
    `Product_Price` DECIMAL(12,2) NOT NULL,
    `Product_Status` ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    `Availability_Status` ENUM('Available', 'Unavailable') NOT NULL DEFAULT 'Available',
    `Category_ID` INT UNSIGNED NOT NULL,
    `Section_ID` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`Product_ID`),
    UNIQUE KEY `ux_product_category_name` (`Category_ID`, `Product_Name`),
    KEY `ix_product_section` (`Section_ID`),
    CONSTRAINT `fk_product_category` FOREIGN KEY (`Category_ID`)
        REFERENCES `CATEGORY` (`Category_ID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT `fk_product_section` FOREIGN KEY (`Section_ID`)
        REFERENCES `PREPARATION_SECTION` (`Section_ID`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `INVOICE` (
    `Invoice_Number` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Invoice_Date` DATE NOT NULL,
    `Invoice_Time` TIME NOT NULL,
    `User_ID` INT UNSIGNED NOT NULL,
    `Invoice_Status` ENUM('Completed', 'Voided') NOT NULL DEFAULT 'Completed',
    `Paid_Amount` DECIMAL(14,2) NOT NULL,
    PRIMARY KEY (`Invoice_Number`),
    KEY `ix_invoice_date_status` (`Invoice_Date`, `Invoice_Status`),
    KEY `ix_invoice_user` (`User_ID`),
    CONSTRAINT `fk_invoice_user` FOREIGN KEY (`User_ID`)
        REFERENCES `USER` (`User_ID`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `INVOICE_ITEM` (
    `Invoice_Number` INT UNSIGNED NOT NULL,
    `Line_No` INT UNSIGNED NOT NULL,
    `Product_ID` INT UNSIGNED NOT NULL,
    `Quantity` INT UNSIGNED NOT NULL,
    `Unit_Price` DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (`Invoice_Number`, `Line_No`),
    KEY `ix_invoice_item_product` (`Product_ID`),
    CONSTRAINT `fk_item_invoice` FOREIGN KEY (`Invoice_Number`)
        REFERENCES `INVOICE` (`Invoice_Number`) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT `fk_item_product` FOREIGN KEY (`Product_ID`)
        REFERENCES `PRODUCT` (`Product_ID`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `INVOICE_VOID` (
    `Invoice_Number` INT UNSIGNED NOT NULL,
    `Void_Reason` TEXT NOT NULL,
    `Void_Date` DATE NOT NULL,
    `Void_Time` TIME NOT NULL,
    `Voided_By_User_ID` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`Invoice_Number`),
    KEY `ix_void_manager` (`Voided_By_User_ID`),
    CONSTRAINT `fk_void_invoice` FOREIGN KEY (`Invoice_Number`)
        REFERENCES `INVOICE` (`Invoice_Number`) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT `fk_void_manager` FOREIGN KEY (`Voided_By_User_ID`)
        REFERENCES `USER` (`User_ID`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
