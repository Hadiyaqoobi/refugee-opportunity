"""
Analytics Module for Opportunity Connect
Provides data analysis, visualization, and reporting capabilities.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter
import json
import re

from db import (
    get_connection,
    get_dashboard_stats,
    get_user_engagement_report,
    get_opportunity_performance
)


class OpportunityAnalytics:
    """Analytics engine for opportunity data analysis."""
    
    def __init__(self):
        """Initialize the analytics engine."""
        self.conn = None
    
    def _get_dataframe(self, query: str, params: tuple = ()) -> pd.DataFrame:
        """Execute query and return results as DataFrame."""
        conn = get_connection()
        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df
    
    # ============================================
    # USER ANALYTICS
    # ============================================
    
    def get_user_growth(self, days: int = 90) -> pd.DataFrame:
        """Get user registration trends over time."""
        query = '''
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as new_users,
                SUM(COUNT(*)) OVER (ORDER BY DATE(created_at)) as cumulative_users
            FROM users
            WHERE created_at >= datetime('now', ?)
            GROUP BY DATE(created_at)
            ORDER BY date
        '''
        return self._get_dataframe(query, (f'-{days} days',))
    
    def get_user_demographics(self) -> Dict[str, Any]:
        """Get user demographic breakdown."""
        # By country
        country_query = '''
            SELECT country, COUNT(*) as count
            FROM users WHERE is_active = 1
            GROUP BY country
            ORDER BY count DESC
        '''
        countries = self._get_dataframe(country_query)
        
        # By frequency preference
        freq_query = '''
            SELECT frequency, COUNT(*) as count
            FROM users WHERE is_active = 1
            GROUP BY frequency
        '''
        frequencies = self._get_dataframe(freq_query)
        
        # By preferences (need to parse comma-separated)
        pref_query = '''SELECT preferences FROM users WHERE is_active = 1'''
        prefs_df = self._get_dataframe(pref_query)
        
        all_prefs = []
        for prefs in prefs_df['preferences']:
            if prefs:
                all_prefs.extend([p.strip() for p in prefs.split(',')])
        
        pref_counts = Counter(all_prefs)
        
        return {
            'by_country': countries.to_dict('records'),
            'by_frequency': frequencies.to_dict('records'),
            'by_preference': [{'preference': k, 'count': v} for k, v in pref_counts.most_common(10)]
        }
    
    def get_user_retention(self, cohort_days: int = 7) -> pd.DataFrame:
        """Calculate user retention by registration cohort."""
        query = '''
            WITH cohorts AS (
                SELECT 
                    id as user_id,
                    DATE(created_at) as cohort_date,
                    (julianday('now') - julianday(created_at)) / ? as cohort_number
                FROM users
                WHERE is_active = 1
            ),
            activity AS (
                SELECT 
                    user_id,
                    MAX(sent_at) as last_activity
                FROM user_opportunities
                GROUP BY user_id
            )
            SELECT 
                c.cohort_number,
                COUNT(DISTINCT c.user_id) as cohort_size,
                COUNT(DISTINCT CASE 
                    WHEN a.last_activity >= datetime('now', '-7 days') 
                    THEN c.user_id 
                END) as active_users
            FROM cohorts c
            LEFT JOIN activity a ON c.user_id = a.user_id
            GROUP BY c.cohort_number
            ORDER BY c.cohort_number
        '''
        df = self._get_dataframe(query, (cohort_days,))
        df['retention_rate'] = (df['active_users'] / df['cohort_size'] * 100).round(2)
        return df
    
    # ============================================
    # OPPORTUNITY ANALYTICS
    # ============================================
    
    def get_opportunity_trends(self, days: int = 30) -> pd.DataFrame:
        """Get opportunity discovery trends."""
        query = '''
            SELECT 
                DATE(scraped_at) as date,
                COUNT(*) as opportunities_found,
                COUNT(DISTINCT source) as sources_scraped,
                COUNT(DISTINCT category) as categories
            FROM opportunities
            WHERE scraped_at >= datetime('now', ?)
            GROUP BY DATE(scraped_at)
            ORDER BY date
        '''
        return self._get_dataframe(query, (f'-{days} days',))
    
    def get_source_performance(self) -> pd.DataFrame:
        """Analyze performance by opportunity source."""
        query = '''
            SELECT 
                o.source,
                COUNT(DISTINCT o.id) as total_opportunities,
                COUNT(uo.id) as times_sent,
                SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
                SUM(uo.applied) as applications,
                ROUND(
                    SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1.0 ELSE 0 END) / 
                    NULLIF(COUNT(uo.id), 0) * 100, 
                2) as click_rate,
                ROUND(
                    SUM(uo.applied * 1.0) / 
                    NULLIF(COUNT(uo.id), 0) * 100, 
                2) as application_rate
            FROM opportunities o
            LEFT JOIN user_opportunities uo ON o.id = uo.opportunity_id
            WHERE o.is_active = 1
            GROUP BY o.source
            ORDER BY total_opportunities DESC
        '''
        return self._get_dataframe(query)
    
    def get_category_analysis(self) -> pd.DataFrame:
        """Analyze opportunities by category."""
        query = '''
            SELECT 
                COALESCE(o.category, 'uncategorized') as category,
                COUNT(DISTINCT o.id) as total_opportunities,
                COUNT(DISTINCT uo.user_id) as unique_users_reached,
                SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as total_clicks,
                SUM(uo.applied) as total_applications
            FROM opportunities o
            LEFT JOIN user_opportunities uo ON o.id = uo.opportunity_id
            WHERE o.is_active = 1
            GROUP BY o.category
            ORDER BY total_opportunities DESC
        '''
        return self._get_dataframe(query)
    
    def get_top_opportunities(self, limit: int = 20, metric: str = 'clicks') -> pd.DataFrame:
        """Get top performing opportunities by specified metric."""
        valid_metrics = ['clicks', 'applications', 'times_sent']
        if metric not in valid_metrics:
            metric = 'clicks'
        
        query = f'''
            SELECT 
                o.id,
                o.title,
                o.source,
                o.category,
                o.url,
                COUNT(uo.id) as times_sent,
                SUM(CASE WHEN uo.clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicks,
                SUM(uo.applied) as applications
            FROM opportunities o
            LEFT JOIN user_opportunities uo ON o.id = uo.opportunity_id
            WHERE o.is_active = 1
            GROUP BY o.id
            HAVING times_sent > 0
            ORDER BY {metric} DESC
            LIMIT ?
        '''
        return self._get_dataframe(query, (limit,))
    
    # ============================================
    # ENGAGEMENT ANALYTICS
    # ============================================
    
    def get_email_performance(self, days: int = 30) -> Dict[str, Any]:
        """Analyze email campaign performance."""
        query = '''
            SELECT 
                DATE(sent_at) as date,
                COUNT(*) as emails_sent,
                SUM(opportunity_count) as opportunities_shared,
                AVG(opportunity_count) as avg_opportunities_per_email,
                SUM(CASE WHEN status = 'sent' THEN 1 ELSE 0 END) as successful,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
            FROM email_log
            WHERE sent_at >= datetime('now', ?)
            GROUP BY DATE(sent_at)
            ORDER BY date
        '''
        daily_stats = self._get_dataframe(query, (f'-{days} days',))
        
        # Overall stats
        total_query = '''
            SELECT 
                COUNT(*) as total_emails,
                SUM(opportunity_count) as total_opportunities,
                AVG(opportunity_count) as avg_per_email,
                SUM(CASE WHEN status = 'sent' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as success_rate
            FROM email_log
            WHERE sent_at >= datetime('now', ?)
        '''
        totals = self._get_dataframe(total_query, (f'-{days} days',))
        
        return {
            'daily': daily_stats.to_dict('records'),
            'totals': totals.to_dict('records')[0] if len(totals) > 0 else {}
        }
    
    def get_click_funnel(self, days: int = 30) -> Dict[str, Any]:
        """Get the click-to-application funnel."""
        query = '''
            SELECT 
                COUNT(*) as total_sent,
                SUM(CASE WHEN clicked_at IS NOT NULL THEN 1 ELSE 0 END) as clicked,
                SUM(applied) as applied
            FROM user_opportunities
            WHERE sent_at >= datetime('now', ?)
        '''
        df = self._get_dataframe(query, (f'-{days} days',))
        
        if len(df) == 0 or df['total_sent'].iloc[0] == 0:
            return {'sent': 0, 'clicked': 0, 'applied': 0, 'click_rate': 0, 'apply_rate': 0}
        
        total = df['total_sent'].iloc[0]
        clicked = df['clicked'].iloc[0]
        applied = df['applied'].iloc[0]
        
        return {
            'sent': int(total),
            'clicked': int(clicked),
            'applied': int(applied),
            'click_rate': round(clicked / total * 100, 2) if total > 0 else 0,
            'apply_rate': round(applied / clicked * 100, 2) if clicked > 0 else 0,
            'overall_conversion': round(applied / total * 100, 2) if total > 0 else 0
        }
    
    def get_time_to_action(self) -> Dict[str, Any]:
        """Analyze time between receiving and clicking/applying."""
        query = '''
            SELECT 
                AVG(
                    CASE WHEN clicked_at IS NOT NULL 
                    THEN (julianday(clicked_at) - julianday(sent_at)) * 24 
                    END
                ) as avg_hours_to_click,
                MIN(
                    CASE WHEN clicked_at IS NOT NULL 
                    THEN (julianday(clicked_at) - julianday(sent_at)) * 24 
                    END
                ) as min_hours_to_click,
                MAX(
                    CASE WHEN clicked_at IS NOT NULL 
                    THEN (julianday(clicked_at) - julianday(sent_at)) * 24 
                    END
                ) as max_hours_to_click
            FROM user_opportunities
            WHERE clicked_at IS NOT NULL
        '''
        df = self._get_dataframe(query)
        
        if len(df) == 0:
            return {}
        
        return {
            'avg_hours_to_click': round(df['avg_hours_to_click'].iloc[0] or 0, 2),
            'min_hours_to_click': round(df['min_hours_to_click'].iloc[0] or 0, 2),
            'max_hours_to_click': round(df['max_hours_to_click'].iloc[0] or 0, 2)
        }
    
    # ============================================
    # SCRAPER ANALYTICS
    # ============================================
    
    def get_scraper_performance(self, days: int = 30) -> pd.DataFrame:
        """Analyze scraper run performance."""
        query = '''
            SELECT 
                DATE(started_at) as date,
                COUNT(*) as runs,
                SUM(sites_scraped) as total_sites,
                SUM(opportunities_found) as total_found,
                SUM(new_opportunities) as total_new,
                AVG(
                    (julianday(completed_at) - julianday(started_at)) * 24 * 60
                ) as avg_duration_minutes,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as successful,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
            FROM scraper_runs
            WHERE started_at >= datetime('now', ?)
            GROUP BY DATE(started_at)
            ORDER BY date
        '''
        return self._get_dataframe(query, (f'-{days} days',))
    
    # ============================================
    # REPORTING
    # ============================================
    
    def generate_weekly_report(self) -> Dict[str, Any]:
        """Generate a comprehensive weekly report."""
        return {
            'period': {
                'start': (datetime.now() - timedelta(days=7)).isoformat(),
                'end': datetime.now().isoformat()
            },
            'user_growth': self.get_user_growth(7).to_dict('records'),
            'user_demographics': self.get_user_demographics(),
            'opportunity_trends': self.get_opportunity_trends(7).to_dict('records'),
            'source_performance': self.get_source_performance().to_dict('records'),
            'email_performance': self.get_email_performance(7),
            'click_funnel': self.get_click_funnel(7),
            'top_opportunities': self.get_top_opportunities(10).to_dict('records'),
            'scraper_performance': self.get_scraper_performance(7).to_dict('records'),
            'generated_at': datetime.now().isoformat()
        }
    
    def generate_monthly_report(self) -> Dict[str, Any]:
        """Generate a comprehensive monthly report."""
        return {
            'period': {
                'start': (datetime.now() - timedelta(days=30)).isoformat(),
                'end': datetime.now().isoformat()
            },
            'user_growth': self.get_user_growth(30).to_dict('records'),
            'user_demographics': self.get_user_demographics(),
            'user_retention': self.get_user_retention().to_dict('records'),
            'opportunity_trends': self.get_opportunity_trends(30).to_dict('records'),
            'source_performance': self.get_source_performance().to_dict('records'),
            'category_analysis': self.get_category_analysis().to_dict('records'),
            'email_performance': self.get_email_performance(30),
            'click_funnel': self.get_click_funnel(30),
            'time_to_action': self.get_time_to_action(),
            'top_opportunities': self.get_top_opportunities(20).to_dict('records'),
            'scraper_performance': self.get_scraper_performance(30).to_dict('records'),
            'generated_at': datetime.now().isoformat()
        }
    
    def export_report_to_json(self, report: Dict[str, Any], filepath: str):
        """Export a report to JSON file."""
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"[OK] Report exported to {filepath}")


# ============================================
# TEXT ANALYTICS
# ============================================

class TextAnalyzer:
    """Analyze opportunity text data."""
    
    @staticmethod
    def extract_keywords(texts: List[str], top_n: int = 20) -> List[Tuple[str, int]]:
        """Extract most common keywords from texts."""
        # Common stop words to filter out
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
            'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
            'this', 'that', 'these', 'those', 'it', 'its', 'they', 'them',
            'we', 'us', 'our', 'you', 'your', 'he', 'she', 'him', 'her', 'his'
        }
        
        all_words = []
        for text in texts:
            if text:
                # Extract words, convert to lowercase
                words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
                # Filter stop words
                words = [w for w in words if w not in stop_words]
                all_words.extend(words)
        
        return Counter(all_words).most_common(top_n)
    
    @staticmethod
    def categorize_opportunity(title: str, description: str = "") -> str:
        """Auto-categorize an opportunity based on text."""
        text = f"{title} {description}".lower()
        
        categories = {
            'job': ['job', 'employment', 'work', 'career', 'position', 'hire', 'hiring'],
            'education': ['education', 'school', 'university', 'college', 'course', 'class', 'learn'],
            'scholarship': ['scholarship', 'grant', 'funding', 'financial aid', 'fellowship'],
            'training': ['training', 'workshop', 'bootcamp', 'certification', 'program'],
            'internship': ['internship', 'intern', 'apprentice', 'apprenticeship'],
            'mentorship': ['mentor', 'mentorship', 'coaching', 'guidance'],
            'housing': ['housing', 'apartment', 'shelter', 'accommodation', 'rent'],
            'legal': ['legal', 'asylum', 'immigration', 'visa', 'lawyer', 'attorney'],
            'healthcare': ['health', 'medical', 'doctor', 'clinic', 'insurance'],
            'language': ['language', 'english', 'esl', 'translation', 'interpretation']
        }
        
        for category, keywords in categories.items():
            if any(kw in text for kw in keywords):
                return category
        
        return 'general'
    
    @staticmethod
    def extract_location(text: str) -> Optional[str]:
        """Try to extract location from text."""
        # Common US states
        states = [
            'alabama', 'alaska', 'arizona', 'arkansas', 'california', 'colorado',
            'connecticut', 'delaware', 'florida', 'georgia', 'hawaii', 'idaho',
            'illinois', 'indiana', 'iowa', 'kansas', 'kentucky', 'louisiana',
            'maine', 'maryland', 'massachusetts', 'michigan', 'minnesota',
            'mississippi', 'missouri', 'montana', 'nebraska', 'nevada',
            'new hampshire', 'new jersey', 'new mexico', 'new york',
            'north carolina', 'north dakota', 'ohio', 'oklahoma', 'oregon',
            'pennsylvania', 'rhode island', 'south carolina', 'south dakota',
            'tennessee', 'texas', 'utah', 'vermont', 'virginia', 'washington',
            'west virginia', 'wisconsin', 'wyoming'
        ]
        
        # Major cities
        cities = [
            'new york', 'los angeles', 'chicago', 'houston', 'phoenix',
            'philadelphia', 'san antonio', 'san diego', 'dallas', 'san jose',
            'austin', 'jacksonville', 'fort worth', 'columbus', 'charlotte',
            'san francisco', 'indianapolis', 'seattle', 'denver', 'boston'
        ]
        
        text_lower = text.lower()
        
        for city in cities:
            if city in text_lower:
                return city.title()
        
        for state in states:
            if state in text_lower:
                return state.title()
        
        if 'remote' in text_lower or 'virtual' in text_lower or 'online' in text_lower:
            return 'Remote'
        
        if 'nationwide' in text_lower or 'national' in text_lower:
            return 'Nationwide'
        
        return None


# Utility function for quick stats
def get_quick_stats() -> Dict[str, Any]:
    """Get quick overview statistics."""
    analytics = OpportunityAnalytics()
    
    return {
        'dashboard': get_dashboard_stats(),
        'funnel': analytics.get_click_funnel(30),
        'top_sources': analytics.get_source_performance().head(5).to_dict('records')
    }


if __name__ == "__main__":
    # Test analytics
    analytics = OpportunityAnalytics()
    
    print("=== Quick Stats ===")
    print(json.dumps(get_quick_stats(), indent=2, default=str))
    
    print("\n=== Generating Weekly Report ===")
    report = analytics.generate_weekly_report()
    analytics.export_report_to_json(report, 'weekly_report.json')
