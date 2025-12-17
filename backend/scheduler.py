"""
Scheduler Module for Opportunity Connect
Handles automated scheduled tasks: scraping, email notifications, cleanup.
"""
import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional, Any
from functools import wraps
import json
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('scheduler')

# Try to import APScheduler
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    from apscheduler.triggers.interval import IntervalTrigger
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    logger.warning("APScheduler not installed. Using basic scheduler.")


# ============================================
# JOB REGISTRY
# ============================================

class JobRegistry:
    """Registry for scheduled jobs with metadata."""
    
    def __init__(self):
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.execution_history: List[Dict[str, Any]] = []
    
    def register(
        self,
        job_id: str,
        func: Callable,
        schedule: str,
        description: str = ""
    ):
        """Register a job."""
        self.jobs[job_id] = {
            "function": func,
            "schedule": schedule,
            "description": description,
            "registered_at": datetime.now().isoformat(),
            "last_run": None,
            "last_status": None,
            "run_count": 0,
            "error_count": 0
        }
        logger.info(f"Registered job: {job_id} ({schedule})")
    
    def update_status(
        self,
        job_id: str,
        status: str,
        duration: float = 0,
        error: str = None
    ):
        """Update job execution status."""
        if job_id in self.jobs:
            self.jobs[job_id]["last_run"] = datetime.now().isoformat()
            self.jobs[job_id]["last_status"] = status
            self.jobs[job_id]["run_count"] += 1
            
            if status == "error":
                self.jobs[job_id]["error_count"] += 1
            
            # Add to history
            self.execution_history.append({
                "job_id": job_id,
                "status": status,
                "duration": duration,
                "error": error,
                "timestamp": datetime.now().isoformat()
            })
            
            # Keep only last 1000 entries
            if len(self.execution_history) > 1000:
                self.execution_history = self.execution_history[-1000:]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get job statistics."""
        return {
            "total_jobs": len(self.jobs),
            "jobs": {
                job_id: {
                    "schedule": info["schedule"],
                    "last_run": info["last_run"],
                    "last_status": info["last_status"],
                    "run_count": info["run_count"],
                    "error_count": info["error_count"]
                }
                for job_id, info in self.jobs.items()
            },
            "recent_executions": self.execution_history[-20:]
        }


# Global registry
job_registry = JobRegistry()


# ============================================
# JOB DECORATORS
# ============================================

def job(job_id: str, schedule: str, description: str = ""):
    """Decorator to register a function as a scheduled job."""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                logger.info(f"Starting job: {job_id}")
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                job_registry.update_status(job_id, "success", duration)
                logger.info(f"Job {job_id} completed in {duration:.2f}s")
                return result
            except Exception as e:
                duration = time.time() - start_time
                job_registry.update_status(job_id, "error", duration, str(e))
                logger.error(f"Job {job_id} failed: {e}")
                raise
        
        job_registry.register(job_id, wrapper, schedule, description)
        return wrapper
    return decorator


def retry(max_attempts: int = 3, delay: float = 1.0):
    """Decorator to retry failed jobs."""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    logger.warning(f"Attempt {attempt + 1}/{max_attempts} failed: {e}")
                    if attempt < max_attempts - 1:
                        time.sleep(delay * (attempt + 1))
            raise last_error
        return wrapper
    return decorator


# ============================================
# SCHEDULED JOBS
# ============================================

@job("scrape_opportunities", "0 */6 * * *", "Scrape opportunities every 6 hours")
@retry(max_attempts=3)
def scrape_opportunities_job():
    """Scrape all configured websites for opportunities."""
    from personalized_scraper import WEBSITES, scrape_website
    from db import save_opportunity, start_scraper_run, complete_scraper_run
    
    run_id = start_scraper_run()
    
    total_found = 0
    new_saved = 0
    sites_scraped = 0
    
    for site in WEBSITES:
        try:
            results = scrape_website(site)
            sites_scraped += 1
            
            for title, url in results:
                total_found += 1
                opp = {
                    "title": title,
                    "url": url,
                    "source": site,
                    "category": "general"
                }
                if save_opportunity(opp):
                    new_saved += 1
                    
        except Exception as e:
            logger.error(f"Error scraping {site}: {e}")
    
    complete_scraper_run(
        run_id,
        sites_scraped=sites_scraped,
        opportunities_found=total_found,
        new_opportunities=new_saved,
        status="completed"
    )
    
    return {
        "sites_scraped": sites_scraped,
        "opportunities_found": total_found,
        "new_saved": new_saved
    }


@job("send_daily_emails", "0 9 * * *", "Send daily opportunity emails at 9 AM")
@retry(max_attempts=2)
def send_daily_emails_job():
    """Send opportunity emails to daily subscribers."""
    from db import get_users_by_frequency, get_opportunities_for_user
    from personalized_scraper import format_email, send_email
    
    users = get_users_by_frequency("daily")
    sent_count = 0
    
    for user in users:
        opportunities = get_opportunities_for_user(user["id"], limit=10)
        
        if opportunities:
            # Format and send email
            categorized = {"New Opportunities": [(o["title"], o["url"]) for o in opportunities]}
            body = format_email(user["first_name"], categorized)
            
            try:
                send_email(
                    user["email"],
                    f"Your Daily Refugee Opportunities ({len(opportunities)} new)",
                    body
                )
                sent_count += 1
            except Exception as e:
                logger.error(f"Failed to send email to {user['email']}: {e}")
    
    return {"emails_sent": sent_count, "users_processed": len(users)}


@job("send_weekly_emails", "0 9 * * 1", "Send weekly opportunity emails on Monday")
@retry(max_attempts=2)
def send_weekly_emails_job():
    """Send opportunity emails to weekly subscribers."""
    from db import get_users_by_frequency, get_opportunities_for_user
    from personalized_scraper import format_email, send_email
    
    users = get_users_by_frequency("weekly")
    sent_count = 0
    
    for user in users:
        opportunities = get_opportunities_for_user(user["id"], limit=20)
        
        if opportunities:
            categorized = {"This Week's Opportunities": [(o["title"], o["url"]) for o in opportunities]}
            body = format_email(user["first_name"], categorized)
            
            try:
                send_email(
                    user["email"],
                    f"Your Weekly Refugee Opportunities ({len(opportunities)} new)",
                    body
                )
                sent_count += 1
            except Exception as e:
                logger.error(f"Failed to send email to {user['email']}: {e}")
    
    return {"emails_sent": sent_count, "users_processed": len(users)}


@job("cleanup_old_data", "0 2 * * 0", "Clean up old data every Sunday at 2 AM")
def cleanup_job():
    """Clean up old opportunities and analytics data."""
    from db import cleanup_old_data, get_database_stats
    
    result = cleanup_old_data(days=90)
    stats = get_database_stats()
    
    logger.info(f"Cleanup complete: {result}")
    logger.info(f"Database stats: {stats}")
    
    return {**result, "db_stats": stats}


@job("generate_reports", "0 1 * * 1", "Generate weekly reports every Monday at 1 AM")
def generate_reports_job():
    """Generate weekly analytics reports."""
    from analytics import OpportunityAnalytics
    
    analytics = OpportunityAnalytics()
    report = analytics.generate_weekly_report()
    
    # Save report
    reports_dir = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    filename = f"weekly_report_{datetime.now().strftime('%Y%m%d')}.json"
    filepath = os.path.join(reports_dir, filename)
    
    analytics.export_report_to_json(report, filepath)
    
    return {"report_path": filepath}


@job("health_check", "*/15 * * * *", "System health check every 15 minutes")
def health_check_job():
    """Check system health and log status."""
    from db import get_database_stats, get_connection
    
    status = {
        "timestamp": datetime.now().isoformat(),
        "database": "ok",
        "disk_space": "ok"
    }
    
    # Check database
    try:
        conn = get_connection()
        conn.execute("SELECT 1")
        conn.close()
    except Exception as e:
        status["database"] = f"error: {e}"
    
    # Check disk space
    try:
        import shutil
        total, used, free = shutil.disk_usage("/")
        free_percent = (free / total) * 100
        if free_percent < 10:
            status["disk_space"] = f"warning: {free_percent:.1f}% free"
    except Exception:
        pass
    
    return status


# ============================================
# BASIC SCHEDULER (Fallback)
# ============================================

class BasicScheduler:
    """Simple scheduler when APScheduler is not available."""
    
    def __init__(self):
        self.running = False
        self.thread = None
        self.jobs: Dict[str, Dict[str, Any]] = {}
    
    def add_job(
        self,
        func: Callable,
        job_id: str,
        hours: int = 0,
        minutes: int = 0
    ):
        """Add a job to run at interval."""
        interval_seconds = hours * 3600 + minutes * 60
        self.jobs[job_id] = {
            "func": func,
            "interval": interval_seconds,
            "last_run": 0
        }
    
    def _run_loop(self):
        """Main scheduler loop."""
        while self.running:
            current_time = time.time()
            
            for job_id, job in self.jobs.items():
                if current_time - job["last_run"] >= job["interval"]:
                    try:
                        job["func"]()
                        job["last_run"] = current_time
                    except Exception as e:
                        logger.error(f"Job {job_id} failed: {e}")
            
            time.sleep(60)  # Check every minute
    
    def start(self):
        """Start the scheduler."""
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("Basic scheduler started")
    
    def stop(self):
        """Stop the scheduler."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Basic scheduler stopped")


# ============================================
# ADVANCED SCHEDULER (APScheduler)
# ============================================

class AdvancedScheduler:
    """Advanced scheduler using APScheduler."""
    
    def __init__(self):
        if not APSCHEDULER_AVAILABLE:
            raise ImportError("APScheduler is required for AdvancedScheduler")
        
        self.scheduler = BackgroundScheduler()
    
    def add_job(
        self,
        func: Callable,
        job_id: str,
        trigger: str = "interval",
        **trigger_args
    ):
        """Add a job with flexible trigger."""
        if trigger == "cron":
            trigger_obj = CronTrigger(**trigger_args)
        else:
            trigger_obj = IntervalTrigger(**trigger_args)
        
        self.scheduler.add_job(
            func,
            trigger_obj,
            id=job_id,
            replace_existing=True
        )
    
    def start(self):
        """Start the scheduler."""
        self.scheduler.start()
        logger.info("Advanced scheduler started")
    
    def stop(self):
        """Stop the scheduler."""
        self.scheduler.shutdown()
        logger.info("Advanced scheduler stopped")
    
    def get_jobs(self):
        """Get all scheduled jobs."""
        return self.scheduler.get_jobs()


# ============================================
# SCHEDULER MANAGER
# ============================================

class SchedulerManager:
    """Manages the scheduler lifecycle and job configuration."""
    
    def __init__(self, use_advanced: bool = True):
        """Initialize scheduler manager."""
        if use_advanced and APSCHEDULER_AVAILABLE:
            self.scheduler = AdvancedScheduler()
            self.is_advanced = True
        else:
            self.scheduler = BasicScheduler()
            self.is_advanced = False
        
        self._configure_jobs()
    
    def _configure_jobs(self):
        """Configure all scheduled jobs."""
        if self.is_advanced:
            # APScheduler configuration
            self.scheduler.add_job(
                scrape_opportunities_job,
                "scrape_opportunities",
                trigger="interval",
                hours=6
            )
            self.scheduler.add_job(
                send_daily_emails_job,
                "send_daily_emails",
                trigger="cron",
                hour=9
            )
            self.scheduler.add_job(
                send_weekly_emails_job,
                "send_weekly_emails",
                trigger="cron",
                day_of_week="mon",
                hour=9
            )
            self.scheduler.add_job(
                cleanup_job,
                "cleanup_old_data",
                trigger="cron",
                day_of_week="sun",
                hour=2
            )
            self.scheduler.add_job(
                generate_reports_job,
                "generate_reports",
                trigger="cron",
                day_of_week="mon",
                hour=1
            )
            self.scheduler.add_job(
                health_check_job,
                "health_check",
                trigger="interval",
                minutes=15
            )
        else:
            # Basic scheduler configuration
            self.scheduler.add_job(
                scrape_opportunities_job,
                "scrape_opportunities",
                hours=6
            )
            self.scheduler.add_job(
                health_check_job,
                "health_check",
                minutes=15
            )
    
    def start(self):
        """Start the scheduler."""
        self.scheduler.start()
    
    def stop(self):
        """Stop the scheduler."""
        self.scheduler.stop()
    
    def run_job_now(self, job_id: str):
        """Run a specific job immediately."""
        if job_id in job_registry.jobs:
            return job_registry.jobs[job_id]["function"]()
        raise ValueError(f"Job not found: {job_id}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status."""
        return {
            "is_advanced": self.is_advanced,
            "jobs": job_registry.get_stats()
        }


# ============================================
# CLI INTERFACE
# ============================================

def main():
    """CLI interface for scheduler."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Opportunity Connect Scheduler")
    subparsers = parser.add_subparsers(dest="command")
    
    # Start command
    start_parser = subparsers.add_parser("start", help="Start the scheduler")
    start_parser.add_argument("--foreground", "-f", action="store_true")
    
    # Run command
    run_parser = subparsers.add_parser("run", help="Run a specific job now")
    run_parser.add_argument("job_id", help="Job ID to run")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Get scheduler status")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List all jobs")
    
    args = parser.parse_args()
    
    if args.command == "start":
        manager = SchedulerManager()
        manager.start()
        
        if args.foreground:
            print("Scheduler running. Press Ctrl+C to stop.")
            try:
                while True:
                    time.sleep(60)
            except KeyboardInterrupt:
                manager.stop()
        else:
            print("Scheduler started in background")
    
    elif args.command == "run":
        manager = SchedulerManager()
        result = manager.run_job_now(args.job_id)
        print(json.dumps(result, indent=2, default=str))
    
    elif args.command == "status":
        print(json.dumps(job_registry.get_stats(), indent=2, default=str))
    
    elif args.command == "list":
        for job_id, info in job_registry.jobs.items():
            print(f"{job_id}: {info['description']} ({info['schedule']})")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
