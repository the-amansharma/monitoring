-- Check history table for storing monitoring results
CREATE TABLE IF NOT EXISTS `check_history` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `website_id` INT NOT NULL,
    `status` VARCHAR(20) NOT NULL,
    `response_time_ms` INT NOT NULL,
    `http_code` INT NULL,
    `error_message` TEXT NULL,
    `ssl_expiry_days` INT NULL,
    `checked_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_website_id` (`website_id`),
    INDEX `idx_checked_at` (`checked_at`),
    FOREIGN KEY (`website_id`) REFERENCES `websites`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

