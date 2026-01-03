-- Website notifications table for notification settings
CREATE TABLE IF NOT EXISTS `website_notifications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `website_id` INT NOT NULL UNIQUE,
    `enabled` BOOLEAN NOT NULL DEFAULT FALSE,
    `phone_number` VARCHAR(20) NULL,
    `email` VARCHAR(120) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`website_id`) REFERENCES `websites`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

