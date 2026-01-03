# Database Schema SQL Files

This folder contains SQL CREATE TABLE statements for all tables required in the Web Monitor project.

## Files

- **00_create_all_tables.sql** - Complete schema file that creates all tables in the correct order
- **01_users.sql** - Users table for authentication
- **02_websites.sql** - Websites table for monitoring
- **03_check_history.sql** - Check history table for uptime calculation (not used for response time trends)
- **04_website_notifications.sql** - Website notifications table for notification settings
- **05_ssl_alerts.sql** - SSL alerts table for tracking SSL certificate expiry alerts
- **06_system_settings.sql** - System settings table for storing application configuration

## Usage

### Option 1: Create all tables at once
```bash
mysql -u your_username -p your_database < 00_create_all_tables.sql
```

### Option 2: Create tables individually
Execute the SQL files in numerical order:
```bash
mysql -u your_username -p your_database < 01_users.sql
mysql -u your_username -p your_database < 02_websites.sql
mysql -u your_username -p your_database < 03_check_history.sql
mysql -u your_username -p your_database < 04_website_notifications.sql
mysql -u your_username -p your_database < 05_ssl_alerts.sql
mysql -u your_username -p your_database < 06_system_settings.sql
```

## Table Relationships

1. **users** - Base table (no dependencies)
2. **websites** - Depends on `users` (foreign key: `user_id`)
3. **check_history** - Depends on `websites` (foreign key: `website_id`). Used only for uptime percentage calculation, not for displaying response time trends.
4. **website_notifications** - Depends on `websites` (foreign key: `website_id`)
5. **ssl_alerts** - Depends on `websites` (foreign key: `website_id`)
6. **system_settings** - Independent table (no dependencies)

## Notes

- All tables use InnoDB engine for foreign key support
- All tables use utf8mb4 charset for full Unicode support
- Foreign keys use CASCADE delete to maintain referential integrity
- Timestamps use DATETIME with automatic defaults and updates
- Indexes are created on frequently queried columns

## Important Notes

- **check_history table**: This table is kept for uptime percentage calculation only. Response time trends are not displayed in the UI. The latest response time is stored in the `websites` table (`latest_response_time` field) for immediate access.

