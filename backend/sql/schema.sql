-- ============================================
-- Opportunity Connect Database Schema
-- SQLite Database
-- ============================================

-- Users Table
-- Stores registered users who want opportunity updates
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    country TEXT NOT NULL,
    phone TEXT,
    address TEXT,
    preferences TEXT NOT NULL,  -- Comma-separated: job,scholarship,training
    frequency TEXT NOT NULL,    -- daily, weekly, monthly
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Opportunities Table
-- Stores scraped opportunities from various sources
CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    source TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    description TEXT,
    location TEXT,
    deadline TEXT,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active INTEGER DEFAULT 1
);

-- User-Opportunity Interactions
-- Tracks what opportunities were sent to users and their engagement
CREATE TABLE IF NOT EXISTS user_opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    opportunity_id INTEGER NOT NULL,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    clicked_at TIMESTAMP,
    applied INTEGER DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (opportunity_id) REFERENCES opportunities(id) ON DELETE CASCADE,
    UNIQUE(user_id, opportunity_id)
);

-- Email Log
-- Tracks all emails sent to users
CREATE TABLE IF NOT EXISTS email_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    subject TEXT NOT NULL,
    opportunity_count INTEGER DEFAULT 0,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'sent',  -- sent, failed, bounced
    error_message TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Scraper Runs
-- Tracks history of scraping operations
CREATE TABLE IF NOT EXISTS scraper_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    sites_scraped INTEGER DEFAULT 0,
    opportunities_found INTEGER DEFAULT 0,
    new_opportunities INTEGER DEFAULT 0,
    status TEXT DEFAULT 'running',  -- running, completed, failed
    error_message TEXT
);

-- Analytics Events
-- Tracks user behavior and system events
CREATE TABLE IF NOT EXISTS analytics_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    user_id INTEGER,
    opportunity_id INTEGER,
    metadata TEXT,  -- JSON string for additional data
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- INDEXES
-- ============================================

-- User indexes
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_country ON users(country);
CREATE INDEX IF NOT EXISTS idx_users_active ON users(is_active);
CREATE INDEX IF NOT EXISTS idx_users_frequency ON users(frequency);

-- Opportunity indexes
CREATE INDEX IF NOT EXISTS idx_opportunities_source ON opportunities(source);
CREATE INDEX IF NOT EXISTS idx_opportunities_category ON opportunities(category);
CREATE INDEX IF NOT EXISTS idx_opportunities_active ON opportunities(is_active);
CREATE INDEX IF NOT EXISTS idx_opportunities_scraped ON opportunities(scraped_at);

-- User-opportunity indexes
CREATE INDEX IF NOT EXISTS idx_user_opportunities_user ON user_opportunities(user_id);
CREATE INDEX IF NOT EXISTS idx_user_opportunities_opp ON user_opportunities(opportunity_id);
CREATE INDEX IF NOT EXISTS idx_user_opportunities_sent ON user_opportunities(sent_at);

-- Analytics indexes
CREATE INDEX IF NOT EXISTS idx_analytics_event_type ON analytics_events(event_type);
CREATE INDEX IF NOT EXISTS idx_analytics_user ON analytics_events(user_id);
CREATE INDEX IF NOT EXISTS idx_analytics_created ON analytics_events(created_at);

-- ============================================
-- VIEWS
-- ============================================

-- Active users with their stats
CREATE VIEW IF NOT EXISTS vw_user_stats AS
SELECT 
    u.id,
    u.first_name,
    u.last_name,
    u.email,
    u.country,
    u.preferences,
    u.frequency,
    u.created_at,
    COUNT(DISTINCT uo.opportunity_id) as opportunities_received,
    SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
    SUM(uo.applied) as applications
FROM users u
LEFT JOIN user_opportunities uo ON u.id = uo.user_id
WHERE u.is_active = 1
GROUP BY u.id;

-- Opportunity performance metrics
CREATE VIEW IF NOT EXISTS vw_opportunity_performance AS
SELECT 
    o.id,
    o.title,
    o.source,
    o.category,
    o.scraped_at,
    COUNT(uo.id) as times_sent,
    SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
    SUM(uo.applied) as applications,
    ROUND(
        SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1.0 ELSE 0 END) / 
        NULLIF(COUNT(uo.id), 0) * 100, 
    2) as click_rate
FROM opportunities o
LEFT JOIN user_opportunities uo ON o.id = uo.opportunity_id
WHERE o.is_active = 1
GROUP BY o.id;

-- Daily metrics summary
CREATE VIEW IF NOT EXISTS vw_daily_metrics AS
SELECT 
    DATE(created_at) as date,
    SUM(CASE WHEN event_type = 'user_registered' THEN 1 ELSE 0 END) as new_users,
    SUM(CASE WHEN event_type = 'opportunity_clicked' THEN 1 ELSE 0 END) as clicks,
    SUM(CASE WHEN event_type = 'opportunity_applied' THEN 1 ELSE 0 END) as applications
FROM analytics_events
GROUP BY DATE(created_at)
ORDER BY date DESC;
