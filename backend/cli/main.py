#!/usr/bin/env python3
"""
Command Line Interface for Opportunity Connect
Provides administrative tools and utilities.
"""
import argparse
import sys
import os
import json
import csv
from datetime import datetime, timedelta
from typing import Optional
import getpass

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class CLI:
    """Main CLI application."""
    
    def __init__(self):
        self.parser = self._create_parser()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """Create argument parser with all commands."""
        parser = argparse.ArgumentParser(
            prog="opportunity-cli",
            description="Opportunity Connect Command Line Interface",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  opportunity-cli user list --active
  opportunity-cli user create --email user@example.com --name "John Doe"
  opportunity-cli opportunity search --query "software engineer"
  opportunity-cli scraper run --source all
  opportunity-cli analytics dashboard
  opportunity-cli db migrate
  opportunity-cli email send-digest --frequency daily
            """
        )
        
        parser.add_argument(
            "--verbose", "-v",
            action="store_true",
            help="Enable verbose output"
        )
        
        parser.add_argument(
            "--config", "-c",
            type=str,
            default=".env",
            help="Configuration file path"
        )
        
        subparsers = parser.add_subparsers(dest="command", help="Available commands")
        
        # User commands
        self._add_user_commands(subparsers)
        
        # Opportunity commands
        self._add_opportunity_commands(subparsers)
        
        # Scraper commands
        self._add_scraper_commands(subparsers)
        
        # Analytics commands
        self._add_analytics_commands(subparsers)
        
        # Database commands
        self._add_db_commands(subparsers)
        
        # Email commands
        self._add_email_commands(subparsers)
        
        # System commands
        self._add_system_commands(subparsers)
        
        return parser
    
    def _add_user_commands(self, subparsers):
        """Add user management commands."""
        user_parser = subparsers.add_parser("user", help="User management commands")
        user_subparsers = user_parser.add_subparsers(dest="user_command")
        
        # List users
        list_parser = user_subparsers.add_parser("list", help="List users")
        list_parser.add_argument("--active", action="store_true", help="Only active users")
        list_parser.add_argument("--country", type=str, help="Filter by country")
        list_parser.add_argument("--limit", type=int, default=50, help="Max results")
        list_parser.add_argument("--format", choices=["table", "json", "csv"], default="table")
        
        # Create user
        create_parser = user_subparsers.add_parser("create", help="Create a new user")
        create_parser.add_argument("--email", required=True, help="User email")
        create_parser.add_argument("--name", required=True, help="Full name")
        create_parser.add_argument("--country", required=True, help="Country")
        create_parser.add_argument("--password", help="Password (will prompt if not provided)")
        
        # Get user
        get_parser = user_subparsers.add_parser("get", help="Get user details")
        get_parser.add_argument("identifier", help="User ID or email")
        
        # Update user
        update_parser = user_subparsers.add_parser("update", help="Update user")
        update_parser.add_argument("identifier", help="User ID or email")
        update_parser.add_argument("--status", choices=["active", "inactive", "suspended"])
        update_parser.add_argument("--frequency", choices=["daily", "weekly", "monthly", "none"])
        
        # Delete user
        delete_parser = user_subparsers.add_parser("delete", help="Delete user")
        delete_parser.add_argument("identifier", help="User ID or email")
        delete_parser.add_argument("--force", action="store_true", help="Skip confirmation")
        
        # Export users
        export_parser = user_subparsers.add_parser("export", help="Export users")
        export_parser.add_argument("--output", "-o", required=True, help="Output file")
        export_parser.add_argument("--format", choices=["csv", "json"], default="csv")
    
    def _add_opportunity_commands(self, subparsers):
        """Add opportunity management commands."""
        opp_parser = subparsers.add_parser("opportunity", help="Opportunity management")
        opp_subparsers = opp_parser.add_subparsers(dest="opp_command")
        
        # Search opportunities
        search_parser = opp_subparsers.add_parser("search", help="Search opportunities")
        search_parser.add_argument("--query", "-q", type=str, help="Search query")
        search_parser.add_argument("--category", type=str, help="Category filter")
        search_parser.add_argument("--location", type=str, help="Location filter")
        search_parser.add_argument("--limit", type=int, default=20)
        search_parser.add_argument("--format", choices=["table", "json"], default="table")
        
        # Get opportunity
        get_parser = opp_subparsers.add_parser("get", help="Get opportunity details")
        get_parser.add_argument("id", type=int, help="Opportunity ID")
        
        # Import opportunities
        import_parser = opp_subparsers.add_parser("import", help="Import opportunities")
        import_parser.add_argument("file", help="Input file (CSV or JSON)")
        import_parser.add_argument("--source", required=True, help="Source name")
        import_parser.add_argument("--dry-run", action="store_true", help="Preview without saving")
        
        # Export opportunities
        export_parser = opp_subparsers.add_parser("export", help="Export opportunities")
        export_parser.add_argument("--output", "-o", required=True, help="Output file")
        export_parser.add_argument("--format", choices=["csv", "json"], default="csv")
        export_parser.add_argument("--category", type=str, help="Category filter")
        export_parser.add_argument("--days", type=int, default=30, help="Days back")
        
        # Cleanup
        cleanup_parser = opp_subparsers.add_parser("cleanup", help="Clean up old opportunities")
        cleanup_parser.add_argument("--days", type=int, default=90, help="Days threshold")
        cleanup_parser.add_argument("--dry-run", action="store_true")
        
        # Stats
        stats_parser = opp_subparsers.add_parser("stats", help="Opportunity statistics")
    
    def _add_scraper_commands(self, subparsers):
        """Add scraper commands."""
        scraper_parser = subparsers.add_parser("scraper", help="Scraper management")
        scraper_subparsers = scraper_parser.add_subparsers(dest="scraper_command")
        
        # Run scraper
        run_parser = scraper_subparsers.add_parser("run", help="Run scraper")
        run_parser.add_argument("--source", type=str, default="all", help="Source name or 'all'")
        run_parser.add_argument("--limit", type=int, help="Max pages to scrape")
        run_parser.add_argument("--dry-run", action="store_true")
        
        # List sources
        list_parser = scraper_subparsers.add_parser("sources", help="List scraper sources")
        list_parser.add_argument("--active", action="store_true", help="Only active sources")
        
        # Add source
        add_parser = scraper_subparsers.add_parser("add-source", help="Add scraper source")
        add_parser.add_argument("--name", required=True, help="Source name")
        add_parser.add_argument("--url", required=True, help="Source URL")
        add_parser.add_argument("--type", default="generic", help="Scraper type")
        
        # History
        history_parser = scraper_subparsers.add_parser("history", help="Scraper run history")
        history_parser.add_argument("--limit", type=int, default=20)
        
        # Status
        status_parser = scraper_subparsers.add_parser("status", help="Scraper status")
    
    def _add_analytics_commands(self, subparsers):
        """Add analytics commands."""
        analytics_parser = subparsers.add_parser("analytics", help="Analytics and reports")
        analytics_subparsers = analytics_parser.add_subparsers(dest="analytics_command")
        
        # Dashboard
        dashboard_parser = analytics_subparsers.add_parser("dashboard", help="Dashboard summary")
        
        # Users report
        users_parser = analytics_subparsers.add_parser("users", help="User analytics")
        users_parser.add_argument("--days", type=int, default=30)
        
        # Opportunities report
        opps_parser = analytics_subparsers.add_parser("opportunities", help="Opportunity analytics")
        opps_parser.add_argument("--days", type=int, default=30)
        
        # Engagement report
        engagement_parser = analytics_subparsers.add_parser("engagement", help="Engagement analytics")
        engagement_parser.add_argument("--days", type=int, default=30)
        
        # Generate report
        report_parser = analytics_subparsers.add_parser("report", help="Generate report")
        report_parser.add_argument("--type", choices=["weekly", "monthly"], default="weekly")
        report_parser.add_argument("--output", "-o", help="Output file")
        report_parser.add_argument("--format", choices=["json", "pdf", "html"], default="json")
        
        # Export
        export_parser = analytics_subparsers.add_parser("export", help="Export analytics data")
        export_parser.add_argument("--output", "-o", required=True, help="Output file")
        export_parser.add_argument("--type", choices=["events", "metrics"], default="metrics")
        export_parser.add_argument("--days", type=int, default=30)
    
    def _add_db_commands(self, subparsers):
        """Add database commands."""
        db_parser = subparsers.add_parser("db", help="Database management")
        db_subparsers = db_parser.add_subparsers(dest="db_command")
        
        # Initialize
        init_parser = db_subparsers.add_parser("init", help="Initialize database")
        
        # Migrate
        migrate_parser = db_subparsers.add_parser("migrate", help="Run migrations")
        migrate_parser.add_argument("--version", type=str, help="Target version")
        
        # Backup
        backup_parser = db_subparsers.add_parser("backup", help="Backup database")
        backup_parser.add_argument("--output", "-o", help="Output file")
        
        # Restore
        restore_parser = db_subparsers.add_parser("restore", help="Restore from backup")
        restore_parser.add_argument("file", help="Backup file")
        restore_parser.add_argument("--force", action="store_true")
        
        # Stats
        stats_parser = db_subparsers.add_parser("stats", help="Database statistics")
        
        # Vacuum
        vacuum_parser = db_subparsers.add_parser("vacuum", help="Optimize database")
        
        # Shell
        shell_parser = db_subparsers.add_parser("shell", help="Open database shell")
    
    def _add_email_commands(self, subparsers):
        """Add email commands."""
        email_parser = subparsers.add_parser("email", help="Email management")
        email_subparsers = email_parser.add_subparsers(dest="email_command")
        
        # Send digest
        digest_parser = email_subparsers.add_parser("send-digest", help="Send opportunity digest")
        digest_parser.add_argument("--frequency", choices=["daily", "weekly"], required=True)
        digest_parser.add_argument("--dry-run", action="store_true")
        digest_parser.add_argument("--limit", type=int, help="Max users to send to")
        
        # Send test
        test_parser = email_subparsers.add_parser("test", help="Send test email")
        test_parser.add_argument("--to", required=True, help="Recipient email")
        test_parser.add_argument("--template", default="welcome", help="Template name")
        
        # Queue status
        queue_parser = email_subparsers.add_parser("queue", help="Email queue status")
        
        # Process queue
        process_parser = email_subparsers.add_parser("process", help="Process email queue")
        process_parser.add_argument("--limit", type=int, default=100)
        
        # Templates
        templates_parser = email_subparsers.add_parser("templates", help="List email templates")
    
    def _add_system_commands(self, subparsers):
        """Add system commands."""
        # Health check
        health_parser = subparsers.add_parser("health", help="System health check")
        
        # Version
        version_parser = subparsers.add_parser("version", help="Show version")
        
        # Config
        config_parser = subparsers.add_parser("config", help="Show configuration")
        config_parser.add_argument("--show-secrets", action="store_true")
        
        # Cleanup
        cleanup_parser = subparsers.add_parser("cleanup", help="System cleanup")
        cleanup_parser.add_argument("--all", action="store_true", help="Clean everything")
        cleanup_parser.add_argument("--cache", action="store_true", help="Clean cache")
        cleanup_parser.add_argument("--logs", action="store_true", help="Clean old logs")
        cleanup_parser.add_argument("--temp", action="store_true", help="Clean temp files")
        
        # Scheduler
        scheduler_parser = subparsers.add_parser("scheduler", help="Scheduler management")
        scheduler_subparsers = scheduler_parser.add_subparsers(dest="scheduler_command")
        
        scheduler_subparsers.add_parser("start", help="Start scheduler")
        scheduler_subparsers.add_parser("stop", help="Stop scheduler")
        scheduler_subparsers.add_parser("status", help="Scheduler status")
        scheduler_subparsers.add_parser("jobs", help="List scheduled jobs")
        
        run_job_parser = scheduler_subparsers.add_parser("run-job", help="Run job now")
        run_job_parser.add_argument("job_id", help="Job ID to run")
    
    def run(self, args: list = None):
        """Run the CLI."""
        parsed = self.parser.parse_args(args)
        
        if not parsed.command:
            self.parser.print_help()
            return 1
        
        # Route to appropriate handler
        handler_name = f"_handle_{parsed.command.replace('-', '_')}"
        handler = getattr(self, handler_name, None)
        
        if handler:
            try:
                return handler(parsed)
            except KeyboardInterrupt:
                print("\nOperation cancelled.")
                return 130
            except Exception as e:
                print(f"Error: {e}")
                if parsed.verbose:
                    import traceback
                    traceback.print_exc()
                return 1
        else:
            print(f"Unknown command: {parsed.command}")
            return 1
    
    # ============================================
    # Command Handlers
    # ============================================
    
    def _handle_user(self, args):
        """Handle user commands."""
        if not args.user_command:
            print("Usage: opportunity-cli user <command>")
            return 1
        
        if args.user_command == "list":
            return self._user_list(args)
        elif args.user_command == "create":
            return self._user_create(args)
        elif args.user_command == "get":
            return self._user_get(args)
        elif args.user_command == "delete":
            return self._user_delete(args)
        elif args.user_command == "export":
            return self._user_export(args)
        
        return 0
    
    def _user_list(self, args):
        """List users."""
        from db import get_active_users, get_connection
        
        users = get_active_users() if args.active else []
        
        if not users:
            conn = get_connection()
            cursor = conn.cursor()
            query = "SELECT id, email, first_name, last_name, country, status, created_at FROM users"
            if args.country:
                query += f" WHERE country = '{args.country}'"
            query += f" LIMIT {args.limit}"
            cursor.execute(query)
            users = [dict(row) for row in cursor.fetchall()]
            conn.close()
        
        if args.format == "json":
            print(json.dumps(users, indent=2, default=str))
        elif args.format == "csv":
            if users:
                writer = csv.DictWriter(sys.stdout, fieldnames=users[0].keys())
                writer.writeheader()
                writer.writerows(users)
        else:
            # Table format
            print(f"{'ID':<6} {'Email':<30} {'Name':<25} {'Country':<15} {'Status':<10}")
            print("-" * 90)
            for user in users:
                name = f"{user.get('first_name', '')} {user.get('last_name', '')}"
                print(f"{user.get('id', ''):<6} {user.get('email', ''):<30} {name:<25} {user.get('country', ''):<15} {user.get('status', 'active'):<10}")
        
        print(f"\nTotal: {len(users)} users")
        return 0
    
    def _user_create(self, args):
        """Create a new user."""
        from db import save_user, get_user_by_email
        
        # Check if user exists
        existing = get_user_by_email(args.email)
        if existing:
            print(f"Error: User with email {args.email} already exists")
            return 1
        
        # Get password
        password = args.password
        if not password:
            password = getpass.getpass("Password: ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                print("Error: Passwords do not match")
                return 1
        
        # Parse name
        name_parts = args.name.split(" ", 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""
        
        user_data = {
            "email": args.email,
            "first_name": first_name,
            "last_name": last_name,
            "country": args.country,
            "preferences": ["job", "scholarship", "training"],
            "frequency": "weekly"
        }
        
        user_id = save_user(user_data)
        print(f"User created successfully with ID: {user_id}")
        return 0
    
    def _user_get(self, args):
        """Get user details."""
        from db import get_user_by_id, get_user_by_email
        
        if args.identifier.isdigit():
            user = get_user_by_id(int(args.identifier))
        else:
            user = get_user_by_email(args.identifier)
        
        if not user:
            print(f"User not found: {args.identifier}")
            return 1
        
        print(json.dumps(user, indent=2, default=str))
        return 0
    
    def _user_delete(self, args):
        """Delete a user."""
        from db import get_user_by_id, get_user_by_email, deactivate_user
        
        if args.identifier.isdigit():
            user = get_user_by_id(int(args.identifier))
        else:
            user = get_user_by_email(args.identifier)
        
        if not user:
            print(f"User not found: {args.identifier}")
            return 1
        
        if not args.force:
            confirm = input(f"Delete user {user['email']}? (y/N): ")
            if confirm.lower() != 'y':
                print("Cancelled")
                return 0
        
        deactivate_user(user['id'])
        print(f"User {user['email']} has been deactivated")
        return 0
    
    def _user_export(self, args):
        """Export users to file."""
        from db import get_active_users
        
        users = get_active_users()
        
        if args.format == "json":
            with open(args.output, 'w') as f:
                json.dump(users, f, indent=2, default=str)
        else:
            with open(args.output, 'w', newline='') as f:
                if users:
                    writer = csv.DictWriter(f, fieldnames=users[0].keys())
                    writer.writeheader()
                    writer.writerows(users)
        
        print(f"Exported {len(users)} users to {args.output}")
        return 0
    
    def _handle_opportunity(self, args):
        """Handle opportunity commands."""
        if args.opp_command == "search":
            return self._opportunity_search(args)
        elif args.opp_command == "stats":
            return self._opportunity_stats(args)
        return 0
    
    def _opportunity_search(self, args):
        """Search opportunities."""
        from db import search_opportunities, get_opportunities
        
        if args.query:
            results = search_opportunities(args.query, limit=args.limit)
        else:
            results = get_opportunities(category=args.category, limit=args.limit)
        
        if args.format == "json":
            print(json.dumps(results, indent=2, default=str))
        else:
            print(f"{'ID':<6} {'Title':<50} {'Category':<15} {'Location':<20}")
            print("-" * 95)
            for opp in results:
                title = opp.get('title', '')[:48]
                print(f"{opp.get('id', ''):<6} {title:<50} {opp.get('category', ''):<15} {opp.get('location', ''):<20}")
        
        print(f"\nFound: {len(results)} opportunities")
        return 0
    
    def _opportunity_stats(self, args):
        """Show opportunity statistics."""
        from db import get_dashboard_stats
        
        stats = get_dashboard_stats()
        print(json.dumps(stats, indent=2, default=str))
        return 0
    
    def _handle_analytics(self, args):
        """Handle analytics commands."""
        if args.analytics_command == "dashboard":
            return self._analytics_dashboard(args)
        elif args.analytics_command == "report":
            return self._analytics_report(args)
        return 0
    
    def _analytics_dashboard(self, args):
        """Show dashboard metrics."""
        from db import get_dashboard_stats
        
        stats = get_dashboard_stats()
        
        print("\n=== Opportunity Connect Dashboard ===\n")
        print(f"Total Active Users:     {stats.get('total_users', 0):,}")
        print(f"New Users (7 days):     {stats.get('new_users_7d', 0):,}")
        print(f"Total Opportunities:    {stats.get('total_opportunities', 0):,}")
        print(f"New Opportunities (7d): {stats.get('new_opportunities_7d', 0):,}")
        print(f"Emails Sent Today:      {stats.get('emails_today', 0):,}")
        print(f"Click Rate (30d):       {stats.get('click_rate_30d', 0):.2f}%")
        print(f"Application Rate (30d): {stats.get('application_rate_30d', 0):.2f}%")
        print()
        return 0
    
    def _analytics_report(self, args):
        """Generate analytics report."""
        from analytics import OpportunityAnalytics
        
        analytics = OpportunityAnalytics()
        
        if args.type == "weekly":
            report = analytics.generate_weekly_report()
        else:
            report = analytics.generate_monthly_report()
        
        if args.output:
            if args.format == "json":
                with open(args.output, 'w') as f:
                    json.dump(report, f, indent=2, default=str)
            print(f"Report saved to {args.output}")
        else:
            print(json.dumps(report, indent=2, default=str))
        
        return 0
    
    def _handle_db(self, args):
        """Handle database commands."""
        if args.db_command == "init":
            from db import init_db
            init_db()
            print("Database initialized")
            return 0
        elif args.db_command == "stats":
            from db import get_database_stats
            stats = get_database_stats()
            print(json.dumps(stats, indent=2))
            return 0
        elif args.db_command == "vacuum":
            from db import get_connection
            conn = get_connection()
            conn.execute("VACUUM")
            conn.execute("ANALYZE")
            conn.close()
            print("Database optimized")
            return 0
        return 0
    
    def _handle_health(self, args):
        """Handle health check."""
        from db import get_connection, get_database_stats
        
        print("\n=== System Health Check ===\n")
        
        # Database
        try:
            conn = get_connection()
            conn.execute("SELECT 1")
            conn.close()
            print("[OK] Database connection")
        except Exception as e:
            print(f"[FAIL] Database: {e}")
        
        # Database stats
        try:
            stats = get_database_stats()
            print(f"[OK] Database size: {stats.get('db_size_mb', 0)} MB")
        except Exception as e:
            print(f"[WARN] Could not get database stats: {e}")
        
        print("\nHealth check complete")
        return 0
    
    def _handle_version(self, args):
        """Show version."""
        print("Opportunity Connect CLI v1.0.0")
        print("Python", sys.version.split()[0])
        return 0
    
    def _handle_config(self, args):
        """Show configuration."""
        from dotenv import dotenv_values
        
        config = dotenv_values(args.config) if os.path.exists(args.config) else {}
        
        print("\n=== Configuration ===\n")
        for key, value in config.items():
            if not args.show_secrets and any(s in key.lower() for s in ['password', 'secret', 'key', 'token']):
                value = '********'
            print(f"{key}={value}")
        
        return 0


def main():
    """Main entry point."""
    cli = CLI()
    sys.exit(cli.run())


if __name__ == "__main__":
    main()
