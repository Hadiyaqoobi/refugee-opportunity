-- ============================================
-- Opportunity Connect - Common SQL Queries
-- Analytics & Reporting Queries
-- ============================================

-- ============================================
-- USER ANALYTICS
-- ============================================

-- Get user registration trend (last 30 days)
SELECT 
    DATE(created_at) as registration_date,
    COUNT(*) as new_users,
    SUM(COUNT(*)) OVER (ORDER BY DATE(created_at)) as cumulative_users
FROM users
WHERE created_at >= datetime('now', '-30 days')
GROUP BY DATE(created_at)
ORDER BY registration_date;

-- Get users by country
SELECT 
    country,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM users WHERE is_active = 1), 2) as percentage
FROM users
WHERE is_active = 1
GROUP BY country
ORDER BY user_count DESC
LIMIT 10;

-- Get users by preference category
WITH preference_split AS (
    SELECT 
        id,
        TRIM(value) as preference
    FROM users, json_each('["' || REPLACE(preferences, ',', '","') || '"]')
    WHERE is_active = 1
)
SELECT 
    preference,
    COUNT(*) as user_count
FROM preference_split
GROUP BY preference
ORDER BY user_count DESC;

-- User engagement by frequency setting
SELECT 
    frequency,
    COUNT(*) as users,
    AVG(
        (SELECT COUNT(*) FROM user_opportunities WHERE user_id = users.id)
    ) as avg_opportunities_received,
    AVG(
        (SELECT SUM(CASE WHEN clicked_at IS NOT NULL THEN 1 ELSE 0 END) 
         FROM user_opportunities WHERE user_id = users.id)
    ) as avg_clicks
FROM users
WHERE is_active = 1
GROUP BY frequency;

-- ============================================
-- OPPORTUNITY ANALYTICS
-- ============================================

-- Get opportunities by source
SELECT 
    source,
    COUNT(*) as total,
    SUM(CASE WHEN scraped_at >= datetime('now', '-7 days') THEN 1 ELSE 0 END) as last_7_days,
    SUM(CASE WHEN scraped_at >= datetime('now', '-30 days') THEN 1 ELSE 0 END) as last_30_days
FROM opportunities
WHERE is_active = 1
GROUP BY source
ORDER BY total DESC;

-- Get opportunities by category
SELECT 
    COALESCE(category, 'uncategorized') as category,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM opportunities WHERE is_active = 1), 2) as percentage
FROM opportunities
WHERE is_active = 1
GROUP BY category
ORDER BY count DESC;

-- Top performing opportunities (by clicks)
SELECT 
    o.id,
    o.title,
    o.source,
    o.category,
    COUNT(uo.id) as times_sent,
    SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
    ROUND(
        SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1.0 ELSE 0 END) / 
        NULLIF(COUNT(uo.id), 0) * 100, 
    2) as click_rate
FROM opportunities o
INNER JOIN user_opportunities uo ON o.id = uo.opportunity_id
WHERE o.is_active = 1
GROUP BY o.id
HAVING times_sent >= 5
ORDER BY click_rate DESC
LIMIT 20;

-- Opportunities trending this week
SELECT 
    o.id,
    o.title,
    o.source,
    o.category,
    COUNT(uo.id) as sends_this_week,
    SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks_this_week
FROM opportunities o
INNER JOIN user_opportunities uo ON o.id = uo.opportunity_id
WHERE uo.sent_at >= datetime('now', '-7 days')
GROUP BY o.id
ORDER BY clicks_this_week DESC
LIMIT 10;

-- ============================================
-- ENGAGEMENT ANALYTICS
-- ============================================

-- Click funnel analysis
SELECT 
    COUNT(*) as total_sent,
    SUM(CASE WHEN clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicked,
    SUM(applied) as applied,
    ROUND(
        SUM(CASE WHEN clicked_at IS NOT NULL THEN 1.0 ELSE 0 END) / COUNT(*) * 100, 
    2) as click_rate,
    ROUND(
        SUM(applied * 1.0) / NULLIF(SUM(CASE WHEN clicked_at IS NOT NULL THEN 1 ELSE 0 END), 0) * 100, 
    2) as click_to_apply_rate
FROM user_opportunities
WHERE sent_at >= datetime('now', '-30 days');

-- Engagement by day of week
SELECT 
    CASE CAST(strftime('%w', sent_at) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END as day_of_week,
    COUNT(*) as emails_sent,
    SUM(CASE WHEN clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
    ROUND(
        SUM(CASE WHEN clicked_at IS NOT NULL THEN 1.0 ELSE 0 END) / COUNT(*) * 100, 
    2) as click_rate
FROM user_opportunities
GROUP BY strftime('%w', sent_at)
ORDER BY CAST(strftime('%w', sent_at) AS INTEGER);

-- Time to click analysis (in hours)
SELECT 
    CASE 
        WHEN hours_to_click < 1 THEN '< 1 hour'
        WHEN hours_to_click < 6 THEN '1-6 hours'
        WHEN hours_to_click < 24 THEN '6-24 hours'
        WHEN hours_to_click < 72 THEN '1-3 days'
        ELSE '> 3 days'
    END as time_bucket,
    COUNT(*) as click_count
FROM (
    SELECT 
        (julianday(clicked_at) - julianday(sent_at)) * 24 as hours_to_click
    FROM user_opportunities
    WHERE clicked_at IS NOT NULL
) time_data
GROUP BY time_bucket
ORDER BY 
    CASE time_bucket
        WHEN '< 1 hour' THEN 1
        WHEN '1-6 hours' THEN 2
        WHEN '6-24 hours' THEN 3
        WHEN '1-3 days' THEN 4
        ELSE 5
    END;

-- ============================================
-- EMAIL ANALYTICS
-- ============================================

-- Email performance summary
SELECT 
    DATE(sent_at) as date,
    COUNT(*) as emails_sent,
    SUM(opportunity_count) as opportunities_shared,
    ROUND(AVG(opportunity_count), 1) as avg_per_email,
    SUM(CASE WHEN status = 'sent' THEN 1 ELSE 0 END) as successful,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
FROM email_log
WHERE sent_at >= datetime('now', '-30 days')
GROUP BY DATE(sent_at)
ORDER BY date DESC;

-- Email success rate by day
SELECT 
    DATE(sent_at) as date,
    ROUND(
        SUM(CASE WHEN status = 'sent' THEN 1.0 ELSE 0 END) / COUNT(*) * 100, 
    2) as success_rate
FROM email_log
WHERE sent_at >= datetime('now', '-30 days')
GROUP BY DATE(sent_at)
ORDER BY date DESC;

-- ============================================
-- SCRAPER ANALYTICS
-- ============================================

-- Scraper run history
SELECT 
    id,
    started_at,
    completed_at,
    sites_scraped,
    opportunities_found,
    new_opportunities,
    status,
    ROUND(
        (julianday(completed_at) - julianday(started_at)) * 24 * 60, 
    2) as duration_minutes
FROM scraper_runs
ORDER BY started_at DESC
LIMIT 20;

-- Scraper efficiency (new vs duplicate)
SELECT 
    DATE(started_at) as date,
    SUM(opportunities_found) as total_found,
    SUM(new_opportunities) as new_saved,
    SUM(opportunities_found - new_opportunities) as duplicates,
    ROUND(
        SUM(new_opportunities * 1.0) / NULLIF(SUM(opportunities_found), 0) * 100, 
    2) as efficiency_rate
FROM scraper_runs
WHERE status = 'completed'
GROUP BY DATE(started_at)
ORDER BY date DESC;

-- ============================================
-- DASHBOARD QUERIES
-- ============================================

-- Quick stats for dashboard
SELECT 
    (SELECT COUNT(*) FROM users WHERE is_active = 1) as total_users,
    (SELECT COUNT(*) FROM users WHERE created_at >= datetime('now', '-7 days')) as new_users_7d,
    (SELECT COUNT(*) FROM opportunities WHERE is_active = 1) as total_opportunities,
    (SELECT COUNT(*) FROM opportunities WHERE scraped_at >= datetime('now', '-7 days')) as new_opportunities_7d,
    (SELECT COUNT(*) FROM email_log WHERE sent_at >= datetime('now', '-1 day')) as emails_today,
    (SELECT ROUND(
        SUM(CASE WHEN clicked_at IS NOT NULL THEN 1.0 ELSE 0 END) / NULLIF(COUNT(*), 0) * 100, 2
    ) FROM user_opportunities WHERE sent_at >= datetime('now', '-30 days')) as click_rate_30d;

-- ============================================
-- DATA CLEANUP QUERIES
-- ============================================

-- Find duplicate opportunities
SELECT 
    title,
    COUNT(*) as count,
    GROUP_CONCAT(id) as ids
FROM opportunities
GROUP BY LOWER(title)
HAVING count > 1
ORDER BY count DESC;

-- Find inactive users (no engagement in 90 days)
SELECT 
    u.id,
    u.email,
    u.first_name,
    MAX(uo.sent_at) as last_sent,
    MAX(uo.clicked_at) as last_click
FROM users u
LEFT JOIN user_opportunities uo ON u.id = uo.user_id
WHERE u.is_active = 1
GROUP BY u.id
HAVING MAX(uo.clicked_at) < datetime('now', '-90 days')
   OR MAX(uo.clicked_at) IS NULL;

-- Deactivate old opportunities
UPDATE opportunities 
SET is_active = 0 
WHERE scraped_at < datetime('now', '-90 days')
  AND is_active = 1;

-- Archive old analytics events
DELETE FROM analytics_events 
WHERE created_at < datetime('now', '-180 days');
