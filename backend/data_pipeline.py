"""
Data Pipeline Module for Opportunity Connect
Handles ETL operations, data validation, and batch processing.
"""
import csv
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Generator
import re

from db import (
    get_connection, save_opportunity, save_opportunities_batch,
    get_opportunities, save_user, get_active_users,
    start_scraper_run, complete_scraper_run, log_event
)


# ============================================
# DATA VALIDATION
# ============================================

class DataValidator:
    """Validates and cleans opportunity data."""
    
    # Required fields for opportunities
    REQUIRED_FIELDS = ['title', 'url', 'source']
    
    # URL pattern
    URL_PATTERN = re.compile(
        r'^https?://'
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
        r'localhost|'
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
        r'(?::\d+)?'
        r'(?:/?|[/?]\S+)$', re.IGNORECASE
    )
    
    # Email pattern
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    
    @classmethod
    def validate_opportunity(cls, data: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        Validate opportunity data.
        Returns (is_valid, list_of_errors).
        """
        errors = []
        
        # Check required fields
        for field in cls.REQUIRED_FIELDS:
            if not data.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate URL
        url = data.get('url', '')
        if url and not cls.URL_PATTERN.match(url):
            errors.append(f"Invalid URL format: {url}")
        
        # Validate title length
        title = data.get('title', '')
        if len(title) > 500:
            errors.append("Title too long (max 500 characters)")
        if len(title) < 3:
            errors.append("Title too short (min 3 characters)")
        
        # Check for suspicious content
        suspicious_patterns = ['<script', 'javascript:', 'onclick=']
        for pattern in suspicious_patterns:
            if pattern in str(data).lower():
                errors.append(f"Suspicious content detected: {pattern}")
        
        return len(errors) == 0, errors
    
    @classmethod
    def validate_user(cls, data: Dict[str, Any]) -> tuple[bool, List[str]]:
        """Validate user data."""
        errors = []
        
        required = ['first_name', 'last_name', 'email', 'country', 'preferences', 'frequency']
        for field in required:
            if not data.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate email
        email = data.get('email', '')
        if email and not cls.EMAIL_PATTERN.match(email):
            errors.append(f"Invalid email format: {email}")
        
        # Validate frequency
        valid_frequencies = ['daily', 'weekly', 'monthly']
        frequency = data.get('frequency', '').lower()
        if frequency and frequency not in valid_frequencies:
            errors.append(f"Invalid frequency. Must be one of: {', '.join(valid_frequencies)}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Decode common HTML entities
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        text = text.replace('&nbsp;', ' ')
        
        return text.strip()
    
    @classmethod
    def clean_opportunity(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Clean opportunity data."""
        cleaned = {}
        
        cleaned['title'] = cls.clean_text(data.get('title', ''))
        cleaned['url'] = data.get('url', '').strip()
        cleaned['source'] = data.get('source', '').strip()
        cleaned['category'] = data.get('category', 'general').lower().strip()
        cleaned['description'] = cls.clean_text(data.get('description', ''))
        cleaned['location'] = cls.clean_text(data.get('location', ''))
        cleaned['deadline'] = data.get('deadline', '')
        
        return cleaned


# ============================================
# DATA TRANSFORMERS
# ============================================

class DataTransformer:
    """Transforms data between formats."""
    
    @staticmethod
    def opportunity_to_email_format(opportunity: Dict[str, Any]) -> str:
        """Format opportunity for email."""
        lines = [
            f"* {opportunity.get('title', 'Untitled')}",
            f"   Link: {opportunity.get('url', '')}",
        ]
        
        if opportunity.get('category'):
            lines.append(f"   Category: Category: {opportunity['category'].title()}")
        
        if opportunity.get('location'):
            lines.append(f"   Location: Location: {opportunity['location']}")
        
        if opportunity.get('deadline'):
            lines.append(f"   Deadline: Deadline: {opportunity['deadline']}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def opportunities_to_csv(opportunities: List[Dict[str, Any]], filepath: str):
        """Export opportunities to CSV."""
        if not opportunities:
            print("No opportunities to export")
            return
        
        fieldnames = ['id', 'title', 'url', 'source', 'category', 'description', 'location', 'deadline', 'scraped_at']
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(opportunities)
        
        print(f"[OK] Exported {len(opportunities)} opportunities to {filepath}")
    
    @staticmethod
    def opportunities_from_csv(filepath: str) -> List[Dict[str, Any]]:
        """Import opportunities from CSV."""
        opportunities = []
        
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                opportunities.append(dict(row))
        
        print(f"[OK] Imported {len(opportunities)} opportunities from {filepath}")
        return opportunities
    
    @staticmethod
    def opportunities_to_json(opportunities: List[Dict[str, Any]], filepath: str):
        """Export opportunities to JSON."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(opportunities, f, indent=2, default=str)
        
        print(f"[OK] Exported {len(opportunities)} opportunities to {filepath}")
    
    @staticmethod
    def opportunities_from_json(filepath: str) -> List[Dict[str, Any]]:
        """Import opportunities from JSON."""
        with open(filepath, 'r', encoding='utf-8') as f:
            opportunities = json.load(f)
        
        print(f"[OK] Imported {len(opportunities)} opportunities from {filepath}")
        return opportunities
    
    @staticmethod
    def users_to_csv(users: List[Dict[str, Any]], filepath: str):
        """Export users to CSV."""
        if not users:
            print("No users to export")
            return
        
        fieldnames = ['id', 'first_name', 'last_name', 'email', 'country', 'preferences', 'frequency', 'created_at']
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(users)
        
        print(f"[OK] Exported {len(users)} users to {filepath}")


# ============================================
# BATCH PROCESSING
# ============================================

class BatchProcessor:
    """Handles batch data operations."""
    
    def __init__(self, batch_size: int = 100):
        self.batch_size = batch_size
        self.stats = {
            'processed': 0,
            'valid': 0,
            'invalid': 0,
            'saved': 0,
            'skipped': 0,
            'errors': []
        }
    
    def reset_stats(self):
        """Reset processing statistics."""
        self.stats = {
            'processed': 0,
            'valid': 0,
            'invalid': 0,
            'saved': 0,
            'skipped': 0,
            'errors': []
        }
    
    def process_opportunities(self, opportunities: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Process and save a batch of opportunities.
        Returns statistics.
        """
        self.reset_stats()
        
        for opp in opportunities:
            self.stats['processed'] += 1
            
            # Clean the data
            cleaned = DataValidator.clean_opportunity(opp)
            
            # Validate
            is_valid, errors = DataValidator.validate_opportunity(cleaned)
            
            if not is_valid:
                self.stats['invalid'] += 1
                self.stats['errors'].extend(errors)
                continue
            
            self.stats['valid'] += 1
            
            # Save to database
            result = save_opportunity(cleaned)
            if result:
                self.stats['saved'] += 1
            else:
                self.stats['skipped'] += 1  # Duplicate
        
        return self.stats
    
    def process_opportunities_streaming(
        self,
        opportunity_generator: Generator[Dict[str, Any], None, None]
    ) -> Dict[str, int]:
        """
        Process opportunities from a generator (memory efficient).
        """
        self.reset_stats()
        batch = []
        
        for opp in opportunity_generator:
            batch.append(opp)
            
            if len(batch) >= self.batch_size:
                batch_stats = self.process_opportunities(batch)
                self.stats['processed'] += batch_stats['processed']
                self.stats['valid'] += batch_stats['valid']
                self.stats['invalid'] += batch_stats['invalid']
                self.stats['saved'] += batch_stats['saved']
                self.stats['skipped'] += batch_stats['skipped']
                batch = []
        
        # Process remaining
        if batch:
            batch_stats = self.process_opportunities(batch)
            self.stats['processed'] += batch_stats['processed']
            self.stats['valid'] += batch_stats['valid']
            self.stats['invalid'] += batch_stats['invalid']
            self.stats['saved'] += batch_stats['saved']
            self.stats['skipped'] += batch_stats['skipped']
        
        return self.stats


# ============================================
# ETL PIPELINE
# ============================================

class ETLPipeline:
    """Complete ETL pipeline for opportunity data."""
    
    def __init__(self):
        self.validator = DataValidator()
        self.transformer = DataTransformer()
        self.processor = BatchProcessor()
    
    def extract_from_csv(self, filepath: str) -> List[Dict[str, Any]]:
        """Extract data from CSV file."""
        return self.transformer.opportunities_from_csv(filepath)
    
    def extract_from_json(self, filepath: str) -> List[Dict[str, Any]]:
        """Extract data from JSON file."""
        return self.transformer.opportunities_from_json(filepath)
    
    def transform(self, opportunities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Transform and validate opportunities."""
        transformed = []
        
        for opp in opportunities:
            cleaned = self.validator.clean_opportunity(opp)
            is_valid, _ = self.validator.validate_opportunity(cleaned)
            
            if is_valid:
                transformed.append(cleaned)
        
        return transformed
    
    def load(self, opportunities: List[Dict[str, Any]]) -> Dict[str, int]:
        """Load opportunities into database."""
        return self.processor.process_opportunities(opportunities)
    
    def run(self, source_file: str, source_type: str = 'csv') -> Dict[str, Any]:
        """
        Run complete ETL pipeline.
        
        Args:
            source_file: Path to source file
            source_type: 'csv' or 'json'
        
        Returns:
            Pipeline statistics
        """
        run_id = start_scraper_run()
        
        try:
            print(f"Starting ETL pipeline for {source_file}")
            
            # Extract
            print("[EXTRACT] Extracting data...")
            if source_type == 'json':
                raw_data = self.extract_from_json(source_file)
            else:
                raw_data = self.extract_from_csv(source_file)
            
            extracted_count = len(raw_data)
            print(f"   Extracted {extracted_count} records")
            
            # Transform
            print("[TRANSFORM] Transforming data...")
            transformed = self.transform(raw_data)
            transformed_count = len(transformed)
            print(f"   Valid records: {transformed_count}/{extracted_count}")
            
            # Load
            print("[LOAD] Loading to database...")
            load_stats = self.load(transformed)
            print(f"   Saved: {load_stats['saved']}, Skipped: {load_stats['skipped']}")
            
            # Complete run
            complete_scraper_run(
                run_id,
                sites_scraped=1,
                opportunities_found=extracted_count,
                new_opportunities=load_stats['saved'],
                status='completed'
            )
            
            result = {
                'run_id': run_id,
                'extracted': extracted_count,
                'transformed': transformed_count,
                'saved': load_stats['saved'],
                'skipped': load_stats['skipped'],
                'status': 'completed'
            }
            
            print(f"[OK] ETL pipeline completed successfully")
            return result
            
        except Exception as e:
            complete_scraper_run(run_id, 0, 0, 0, status='failed', error=str(e))
            print(f"[ERROR] ETL pipeline failed: {e}")
            return {'run_id': run_id, 'status': 'failed', 'error': str(e)}


# ============================================
# SCHEDULED JOBS
# ============================================

class ScheduledJobs:
    """Manages scheduled data processing jobs."""
    
    @staticmethod
    def daily_cleanup():
        """Run daily data cleanup tasks."""
        from db import cleanup_old_data, get_database_stats
        
        print("[CLEANUP] Running daily cleanup...")
        
        # Cleanup old data (90 days)
        cleanup_result = cleanup_old_data(90)
        print(f"   Deactivated {cleanup_result['deactivated_opportunities']} old opportunities")
        print(f"   Deleted {cleanup_result['deleted_analytics_events']} old analytics events")
        
        # Log database stats
        stats = get_database_stats()
        print(f"   Database size: {stats.get('db_size_mb', 0)} MB")
        
        log_event('daily_cleanup', metadata=cleanup_result)
        return cleanup_result
    
    @staticmethod
    def export_daily_report(output_dir: str = '.'):
        """Export daily analytics report."""
        from analytics import OpportunityAnalytics
        
        analytics = OpportunityAnalytics()
        report = analytics.generate_weekly_report()
        
        filename = f"daily_report_{datetime.now().strftime('%Y%m%d')}.json"
        filepath = os.path.join(output_dir, filename)
        
        analytics.export_report_to_json(report, filepath)
        return filepath
    
    @staticmethod
    def backup_database(backup_dir: str = '.'):
        """Create database backup."""
        import shutil
        from db import DB_PATH
        
        if not os.path.exists(DB_PATH):
            print("[ERROR] Database file not found")
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"opportunity_connect_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        shutil.copy2(DB_PATH, backup_path)
        print(f"[OK] Database backed up to {backup_path}")
        
        return backup_path


# ============================================
# CLI INTERFACE
# ============================================

def main():
    """Command-line interface for data pipeline."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Opportunity Connect Data Pipeline')
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # ETL command
    etl_parser = subparsers.add_parser('etl', help='Run ETL pipeline')
    etl_parser.add_argument('file', help='Source file path')
    etl_parser.add_argument('--type', choices=['csv', 'json'], default='csv', help='File type')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export data')
    export_parser.add_argument('output', help='Output file path')
    export_parser.add_argument('--format', choices=['csv', 'json'], default='csv', help='Output format')
    
    # Cleanup command
    cleanup_parser = subparsers.add_parser('cleanup', help='Run cleanup tasks')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Backup database')
    backup_parser.add_argument('--dir', default='.', help='Backup directory')
    
    args = parser.parse_args()
    
    if args.command == 'etl':
        pipeline = ETLPipeline()
        result = pipeline.run(args.file, args.type)
        print(json.dumps(result, indent=2))
    
    elif args.command == 'export':
        opportunities = get_opportunities(limit=10000)
        if args.format == 'json':
            DataTransformer.opportunities_to_json(opportunities, args.output)
        else:
            DataTransformer.opportunities_to_csv(opportunities, args.output)
    
    elif args.command == 'cleanup':
        ScheduledJobs.daily_cleanup()
    
    elif args.command == 'backup':
        ScheduledJobs.backup_database(args.dir)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
