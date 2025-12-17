"""
Database Module for Opportunity Connect
Handles all SQLite operations for user management, opportunities tracking, and analytics.
"""
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import json
import os

# Database file path
DB_PATH = os.path.join(os.path.dirname(__file__), "opportunity_connect.db")


def get_connection():
    """Create a database connection with row factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table - stores registered users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            country TEXT NOT NULL,
            phone TEXT,
            address TEXT,
            preferences TEXT NOT NULL,
            frequency TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Opportunities table - stores scraped opportunities
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS opportunities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            source TEXT NOT NULL,
            category TEXT,
            description TEXT,
            location TEXT,
            deadline TEXT,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER DEFAULT 1
        )
    ''')
    
    # User opportunity interactions - tracks what users have seen/clicked
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_opportunities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            opportunity_id INTEGER NOT NULL,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            clicked_at TIMESTAMP,
            applied INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (opportunity_id) REFERENCES opportunities(id),
            UNIQUE(user_id, opportunity_id)
        )
    ''')
    
    # Email log - tracks all emails sent
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS email_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            opportunity_count INTEGER DEFAULT 0,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'sent',
            error_message TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Scraper runs - tracks scraping history
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scraper_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            sites_scraped INTEGER DEFAULT 0,
            opportunities_found INTEGER DEFAULT 0,
            new_opportunities INTEGER DEFAULT 0,
            status TEXT DEFAULT 'running',
            error_message TEXT
        )
    ''')
    
    # Analytics events - tracks user behavior
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analytics_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            user_id INTEGER,
            opportunity_id INTEGER,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create indexes for better query performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_country ON users(country)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_opportunities_source ON opportunities(source)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_opportunities_category ON opportunities(category)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_opportunities_user ON user_opportunities(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_analytics_event_type ON analytics_events(event_type)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_analytics_created ON analytics_events(created_at)')
    
    conn.commit()
    conn.close()
    print("[OK] Database initialized successfully")


# ============================================
# USER OPERATIONS
# ============================================

def save_user(data: Dict[str, Any]) -> int:
    """Save a new user to the database. Returns user ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    preferences = data["preferences"]
    if isinstance(preferences, list):
        preferences = ",".join(preferences)
    
    cursor.execute('''
        INSERT INTO users (
            first_name, last_name, email, country, phone, address, preferences, frequency
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data["first_name"],
        data["last_name"],
        data["email"],
        data["country"],
        data.get("phone", ""),
        data.get("address", ""),
        preferences,
        data["frequency"]
    ))
    
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Log analytics event
    log_event("user_registered", user_id=user_id, metadata={"country": data["country"]})
    
    return user_id


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Get a user by their email address."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Get a user by their ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def get_active_users() -> List[Dict[str, Any]]:
    """Get all active users."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE is_active = 1 ORDER BY created_at DESC')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_users_by_frequency(frequency: str) -> List[Dict[str, Any]]:
    """Get users by their notification frequency."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM users 
        WHERE is_active = 1 AND frequency = ?
        ORDER BY created_at DESC
    ''', (frequency.lower(),))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_user(user_id: int, data: Dict[str, Any]) -> bool:
    """Update user information."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Build dynamic update query
    fields = []
    values = []
    for key, value in data.items():
        if key in ['first_name', 'last_name', 'country', 'phone', 'address', 'preferences', 'frequency', 'is_active']:
            fields.append(f"{key} = ?")
            if key == 'preferences' and isinstance(value, list):
                value = ",".join(value)
            values.append(value)
    
    if not fields:
        return False
    
    fields.append("updated_at = CURRENT_TIMESTAMP")
    values.append(user_id)
    
    query = f"UPDATE users SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def deactivate_user(user_id: int) -> bool:
    """Soft delete a user by deactivating them."""
    return update_user(user_id, {"is_active": 0})


# ============================================
# OPPORTUNITY OPERATIONS
# ============================================

def save_opportunity(data: Dict[str, Any]) -> Optional[int]:
    """Save a new opportunity. Returns ID or None if duplicate."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO opportunities (
                title, url, source, category, description, location, deadline
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data["title"],
            data["url"],
            data["source"],
            data.get("category", "general"),
            data.get("description", ""),
            data.get("location", ""),
            data.get("deadline", "")
        ))
        
        opportunity_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return opportunity_id
        
    except sqlite3.IntegrityError:
        # Duplicate URL
        conn.close()
        return None


def save_opportunities_batch(opportunities: List[Dict[str, Any]]) -> Dict[str, int]:
    """Save multiple opportunities at once. Returns count of saved vs skipped."""
    saved = 0
    skipped = 0
    
    for opp in opportunities:
        result = save_opportunity(opp)
        if result:
            saved += 1
        else:
            skipped += 1
    
    return {"saved": saved, "skipped": skipped}


def get_opportunities(
    category: Optional[str] = None,
    source: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    days_back: int = 30
) -> List[Dict[str, Any]]:
    """Get opportunities with optional filters."""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = '''
        SELECT * FROM opportunities 
        WHERE is_active = 1 
        AND scraped_at >= datetime('now', ?)
    '''
    params = [f'-{days_back} days']
    
    if category:
        query += ' AND category = ?'
        params.append(category)
    
    if source:
        query += ' AND source = ?'
        params.append(source)
    
    query += ' ORDER BY scraped_at DESC LIMIT ? OFFSET ?'
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def get_opportunities_for_user(user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    """Get opportunities matching user preferences that haven't been sent yet."""
    user = get_user_by_id(user_id)
    if not user:
        return []
    
    preferences = user['preferences'].split(',')
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get opportunities not yet sent to this user
    placeholders = ','.join(['?' for _ in preferences])
    cursor.execute(f'''
        SELECT o.* FROM opportunities o
        WHERE o.is_active = 1
        AND o.id NOT IN (
            SELECT opportunity_id FROM user_opportunities WHERE user_id = ?
        )
        AND (
            o.category IN ({placeholders})
            OR o.title LIKE '%' || ? || '%'
        )
        ORDER BY o.scraped_at DESC
        LIMIT ?
    ''', [user_id] + preferences + [preferences[0] if preferences else ''] + [limit])
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def search_opportunities(query: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Full-text search for opportunities."""
    conn = get_connection()
    cursor = conn.cursor()
    
    search_term = f'%{query}%'
    cursor.execute('''
        SELECT * FROM opportunities 
        WHERE is_active = 1
        AND (
            title LIKE ? 
            OR description LIKE ?
            OR source LIKE ?
            OR category LIKE ?
        )
        ORDER BY scraped_at DESC
        LIMIT ?
    ''', (search_term, search_term, search_term, search_term, limit))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# ============================================
# USER-OPPORTUNITY TRACKING
# ============================================

def mark_opportunity_sent(user_id: int, opportunity_id: int):
    """Record that an opportunity was sent to a user."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO user_opportunities (user_id, opportunity_id)
            VALUES (?, ?)
        ''', (user_id, opportunity_id))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Already sent
    finally:
        conn.close()


def mark_opportunity_clicked(user_id: int, opportunity_id: int):
    """Record that a user clicked on an opportunity."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE user_opportunities 
        SET clicked_at = CURRENT_TIMESTAMP
        WHERE user_id = ? AND opportunity_id = ?
    ''', (user_id, opportunity_id))
    
    conn.commit()
    conn.close()
    
    # Log analytics event
    log_event("opportunity_clicked", user_id=user_id, opportunity_id=opportunity_id)


def mark_opportunity_applied(user_id: int, opportunity_id: int):
    """Record that a user applied to an opportunity."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE user_opportunities 
        SET applied = 1
        WHERE user_id = ? AND opportunity_id = ?
    ''', (user_id, opportunity_id))
    
    conn.commit()
    conn.close()
    
    # Log analytics event
    log_event("opportunity_applied", user_id=user_id, opportunity_id=opportunity_id)


# ============================================
# EMAIL LOGGING
# ============================================

def log_email(user_id: int, subject: str, opportunity_count: int, status: str = 'sent', error: str = None):
    """Log an email sent to a user."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO email_log (user_id, subject, opportunity_count, status, error_message)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, subject, opportunity_count, status, error))
    
    conn.commit()
    conn.close()


def get_email_history(user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """Get email history for a user."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM email_log 
        WHERE user_id = ?
        ORDER BY sent_at DESC
        LIMIT ?
    ''', (user_id, limit))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# ============================================
# SCRAPER TRACKING
# ============================================

def start_scraper_run() -> int:
    """Start a new scraper run and return its ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('INSERT INTO scraper_runs DEFAULT VALUES')
    run_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    return run_id


def complete_scraper_run(run_id: int, sites_scraped: int, opportunities_found: int, new_opportunities: int, status: str = 'completed', error: str = None):
    """Complete a scraper run with results."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE scraper_runs 
        SET completed_at = CURRENT_TIMESTAMP,
            sites_scraped = ?,
            opportunities_found = ?,
            new_opportunities = ?,
            status = ?,
            error_message = ?
        WHERE id = ?
    ''', (sites_scraped, opportunities_found, new_opportunities, status, error, run_id))
    
    conn.commit()
    conn.close()


def get_scraper_history(limit: int = 10) -> List[Dict[str, Any]]:
    """Get recent scraper run history."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM scraper_runs 
        ORDER BY started_at DESC
        LIMIT ?
    ''', (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# ============================================
# ANALYTICS
# ============================================

def log_event(event_type: str, user_id: int = None, opportunity_id: int = None, metadata: Dict = None):
    """Log an analytics event."""
    conn = get_connection()
    cursor = conn.cursor()
    
    metadata_json = json.dumps(metadata) if metadata else None
    
    cursor.execute('''
        INSERT INTO analytics_events (event_type, user_id, opportunity_id, metadata)
        VALUES (?, ?, ?, ?)
    ''', (event_type, user_id, opportunity_id, metadata_json))
    
    conn.commit()
    conn.close()


def get_dashboard_stats() -> Dict[str, Any]:
    """Get dashboard statistics."""
    conn = get_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    # Total users
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
    stats['total_users'] = cursor.fetchone()[0]
    
    # Users by country
    cursor.execute('''
        SELECT country, COUNT(*) as count 
        FROM users WHERE is_active = 1 
        GROUP BY country 
        ORDER BY count DESC 
        LIMIT 10
    ''')
    stats['users_by_country'] = [dict(row) for row in cursor.fetchall()]
    
    # Total opportunities
    cursor.execute('SELECT COUNT(*) FROM opportunities WHERE is_active = 1')
    stats['total_opportunities'] = cursor.fetchone()[0]
    
    # Opportunities by category
    cursor.execute('''
        SELECT category, COUNT(*) as count 
        FROM opportunities WHERE is_active = 1 
        GROUP BY category 
        ORDER BY count DESC
    ''')
    stats['opportunities_by_category'] = [dict(row) for row in cursor.fetchall()]
    
    # Opportunities by source
    cursor.execute('''
        SELECT source, COUNT(*) as count 
        FROM opportunities WHERE is_active = 1 
        GROUP BY source 
        ORDER BY count DESC
        LIMIT 10
    ''')
    stats['opportunities_by_source'] = [dict(row) for row in cursor.fetchall()]
    
    # Emails sent today
    cursor.execute('''
        SELECT COUNT(*) FROM email_log 
        WHERE DATE(sent_at) = DATE('now')
    ''')
    stats['emails_today'] = cursor.fetchone()[0]
    
    # Click rate (last 30 days)
    cursor.execute('''
        SELECT 
            COUNT(*) as total_sent,
            SUM(CASE WHEN clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicked
        FROM user_opportunities
        WHERE sent_at >= datetime('now', '-30 days')
    ''')
    row = cursor.fetchone()
    total_sent = row[0] or 1
    clicked = row[1] or 0
    stats['click_rate_30d'] = round((clicked / total_sent) * 100, 2)
    
    # Application rate (last 30 days)
    cursor.execute('''
        SELECT 
            COUNT(*) as total_sent,
            SUM(applied) as applied
        FROM user_opportunities
        WHERE sent_at >= datetime('now', '-30 days')
    ''')
    row = cursor.fetchone()
    total_sent = row[0] or 1
    applied = row[1] or 0
    stats['application_rate_30d'] = round((applied / total_sent) * 100, 2)
    
    # New users this week
    cursor.execute('''
        SELECT COUNT(*) FROM users 
        WHERE created_at >= datetime('now', '-7 days')
    ''')
    stats['new_users_7d'] = cursor.fetchone()[0]
    
    # New opportunities this week
    cursor.execute('''
        SELECT COUNT(*) FROM opportunities 
        WHERE scraped_at >= datetime('now', '-7 days')
    ''')
    stats['new_opportunities_7d'] = cursor.fetchone()[0]
    
    conn.close()
    return stats


def get_user_engagement_report(days: int = 30) -> List[Dict[str, Any]]:
    """Get user engagement metrics over time."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            DATE(created_at) as date,
            event_type,
            COUNT(*) as count
        FROM analytics_events
        WHERE created_at >= datetime('now', ?)
        GROUP BY DATE(created_at), event_type
        ORDER BY date DESC
    ''', (f'-{days} days',))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def get_opportunity_performance(days: int = 30) -> List[Dict[str, Any]]:
    """Get performance metrics for opportunities."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            o.id,
            o.title,
            o.source,
            o.category,
            COUNT(uo.id) as times_sent,
            SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
            SUM(uo.applied) as applications
        FROM opportunities o
        LEFT JOIN user_opportunities uo ON o.id = uo.opportunity_id
        WHERE o.scraped_at >= datetime('now', ?)
        GROUP BY o.id
        HAVING times_sent > 0
        ORDER BY clicks DESC
        LIMIT 20
    ''', (f'-{days} days',))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# ============================================
# MAINTENANCE
# ============================================

def cleanup_old_data(days: int = 90):
    """Clean up old data from the database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Deactivate old opportunities
    cursor.execute('''
        UPDATE opportunities 
        SET is_active = 0 
        WHERE scraped_at < datetime('now', ?)
    ''', (f'-{days} days',))
    deactivated_opportunities = cursor.rowcount
    
    # Delete old analytics events
    cursor.execute('''
        DELETE FROM analytics_events 
        WHERE created_at < datetime('now', ?)
    ''', (f'-{days} days',))
    deleted_events = cursor.rowcount
    
    conn.commit()
    conn.close()
    
    return {
        "deactivated_opportunities": deactivated_opportunities,
        "deleted_analytics_events": deleted_events
    }


def get_database_stats() -> Dict[str, Any]:
    """Get database statistics for monitoring."""
    conn = get_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    tables = ['users', 'opportunities', 'user_opportunities', 'email_log', 'scraper_runs', 'analytics_events']
    for table in tables:
        cursor.execute(f'SELECT COUNT(*) FROM {table}')
        stats[f'{table}_count'] = cursor.fetchone()[0]
    
    # Database file size
    if os.path.exists(DB_PATH):
        stats['db_size_mb'] = round(os.path.getsize(DB_PATH) / (1024 * 1024), 2)
    
    conn.close()
    return stats


# Initialize database on module import
if __name__ == "__main__":
    init_db()
    print(get_database_stats())
