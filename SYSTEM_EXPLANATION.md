# Web Monitoring System - Complete Architecture Explanation

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Core Components](#core-components)
4. [Data Flow](#data-flow)
5. [Why Each Component is Required](#why-each-component-is-required)

---

## System Overview

This is a **full-stack web monitoring application** that continuously monitors websites for:
- **Availability** (up/down status)
- **Performance** (response time, latency)
- **SSL Certificate Expiry** (for HTTPS sites)
- **Uptime Statistics** (reliability metrics)

The system provides:
- Real-time monitoring with automatic checks
- Web dashboard for visualization
- WhatsApp notifications for alerts
- Historical data tracking
- Multi-user support with authentication

---

## Architecture

### High-Level Architecture

```
┌─────────────────┐
│   Frontend      │  React.js SPA
│   (React)       │  - Dashboard UI
│                 │  - Real-time updates (SSE)
└────────┬────────┘
         │ HTTP/SSE
         │ JWT Auth
┌────────▼─────────────────────────────────────┐
│   Backend (Flask)                             │
│   ┌────────────────────────────────────────┐ │
│   │  API Routes (REST + SSE)                │ │
│   │  - Authentication                       │ │
│   │  - Website CRUD                         │ │
│   │  - Monitoring                           │ │
│   │  - Settings                             │ │
│   └────────────────────────────────────────┘ │
│   ┌────────────────────────────────────────┐ │
│   │  Background Services                    │ │
│   │  - Background Monitor (Thread)          │ │
│   │  - Maintenance Scheduler (Thread)       │ │
│   └────────────────────────────────────────┘ │
│   ┌────────────────────────────────────────┐ │
│   │  Core Services                         │ │
│   │  - Monitoring Service                  │ │
│   │  - SSL Service                         │ │
│   │  - Notification Service                │ │
│   │  - Backup Service                      │ │
│   │  - Data Retention Service              │ │
│   └────────────────────────────────────────┘ │
└────────┬─────────────────────────────────────┘
         │
┌────────▼────────┐
│   Database      │  MySQL/MariaDB
│   (SQLAlchemy)  │  - Users, Websites
│                 │  - Check History
│                 │  - SSL Alerts
│                 │  - System Settings
└─────────────────┘
```

---

## Core Components

### 1. **Frontend (React.js)**

**Location:** `frontend/`

**Purpose:** User interface for monitoring websites

**Key Files:**
- `App.jsx` - Main application component
- `utils/api.js` - API client with JWT handling
- `components/` - Reusable UI components

**How It Works:**
1. **Authentication Flow:**
   - User logs in → receives JWT access & refresh tokens
   - Tokens stored in localStorage
   - API client automatically adds token to requests
   - Auto-refreshes expired tokens

2. **Real-Time Updates:**
   - Connects to Server-Sent Events (SSE) endpoint
   - Receives live website status updates
   - Updates UI automatically without polling

3. **Dashboard Features:**
   - Statistics cards (total sites, down sites, avg response time, uptime)
   - Site cards showing status, response time, SSL info
   - Manual check buttons
   - Sound alerts for down sites
   - Auto-monitoring interval control

**Why Required:**
- Provides user-friendly interface
- Real-time visualization of monitoring data
- Enables user interaction (add/edit/delete sites, manual checks)

---

### 2. **Backend API (Flask)**

**Location:** `backend/app.py`

**Purpose:** RESTful API server handling all backend logic

**Key Features:**
- **Application Factory Pattern** - Creates Flask app with configuration
- **Blueprint Architecture** - Modular route organization
- **JWT Authentication** - Secure token-based auth
- **CORS Support** - Cross-origin requests for frontend
- **Rate Limiting** - Prevents abuse (200/day, 50/hour default)
- **Security Headers** - Production security hardening
- **Error Handling** - Comprehensive error responses
- **Health Check** - `/health` endpoint for monitoring

**Why Required:**
- Central API server for all operations
- Handles authentication and authorization
- Provides RESTful endpoints for frontend
- Manages database connections
- Coordinates background services

---

### 3. **Database Models (SQLAlchemy ORM)**

**Location:** `backend/models/`

**Models:**

#### **User Model** (`user.py`)
- Stores user accounts
- Password hashing (Werkzeug)
- One-to-many relationship with websites

**Why Required:**
- Multi-user support
- Secure authentication
- User isolation (each user sees only their websites)

#### **Website Model** (`website.py`)
- Stores monitored websites
- Tracks: name, URL, status, uptime, SSL expiry
- Relationships: check_history, ssl_alerts, notifications

**Why Required:**
- Core entity for monitoring
- Stores current status and metrics
- Links to historical data

#### **CheckHistory Model** (`check_history.py`)
- Stores individual check results
- Records: status, response_time, http_code, error_message, ssl_expiry_days
- Indexed by website_id and checked_at

**Why Required:**
- Historical tracking of checks
- Uptime calculation (based on recent history)
- Performance analysis
- Debugging failed checks

#### **WebsiteNotification Model** (`website.py`)
- Notification settings per website
- Stores: enabled flag, phone_number, email

**Why Required:**
- Per-website notification configuration
- Supports WhatsApp and email alerts

#### **SSLAlert Model** (`ssl_alert.py`)
- Tracks SSL certificate expiry alerts
- Prevents duplicate notifications
- Records: days_until_expiry, notified_at, resolved_at

**Why Required:**
- Prevents spam (only alerts once per threshold)
- Tracks alert history
- Can mark alerts as resolved

#### **SystemSettings Model** (`system_settings.py`)
- Key-value store for application settings
- Stores: global_monitor_interval, cleanup_enabled, etc.

**Why Required:**
- Runtime configuration without code changes
- User-configurable monitoring intervals
- Feature toggles (cleanup, backup)

---

### 4. **API Routes (Blueprints)**

**Location:** `backend/routes/`

#### **Authentication Routes** (`auth.py`)
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - Login (returns JWT tokens)
- `POST /api/auth/refresh` - Refresh access token
- `GET /api/auth/me` - Get current user info

**Why Required:**
- Secure user authentication
- Token-based session management
- Password security (hashed, never stored plain)

#### **Website Routes** (`websites.py`)
- `GET /api/websites` - List all user's websites
- `POST /api/websites` - Add new website
- `GET /api/websites/<id>` - Get specific website
- `PUT /api/websites/<id>` - Update website
- `DELETE /api/websites/<id>` - Delete website
- `POST /api/websites/<id>/check` - Manual check
- `GET /api/websites/<id>/history` - Get check history
- `GET /api/websites/<id>/ssl` - Get SSL info

**Why Required:**
- CRUD operations for websites
- Manual testing capability
- Historical data access
- SSL certificate inspection

#### **Monitoring Routes** (`monitoring.py`)
- `GET /api/updates` - SSE endpoint for real-time updates
- `POST /api/check-all` - Manually check all websites
- `GET /api/stats` - Dashboard statistics

**Why Required:**
- Real-time updates via SSE (no polling needed)
- Bulk operations
- Dashboard metrics

#### **Settings Routes** (`settings.py`)
- `GET /api/settings` - Get all settings
- `PUT /api/settings` - Update settings
- `POST /api/settings/global-interval` - Set monitoring interval

**Why Required:**
- Runtime configuration
- User control over monitoring frequency

#### **Maintenance Routes** (`maintenance.py`)
- Database backup operations
- Data cleanup operations

**Why Required:**
- System maintenance tasks
- Data retention management

---

### 5. **Background Monitor Service**

**Location:** `backend/services/background_monitor.py`

**Purpose:** Continuously monitors websites in the background

**How It Works:**
1. Runs in a separate daemon thread
2. Every 5 seconds, checks which websites are due for monitoring
3. Uses `global_monitor_interval` setting (default: 30 seconds)
4. Only checks websites with `auto_monitor=True`
5. Performs check → updates database → triggers notifications → broadcasts SSE update

**Key Features:**
- **Intelligent Scheduling:** Tracks last check time per website
- **Non-blocking:** Runs in background thread
- **Configurable Interval:** Uses system settings
- **SSE Broadcasting:** Sends real-time updates to frontend

**Why Required:**
- **Automated Monitoring:** No manual intervention needed
- **Continuous Monitoring:** 24/7 website checks
- **Real-time Updates:** Frontend gets live status changes
- **Efficient:** Only checks when interval elapsed

**Example Flow:**
```
Background Monitor Thread:
  Loop every 5 seconds:
    Get all websites with auto_monitor=True
    For each website:
      If (current_time - last_check_time) >= interval:
        Perform check → Update DB → Send notification → Broadcast SSE
```

---

### 6. **Monitoring Service**

**Location:** `backend/services/monitoring_service.py`

**Purpose:** Core logic for checking website status

**Functions:**

#### **`check_website(url, retries, timeout)`**
- Makes HTTP GET request to website
- Retries on failure (default: 2 retries)
- Returns: status, response_time, http_code, error

**Status Types:**
- `up` - Website responding normally (< 3000ms)
- `down` - Website unreachable or HTTP error
- `high_latency` - Response time > 3000ms (degraded performance)

**Why Required:**
- **Reliability:** Retries handle transient failures
- **Performance Detection:** Identifies slow sites
- **Error Tracking:** Captures specific error messages

#### **`perform_site_check(website, check_ssl)`**
- Calls `check_website()` for status
- Optionally checks SSL certificate
- Creates `CheckHistory` record
- Updates website status and uptime
- Calculates uptime from recent history (last 50 checks)

**Why Required:**
- **Complete Check:** Status + SSL in one operation
- **Historical Record:** Every check is logged
- **Uptime Calculation:** Tracks reliability over time

#### **`check_multiple_sites(websites, max_workers)`**
- Concurrent checking using ThreadPoolExecutor
- Default: 10 concurrent checks

**Why Required:**
- **Performance:** Parallel checks are faster
- **Scalability:** Can monitor many sites efficiently

---

### 7. **SSL Service**

**Location:** `backend/services/ssl_service.py`

**Purpose:** SSL certificate validation and expiry checking

**Function:** `check_ssl_certificate(url)`
- Connects to HTTPS site
- Extracts certificate information
- Calculates days until expiry
- Returns: expiry_date, days_until_expiry, issuer, is_valid

**Why Required:**
- **Security:** Prevents SSL certificate expiration surprises
- **Proactive Alerts:** Warns before certificates expire
- **Compliance:** Many organizations require SSL monitoring

**SSL Status Levels:**
- `valid` - > 30 days remaining
- `expiring_soon` - 14-30 days
- `critical` - 7-14 days
- `expired` - < 0 days

---

### 8. **Notification Service**

**Location:** `backend/services/notification_service.py`

**Purpose:** Sends alerts via WhatsApp

**Functions:**

#### **`send_whatsapp(phone_number, site_name, status, error)`**
- Sends WhatsApp message via external API
- Uses configured WhatsApp API URL and user ID
- Formats alert message with site info

**Why Required:**
- **Immediate Alerts:** Users notified instantly when sites go down
- **Recovery Notifications:** Alerts when sites come back up
- **SSL Warnings:** Notifies about expiring certificates

#### **`trigger_status_notifications(website, previous_status, current_status)`**
- Only triggers on status changes (not every check)
- Sends alerts for: down status, recovery from down

**Why Required:**
- **Prevents Spam:** Only alerts on changes, not every check
- **Actionable:** Users only notified when action needed

#### **`check_ssl_alerts(website)`**
- Checks if SSL is expiring soon (30, 14, 7 days thresholds)
- Creates SSLAlert record (prevents duplicates)
- Sends WhatsApp notification if enabled

**Why Required:**
- **Proactive SSL Management:** Warns before expiration
- **No Duplicate Alerts:** Only alerts once per threshold

---

### 9. **Maintenance Scheduler**

**Location:** `backend/services/maintenance_scheduler.py`

**Purpose:** Automated maintenance tasks

**Tasks:**

#### **Data Cleanup** (`_run_cleanup_task`)
- Runs periodically (default: every 24 hours)
- Deletes old check history beyond retention period
- Configurable via `cleanup_interval_hours` and `cleanup_enabled` settings

**Why Required:**
- **Database Size Management:** Prevents unlimited growth
- **Performance:** Smaller tables = faster queries
- **Compliance:** Data retention policies

#### **Database Backup** (`_run_backup_task`)
- Runs periodically (default: every 24 hours)
- Creates database backups
- Configurable via `backup_interval_hours` and `backup_enabled` settings

**Why Required:**
- **Disaster Recovery:** Can restore from backup
- **Data Safety:** Protects against data loss
- **Compliance:** Many organizations require backups

**How It Works:**
- Runs in separate daemon thread
- Checks every hour if tasks are due
- Uses last run time to determine if task should run

---

### 10. **Data Retention Service**

**Location:** `backend/services/data_retention_service.py`

**Purpose:** Cleans up old check history data

**Functionality:**
- Deletes check history older than retention period (default: 90 days)
- Keeps recent history for uptime calculations
- Configurable retention period

**Why Required:**
- **Storage Management:** Prevents database bloat
- **Performance:** Faster queries with less data
- **Cost:** Smaller databases = lower storage costs

---

### 11. **Backup Service**

**Location:** `backend/services/backup_service.py`

**Purpose:** Creates database backups

**Functionality:**
- Exports database to SQL file
- Stores in configured backup directory
- Maintains maximum number of backups (default: 10)
- Rotates old backups

**Why Required:**
- **Data Protection:** Can restore from backup
- **Disaster Recovery:** Critical for production systems
- **Version History:** Multiple backup points

---

### 12. **Configuration Management**

**Location:** `backend/config.py`

**Purpose:** Centralized configuration

**Features:**
- Environment-based config (development/production)
- Loads from `.env` file
- Validates production settings
- Database connection pooling
- JWT token expiration settings
- Monitoring thresholds (DEGRADED_MS, MAX_RETRIES, etc.)

**Why Required:**
- **Environment Separation:** Different configs for dev/prod
- **Security:** Secrets in environment variables
- **Flexibility:** Easy to change settings without code changes
- **Validation:** Prevents misconfiguration in production

---

### 13. **Utilities**

**Location:** `backend/utils/`

#### **Logger** (`logger.py`)
- Centralized logging
- Configurable log levels
- Structured logging

**Why Required:**
- **Debugging:** Track what's happening
- **Monitoring:** System health visibility
- **Audit Trail:** Record of all operations

#### **Validators** (`validators.py`)
- URL validation and normalization
- Phone number validation
- String sanitization

**Why Required:**
- **Data Integrity:** Ensures valid data
- **Security:** Prevents injection attacks
- **User Experience:** Clear error messages

#### **Helpers** (`helpers.py`)
- Date/time utilities
- Uptime calculation
- Date parsing/formatting

**Why Required:**
- **Code Reuse:** Common functions
- **Consistency:** Standardized date handling
- **Maintainability:** Centralized logic

---

## Data Flow

### 1. **User Adds Website**
```
Frontend → POST /api/websites
  ↓
Backend validates URL, creates Website record
  ↓
Performs initial check (monitoring_service.perform_site_check)
  ↓
Creates CheckHistory record
  ↓
Updates Website status
  ↓
Returns website data to frontend
```

### 2. **Background Monitoring**
```
Background Monitor Thread (every 5 seconds)
  ↓
Checks which websites are due (based on interval)
  ↓
For each due website:
  ↓
  monitoring_service.perform_site_check()
    ↓
    check_website() → HTTP request
    ↓
    check_ssl_certificate() → SSL check (if HTTPS)
    ↓
    Create CheckHistory record
    ↓
    Update Website status & uptime
    ↓
  notification_service.trigger_status_notifications()
    ↓
    If status changed → send_whatsapp()
    ↓
  notification_service.check_ssl_alerts()
    ↓
    If SSL expiring → create SSLAlert → send_whatsapp()
    ↓
  broadcast_sse() → Send update to frontend via SSE
```

### 3. **Real-Time Updates (SSE)**
```
Frontend connects to GET /api/updates?token=...
  ↓
Backend adds client to SSE queue
  ↓
When website status changes:
  ↓
  background_monitor broadcasts update
    ↓
    broadcast_sse() sends JSON to all SSE clients
    ↓
Frontend receives update → Updates UI automatically
```

### 4. **Manual Check**
```
User clicks "Check Now" button
  ↓
Frontend → POST /api/websites/<id>/check
  ↓
Backend → monitoring_service.perform_site_check()
  ↓
Returns updated website data
  ↓
Frontend updates UI
```

---

## Why Each Component is Required

### **Frontend (React)**
- **User Interface:** Without it, users can't interact with the system
- **Real-Time Visualization:** Shows live status updates
- **User Experience:** Makes monitoring accessible to non-technical users

### **Backend API (Flask)**
- **Central Server:** All operations go through API
- **Security:** Handles authentication, authorization, validation
- **Business Logic:** Coordinates all services

### **Database Models**
- **Data Persistence:** Stores all monitoring data
- **Relationships:** Links users, websites, history, alerts
- **Data Integrity:** Enforces constraints and relationships

### **Background Monitor**
- **Automation:** No manual checks needed
- **Continuous Monitoring:** 24/7 operation
- **Real-Time:** Immediate status updates

### **Monitoring Service**
- **Core Logic:** Actual website checking
- **Reliability:** Retries handle failures
- **Performance Detection:** Identifies slow sites

### **SSL Service**
- **Security:** Prevents certificate expiration
- **Compliance:** Many orgs require SSL monitoring
- **Proactive:** Warns before problems occur

### **Notification Service**
- **Alerting:** Users notified of problems
- **Actionable:** Only alerts on changes
- **Multi-Channel:** WhatsApp support

### **Maintenance Scheduler**
- **Data Management:** Prevents database bloat
- **Backup:** Protects against data loss
- **Automation:** No manual maintenance needed

### **Configuration**
- **Flexibility:** Easy to change settings
- **Security:** Secrets in environment
- **Environment Separation:** Dev vs Prod

### **Utilities**
- **Code Quality:** Reusable, tested functions
- **Consistency:** Standardized operations
- **Maintainability:** Centralized logic

---

## System Benefits

1. **Automated:** Runs 24/7 without manual intervention
2. **Real-Time:** Immediate status updates via SSE
3. **Scalable:** Can monitor hundreds of websites
4. **Reliable:** Retries, error handling, backups
5. **Secure:** JWT auth, password hashing, validation
6. **User-Friendly:** Modern web interface
7. **Maintainable:** Modular architecture, clear separation of concerns
8. **Configurable:** Runtime settings without code changes

---

## Summary

This is a **production-ready web monitoring system** with:
- **Frontend:** React dashboard with real-time updates
- **Backend:** Flask REST API with background services
- **Database:** MySQL with SQLAlchemy ORM
- **Monitoring:** Automated checks with configurable intervals
- **Alerts:** WhatsApp notifications for status changes
- **SSL:** Certificate expiry monitoring
- **Maintenance:** Automated cleanup and backups

Each component serves a specific purpose and works together to provide a complete monitoring solution.

