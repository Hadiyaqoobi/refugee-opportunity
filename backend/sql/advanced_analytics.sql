-- ============================================
-- Advanced Analytics Queries
-- Opportunity Connect
-- ============================================

-- ============================================
-- USER ANALYTICS
-- ============================================

-- User funnel analysis
WITH user_funnel AS (
    SELECT 
        COUNT(DISTINCT u.id) as total_users,
        COUNT(DISTINCT CASE WHEN u.email_verified = 1 THEN u.id END) as verified_users,
        COUNT(DISTINCT CASE WHEN up.id IS NOT NULL THEN u.id END) as profile_completed,
        COUNT(DISTINCT CASE WHEN uov.id IS NOT NULL THEN u.id END) as viewed_opportunities,
        COUNT(DISTINCT CASE WHEN uso.id IS NOT NULL THEN u.id END) as saved_opportunities,
        COUNT(DISTINCT CASE WHEN ua.id IS NOT NULL THEN u.id END) as applied_users
    FROM users u
    LEFT JOIN user_profiles up ON u.id = up.user_id AND up.profile_completion_percent >= 50
    LEFT JOIN user_opportunity_views uov ON u.id = uov.user_id
    LEFT JOIN user_saved_opportunities uso ON u.id = uso.user_id
    LEFT JOIN user_applications ua ON u.id = ua.user_id AND ua.status = 'applied'
    WHERE u.created_at >= datetime('now', '-30 days')
)
SELECT 
    total_users,
    verified_users,
    ROUND(verified_users * 100.0 / NULLIF(total_users, 0), 2) as verification_rate,
    profile_completed,
    ROUND(profile_completed * 100.0 / NULLIF(verified_users, 0), 2) as profile_completion_rate,
    viewed_opportunities,
    ROUND(viewed_opportunities * 100.0 / NULLIF(profile_completed, 0), 2) as view_rate,
    saved_opportunities,
    ROUND(saved_opportunities * 100.0 / NULLIF(viewed_opportunities, 0), 2) as save_rate,
    applied_users,
    ROUND(applied_users * 100.0 / NULLIF(saved_opportunities, 0), 2) as application_rate
FROM user_funnel;


-- User cohort retention analysis
WITH cohorts AS (
    SELECT 
        id as user_id,
        DATE(created_at, 'start of month') as cohort_month
    FROM users
    WHERE created_at >= datetime('now', '-6 months')
),
user_activity AS (
    SELECT 
        user_id,
        DATE(created_at, 'start of month') as activity_month
    FROM analytics_events
    WHERE created_at >= datetime('now', '-6 months')
    GROUP BY user_id, DATE(created_at, 'start of month')
)
SELECT 
    c.cohort_month,
    COUNT(DISTINCT c.user_id) as cohort_size,
    COUNT(DISTINCT CASE WHEN ua.activity_month = c.cohort_month THEN c.user_id END) as month_0,
    COUNT(DISTINCT CASE WHEN ua.activity_month = DATE(c.cohort_month, '+1 month') THEN c.user_id END) as month_1,
    COUNT(DISTINCT CASE WHEN ua.activity_month = DATE(c.cohort_month, '+2 months') THEN c.user_id END) as month_2,
    COUNT(DISTINCT CASE WHEN ua.activity_month = DATE(c.cohort_month, '+3 months') THEN c.user_id END) as month_3,
    ROUND(COUNT(DISTINCT CASE WHEN ua.activity_month = DATE(c.cohort_month, '+1 month') THEN c.user_id END) * 100.0 / NULLIF(COUNT(DISTINCT c.user_id), 0), 2) as retention_month_1,
    ROUND(COUNT(DISTINCT CASE WHEN ua.activity_month = DATE(c.cohort_month, '+2 months') THEN c.user_id END) * 100.0 / NULLIF(COUNT(DISTINCT c.user_id), 0), 2) as retention_month_2,
    ROUND(COUNT(DISTINCT CASE WHEN ua.activity_month = DATE(c.cohort_month, '+3 months') THEN c.user_id END) * 100.0 / NULLIF(COUNT(DISTINCT c.user_id), 0), 2) as retention_month_3
FROM cohorts c
LEFT JOIN user_activity ua ON c.user_id = ua.user_id
GROUP BY c.cohort_month
ORDER BY c.cohort_month;


-- User engagement scoring
WITH user_activity_30d AS (
    SELECT 
        u.id as user_id,
        u.email,
        u.first_name,
        u.last_name,
        COUNT(DISTINCT ae.id) as total_events,
        COUNT(DISTINCT CASE WHEN ae.event_type = 'page_view' THEN ae.id END) as page_views,
        COUNT(DISTINCT CASE WHEN ae.event_type = 'opportunity_viewed' THEN ae.id END) as opportunity_views,
        COUNT(DISTINCT CASE WHEN ae.event_type = 'opportunity_clicked' THEN ae.id END) as clicks,
        COUNT(DISTINCT CASE WHEN ae.event_type = 'opportunity_saved' THEN ae.id END) as saves,
        COUNT(DISTINCT CASE WHEN ae.event_type = 'opportunity_applied' THEN ae.id END) as applications,
        COUNT(DISTINCT DATE(ae.created_at)) as active_days,
        MAX(ae.created_at) as last_activity
    FROM users u
    LEFT JOIN analytics_events ae ON u.id = ae.user_id 
        AND ae.created_at >= datetime('now', '-30 days')
    WHERE u.status = 'active'
    GROUP BY u.id
)
SELECT 
    user_id,
    email,
    first_name || ' ' || last_name as full_name,
    total_events,
    page_views,
    opportunity_views,
    clicks,
    saves,
    applications,
    active_days,
    last_activity,
    ROUND(
        (page_views * 0.5) +
        (opportunity_views * 1) +
        (clicks * 2) +
        (saves * 3) +
        (applications * 5) +
        (active_days * 2),
    2) as engagement_score,
    CASE 
        WHEN applications >= 5 AND active_days >= 15 THEN 'Power User'
        WHEN applications >= 2 OR (clicks >= 10 AND active_days >= 7) THEN 'Active User'
        WHEN opportunity_views >= 5 OR active_days >= 3 THEN 'Engaged User'
        WHEN total_events > 0 THEN 'Casual User'
        ELSE 'Dormant User'
    END as user_segment
FROM user_activity_30d
ORDER BY engagement_score DESC;


-- User geographic distribution
SELECT 
    country,
    state,
    city,
    COUNT(*) as user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as percentage,
    SUM(COUNT(*)) OVER (ORDER BY COUNT(*) DESC) as cumulative_users,
    ROUND(SUM(COUNT(*)) OVER (ORDER BY COUNT(*) DESC) * 100.0 / SUM(COUNT(*)) OVER (), 2) as cumulative_percentage
FROM users
WHERE status = 'active'
GROUP BY country, state, city
ORDER BY user_count DESC
LIMIT 50;


-- ============================================
-- OPPORTUNITY ANALYTICS
-- ============================================

-- Opportunity performance metrics
SELECT 
    o.id,
    o.title,
    o.organization,
    o.category,
    o.location,
    o.posted_date,
    o.view_count,
    o.click_count,
    o.save_count,
    o.apply_count,
    ROUND(o.click_count * 100.0 / NULLIF(o.view_count, 0), 2) as click_through_rate,
    ROUND(o.save_count * 100.0 / NULLIF(o.view_count, 0), 2) as save_rate,
    ROUND(o.apply_count * 100.0 / NULLIF(o.click_count, 0), 2) as apply_rate,
    ROUND(o.apply_count * 100.0 / NULLIF(o.view_count, 0), 2) as conversion_rate,
    o.relevance_score,
    o.quality_score,
    RANK() OVER (PARTITION BY o.category ORDER BY o.apply_count DESC) as rank_in_category
FROM opportunities o
WHERE o.status = 'active'
    AND o.posted_date >= datetime('now', '-30 days')
ORDER BY o.apply_count DESC
LIMIT 100;


-- Opportunity category performance
SELECT 
    COALESCE(o.category, 'uncategorized') as category,
    COUNT(*) as total_opportunities,
    SUM(o.view_count) as total_views,
    SUM(o.click_count) as total_clicks,
    SUM(o.save_count) as total_saves,
    SUM(o.apply_count) as total_applications,
    ROUND(AVG(o.view_count), 1) as avg_views,
    ROUND(AVG(o.click_count), 1) as avg_clicks,
    ROUND(AVG(o.apply_count), 1) as avg_applications,
    ROUND(SUM(o.click_count) * 100.0 / NULLIF(SUM(o.view_count), 0), 2) as overall_ctr,
    ROUND(SUM(o.apply_count) * 100.0 / NULLIF(SUM(o.click_count), 0), 2) as overall_apply_rate,
    ROUND(AVG(o.relevance_score), 3) as avg_relevance_score
FROM opportunities o
WHERE o.status = 'active'
GROUP BY o.category
ORDER BY total_applications DESC;


-- Source performance analysis
SELECT 
    os.name as source_name,
    os.url as source_url,
    COUNT(o.id) as total_opportunities,
    COUNT(CASE WHEN o.status = 'active' THEN 1 END) as active_opportunities,
    SUM(o.view_count) as total_views,
    SUM(o.apply_count) as total_applications,
    ROUND(AVG(o.quality_score), 3) as avg_quality_score,
    ROUND(SUM(o.apply_count) * 100.0 / NULLIF(SUM(o.view_count), 0), 2) as conversion_rate,
    os.last_scraped_at,
    os.failure_count,
    ROUND(
        (julianday('now') - julianday(os.last_success_at)) * 24, 
    1) as hours_since_success
FROM opportunity_sources os
LEFT JOIN opportunities o ON os.id = o.source_id
WHERE os.is_active = 1
GROUP BY os.id
ORDER BY total_applications DESC;


-- Opportunity freshness analysis
SELECT 
    CASE 
        WHEN julianday('now') - julianday(posted_date) < 1 THEN 'Today'
        WHEN julianday('now') - julianday(posted_date) < 7 THEN 'This Week'
        WHEN julianday('now') - julianday(posted_date) < 14 THEN 'Last Week'
        WHEN julianday('now') - julianday(posted_date) < 30 THEN 'This Month'
        ELSE 'Older'
    END as age_bucket,
    COUNT(*) as opportunity_count,
    SUM(view_count) as total_views,
    SUM(apply_count) as total_applications,
    ROUND(AVG(view_count), 1) as avg_views,
    ROUND(AVG(apply_count), 1) as avg_applications,
    ROUND(SUM(apply_count) * 100.0 / NULLIF(SUM(view_count), 0), 2) as conversion_rate
FROM opportunities
WHERE status = 'active'
GROUP BY age_bucket
ORDER BY 
    CASE age_bucket 
        WHEN 'Today' THEN 1
        WHEN 'This Week' THEN 2
        WHEN 'Last Week' THEN 3
        WHEN 'This Month' THEN 4
        ELSE 5
    END;


-- Salary distribution analysis
SELECT 
    category,
    COUNT(*) as opportunity_count,
    MIN(salary_min) as min_salary,
    MAX(salary_max) as max_salary,
    ROUND(AVG(salary_min), 0) as avg_min_salary,
    ROUND(AVG(salary_max), 0) as avg_max_salary,
    ROUND(AVG((salary_min + salary_max) / 2.0), 0) as avg_midpoint,
    ROUND(
        (SELECT AVG((salary_min + salary_max) / 2.0) 
         FROM opportunities o2 
         WHERE o2.category = opportunities.category 
         AND o2.salary_min IS NOT NULL
         ORDER BY (salary_min + salary_max) / 2.0
         LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM opportunities o3 WHERE o3.category = opportunities.category AND o3.salary_min IS NOT NULL)),
    0) as median_salary
FROM opportunities
WHERE salary_min IS NOT NULL 
    AND salary_max IS NOT NULL
    AND status = 'active'
GROUP BY category
ORDER BY avg_midpoint DESC;


-- ============================================
-- APPLICATION ANALYTICS
-- ============================================

-- Application funnel by stage
SELECT 
    status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as percentage,
    AVG(julianday(updated_at) - julianday(created_at)) as avg_days_in_stage
FROM user_applications
WHERE created_at >= datetime('now', '-90 days')
GROUP BY status
ORDER BY 
    CASE status
        WHEN 'saved' THEN 1
        WHEN 'preparing' THEN 2
        WHEN 'applied' THEN 3
        WHEN 'interviewing' THEN 4
        WHEN 'offer' THEN 5
        WHEN 'accepted' THEN 6
        WHEN 'rejected' THEN 7
        WHEN 'withdrawn' THEN 8
    END;


-- Application success rate by user characteristics
SELECT 
    up.education_level,
    up.experience_years,
    COUNT(ua.id) as total_applications,
    COUNT(CASE WHEN ua.status IN ('offer', 'accepted') THEN 1 END) as successful,
    COUNT(CASE WHEN ua.status = 'rejected' THEN 1 END) as rejected,
    ROUND(
        COUNT(CASE WHEN ua.status IN ('offer', 'accepted') THEN 1 END) * 100.0 / 
        NULLIF(COUNT(ua.id), 0), 
    2) as success_rate
FROM user_applications ua
JOIN users u ON ua.user_id = u.id
JOIN user_profiles up ON u.id = up.user_id
WHERE ua.status NOT IN ('saved', 'preparing', 'withdrawn')
GROUP BY up.education_level, up.experience_years
HAVING COUNT(ua.id) >= 10
ORDER BY success_rate DESC;


-- Time to application analysis
SELECT 
    o.category,
    ROUND(AVG(
        julianday(ua.applied_at) - julianday(uov.first_viewed_at)
    ) * 24, 1) as avg_hours_to_apply,
    ROUND(MIN(
        julianday(ua.applied_at) - julianday(uov.first_viewed_at)
    ) * 24, 1) as min_hours_to_apply,
    ROUND(MAX(
        julianday(ua.applied_at) - julianday(uov.first_viewed_at)
    ) * 24, 1) as max_hours_to_apply,
    COUNT(*) as application_count
FROM user_applications ua
JOIN opportunities o ON ua.opportunity_id = o.id
JOIN user_opportunity_views uov ON ua.user_id = uov.user_id 
    AND ua.opportunity_id = uov.opportunity_id
WHERE ua.applied_at IS NOT NULL
    AND uov.first_viewed_at IS NOT NULL
GROUP BY o.category
ORDER BY avg_hours_to_apply;


-- ============================================
-- EMAIL ANALYTICS
-- ============================================

-- Email campaign performance
SELECT 
    DATE(scheduled_at) as send_date,
    COUNT(*) as total_sent,
    COUNT(CASE WHEN status = 'delivered' THEN 1 END) as delivered,
    COUNT(CASE WHEN status = 'opened' THEN 1 END) as opened,
    COUNT(CASE WHEN status = 'clicked' THEN 1 END) as clicked,
    COUNT(CASE WHEN status = 'bounced' THEN 1 END) as bounced,
    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
    ROUND(COUNT(CASE WHEN status = 'delivered' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 2) as delivery_rate,
    ROUND(COUNT(CASE WHEN status = 'opened' THEN 1 END) * 100.0 / NULLIF(COUNT(CASE WHEN status = 'delivered' THEN 1 END), 0), 2) as open_rate,
    ROUND(COUNT(CASE WHEN status = 'clicked' THEN 1 END) * 100.0 / NULLIF(COUNT(CASE WHEN status = 'opened' THEN 1 END), 0), 2) as click_rate,
    ROUND(COUNT(CASE WHEN status = 'bounced' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 2) as bounce_rate
FROM email_queue
WHERE scheduled_at >= datetime('now', '-30 days')
GROUP BY DATE(scheduled_at)
ORDER BY send_date DESC;


-- Email template performance
SELECT 
    et.name as template_name,
    et.template_type,
    COUNT(eq.id) as total_sent,
    ROUND(AVG(CASE WHEN eq.status = 'opened' THEN 1 ELSE 0 END) * 100, 2) as open_rate,
    ROUND(AVG(CASE WHEN eq.status = 'clicked' THEN 1 ELSE 0 END) * 100, 2) as click_rate,
    ROUND(AVG(CASE WHEN eq.status = 'bounced' THEN 1 ELSE 0 END) * 100, 2) as bounce_rate
FROM email_templates et
LEFT JOIN email_queue eq ON et.id = eq.template_id
WHERE eq.scheduled_at >= datetime('now', '-90 days')
GROUP BY et.id
ORDER BY total_sent DESC;


-- ============================================
-- SCRAPER ANALYTICS
-- ============================================

-- Scraper performance trends
SELECT 
    DATE(started_at) as run_date,
    COUNT(*) as total_runs,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as successful_runs,
    SUM(opportunities_found) as total_found,
    SUM(opportunities_new) as total_new,
    SUM(opportunities_updated) as total_updated,
    SUM(errors_count) as total_errors,
    ROUND(AVG(duration_seconds), 1) as avg_duration_seconds,
    ROUND(SUM(opportunities_new) * 1.0 / NULLIF(SUM(opportunities_found), 0) * 100, 2) as new_opportunity_rate
FROM scraper_runs
WHERE started_at >= datetime('now', '-30 days')
GROUP BY DATE(started_at)
ORDER BY run_date DESC;


-- Source reliability analysis
SELECT 
    os.name as source_name,
    COUNT(sr.id) as total_runs,
    SUM(CASE WHEN sr.status = 'completed' THEN 1 ELSE 0 END) as successful_runs,
    SUM(CASE WHEN sr.status = 'failed' THEN 1 ELSE 0 END) as failed_runs,
    ROUND(SUM(CASE WHEN sr.status = 'completed' THEN 1.0 ELSE 0 END) / NULLIF(COUNT(sr.id), 0) * 100, 2) as success_rate,
    ROUND(AVG(sr.duration_seconds), 1) as avg_duration,
    SUM(sr.opportunities_new) as total_new_opportunities,
    ROUND(AVG(sr.opportunities_new), 1) as avg_new_per_run,
    os.failure_count as consecutive_failures
FROM opportunity_sources os
LEFT JOIN scraper_runs sr ON os.id = sr.source_id
WHERE sr.started_at >= datetime('now', '-30 days')
GROUP BY os.id
ORDER BY success_rate DESC, total_new_opportunities DESC;


-- ============================================
-- DASHBOARD SUMMARY QUERIES
-- ============================================

-- Real-time dashboard metrics
SELECT 
    -- Users
    (SELECT COUNT(*) FROM users WHERE status = 'active') as total_active_users,
    (SELECT COUNT(*) FROM users WHERE created_at >= datetime('now', '-24 hours')) as new_users_24h,
    (SELECT COUNT(*) FROM users WHERE created_at >= datetime('now', '-7 days')) as new_users_7d,
    (SELECT COUNT(DISTINCT user_id) FROM analytics_events WHERE created_at >= datetime('now', '-24 hours')) as active_users_24h,
    
    -- Opportunities
    (SELECT COUNT(*) FROM opportunities WHERE status = 'active') as active_opportunities,
    (SELECT COUNT(*) FROM opportunities WHERE scraped_at >= datetime('now', '-24 hours')) as new_opportunities_24h,
    (SELECT COUNT(*) FROM opportunities WHERE status = 'active' AND application_deadline < datetime('now', '+7 days')) as expiring_soon,
    
    -- Engagement
    (SELECT COUNT(*) FROM user_applications WHERE applied_at >= datetime('now', '-24 hours')) as applications_24h,
    (SELECT COUNT(*) FROM user_saved_opportunities WHERE created_at >= datetime('now', '-24 hours')) as saves_24h,
    (SELECT SUM(view_count) FROM opportunities WHERE scraped_at >= datetime('now', '-24 hours')) as views_24h,
    
    -- Email
    (SELECT COUNT(*) FROM email_queue WHERE status = 'sent' AND sent_at >= datetime('now', '-24 hours')) as emails_sent_24h,
    (SELECT ROUND(AVG(CASE WHEN status = 'opened' THEN 1 ELSE 0 END) * 100, 2) FROM email_queue WHERE sent_at >= datetime('now', '-7 days')) as email_open_rate_7d,
    
    -- Scraper
    (SELECT COUNT(*) FROM scraper_runs WHERE status = 'completed' AND started_at >= datetime('now', '-24 hours')) as scraper_runs_24h,
    (SELECT SUM(opportunities_new) FROM scraper_runs WHERE started_at >= datetime('now', '-24 hours')) as opportunities_scraped_24h;


-- Weekly trends comparison
WITH current_week AS (
    SELECT 
        COUNT(DISTINCT CASE WHEN ae.event_type = 'user_registered' THEN ae.user_id END) as new_users,
        COUNT(DISTINCT ae.user_id) as active_users,
        COUNT(CASE WHEN ae.event_type = 'opportunity_applied' THEN 1 END) as applications,
        COUNT(CASE WHEN ae.event_type = 'opportunity_viewed' THEN 1 END) as views
    FROM analytics_events ae
    WHERE ae.created_at >= datetime('now', '-7 days')
),
previous_week AS (
    SELECT 
        COUNT(DISTINCT CASE WHEN ae.event_type = 'user_registered' THEN ae.user_id END) as new_users,
        COUNT(DISTINCT ae.user_id) as active_users,
        COUNT(CASE WHEN ae.event_type = 'opportunity_applied' THEN 1 END) as applications,
        COUNT(CASE WHEN ae.event_type = 'opportunity_viewed' THEN 1 END) as views
    FROM analytics_events ae
    WHERE ae.created_at >= datetime('now', '-14 days')
        AND ae.created_at < datetime('now', '-7 days')
)
SELECT 
    cw.new_users as current_new_users,
    pw.new_users as previous_new_users,
    ROUND((cw.new_users - pw.new_users) * 100.0 / NULLIF(pw.new_users, 0), 2) as new_users_change_pct,
    cw.active_users as current_active_users,
    pw.active_users as previous_active_users,
    ROUND((cw.active_users - pw.active_users) * 100.0 / NULLIF(pw.active_users, 0), 2) as active_users_change_pct,
    cw.applications as current_applications,
    pw.applications as previous_applications,
    ROUND((cw.applications - pw.applications) * 100.0 / NULLIF(pw.applications, 0), 2) as applications_change_pct,
    cw.views as current_views,
    pw.views as previous_views,
    ROUND((cw.views - pw.views) * 100.0 / NULLIF(pw.views, 0), 2) as views_change_pct
FROM current_week cw, previous_week pw;
