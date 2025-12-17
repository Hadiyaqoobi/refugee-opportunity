"""
Report Generator Module for Opportunity Connect
Generates various reports in multiple formats (PDF, HTML, CSV, JSON).
"""
import os
import json
import csv
import io
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


# ============================================
# REPORT DATA STRUCTURES
# ============================================

@dataclass
class ReportMetadata:
    """Report metadata."""
    title: str
    description: str
    generated_at: datetime
    generated_by: str
    period_start: datetime
    period_end: datetime
    version: str = "1.0"


@dataclass
class ReportSection:
    """Report section."""
    title: str
    content: Any
    section_type: str  # text, table, chart, metric
    order: int = 0


class Report:
    """Report container."""
    
    def __init__(self, metadata: ReportMetadata):
        self.metadata = metadata
        self.sections: List[ReportSection] = []
        self.data: Dict[str, Any] = {}
    
    def add_section(self, section: ReportSection):
        """Add section to report."""
        self.sections.append(section)
        self.sections.sort(key=lambda s: s.order)
    
    def add_metric(self, name: str, value: Any, label: str = None, order: int = 0):
        """Add metric section."""
        self.add_section(ReportSection(
            title=label or name,
            content={"name": name, "value": value},
            section_type="metric",
            order=order
        ))
    
    def add_table(self, title: str, headers: List[str], rows: List[List[Any]], order: int = 0):
        """Add table section."""
        self.add_section(ReportSection(
            title=title,
            content={"headers": headers, "rows": rows},
            section_type="table",
            order=order
        ))
    
    def add_text(self, title: str, text: str, order: int = 0):
        """Add text section."""
        self.add_section(ReportSection(
            title=title,
            content=text,
            section_type="text",
            order=order
        ))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "metadata": {
                "title": self.metadata.title,
                "description": self.metadata.description,
                "generated_at": self.metadata.generated_at.isoformat(),
                "generated_by": self.metadata.generated_by,
                "period_start": self.metadata.period_start.isoformat(),
                "period_end": self.metadata.period_end.isoformat(),
                "version": self.metadata.version
            },
            "sections": [
                {
                    "title": s.title,
                    "type": s.section_type,
                    "content": s.content
                }
                for s in self.sections
            ],
            "data": self.data
        }


# ============================================
# REPORT FORMATTERS
# ============================================

class ReportFormatter(ABC):
    """Base class for report formatters."""
    
    @abstractmethod
    def format(self, report: Report) -> bytes:
        """Format report to bytes."""
        pass
    
    @property
    @abstractmethod
    def content_type(self) -> str:
        """Get content type."""
        pass
    
    @property
    @abstractmethod
    def file_extension(self) -> str:
        """Get file extension."""
        pass


class JSONFormatter(ReportFormatter):
    """JSON report formatter."""
    
    def format(self, report: Report) -> bytes:
        return json.dumps(report.to_dict(), indent=2, default=str).encode('utf-8')
    
    @property
    def content_type(self) -> str:
        return "application/json"
    
    @property
    def file_extension(self) -> str:
        return ".json"


class CSVFormatter(ReportFormatter):
    """CSV report formatter."""
    
    def format(self, report: Report) -> bytes:
        output = io.StringIO()
        
        # Write metadata
        output.write(f"# {report.metadata.title}\n")
        output.write(f"# Generated: {report.metadata.generated_at}\n")
        output.write(f"# Period: {report.metadata.period_start} to {report.metadata.period_end}\n")
        output.write("\n")
        
        # Write sections
        for section in report.sections:
            output.write(f"## {section.title}\n")
            
            if section.section_type == "table":
                writer = csv.writer(output)
                writer.writerow(section.content["headers"])
                writer.writerows(section.content["rows"])
            elif section.section_type == "metric":
                output.write(f"{section.content['name']},{section.content['value']}\n")
            else:
                output.write(f"{section.content}\n")
            
            output.write("\n")
        
        return output.getvalue().encode('utf-8')
    
    @property
    def content_type(self) -> str:
        return "text/csv"
    
    @property
    def file_extension(self) -> str:
        return ".csv"


class HTMLFormatter(ReportFormatter):
    """HTML report formatter."""
    
    def format(self, report: Report) -> bytes:
        html = self._generate_html(report)
        return html.encode('utf-8')
    
    def _generate_html(self, report: Report) -> str:
        sections_html = ""
        
        for section in report.sections:
            if section.section_type == "metric":
                sections_html += f"""
                <div class="metric-card">
                    <div class="metric-value">{section.content['value']}</div>
                    <div class="metric-label">{section.title}</div>
                </div>
                """
            elif section.section_type == "table":
                headers = "".join(f"<th>{h}</th>" for h in section.content["headers"])
                rows = ""
                for row in section.content["rows"]:
                    cells = "".join(f"<td>{c}</td>" for c in row)
                    rows += f"<tr>{cells}</tr>"
                
                sections_html += f"""
                <div class="table-section">
                    <h3>{section.title}</h3>
                    <table>
                        <thead><tr>{headers}</tr></thead>
                        <tbody>{rows}</tbody>
                    </table>
                </div>
                """
            else:
                sections_html += f"""
                <div class="text-section">
                    <h3>{section.title}</h3>
                    <p>{section.content}</p>
                </div>
                """
        
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{report.metadata.title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6; 
            color: #333; 
            background: #f5f5f5;
            padding: 20px;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ 
            background: linear-gradient(135deg, #1e3a5f 0%, #2c5282 100%);
            color: white; 
            padding: 30px; 
            border-radius: 8px;
            margin-bottom: 30px;
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header p {{ opacity: 0.9; }}
        .meta {{ 
            display: flex; 
            gap: 20px; 
            margin-top: 15px; 
            font-size: 14px;
            opacity: 0.8;
        }}
        .metrics-grid {{ 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px; 
            margin-bottom: 30px;
        }}
        .metric-card {{ 
            background: white; 
            padding: 25px; 
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            text-align: center;
        }}
        .metric-value {{ 
            font-size: 36px; 
            font-weight: 700; 
            color: #2c5282;
        }}
        .metric-label {{ 
            font-size: 14px; 
            color: #666; 
            margin-top: 5px;
        }}
        .table-section, .text-section {{ 
            background: white; 
            padding: 25px; 
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }}
        h3 {{ 
            font-size: 18px; 
            margin-bottom: 15px; 
            color: #1e3a5f;
        }}
        table {{ 
            width: 100%; 
            border-collapse: collapse;
        }}
        th, td {{ 
            padding: 12px; 
            text-align: left; 
            border-bottom: 1px solid #eee;
        }}
        th {{ 
            background: #f8f9fa; 
            font-weight: 600;
        }}
        tr:hover {{ background: #f8f9fa; }}
        .footer {{ 
            text-align: center; 
            padding: 20px; 
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{report.metadata.title}</h1>
            <p>{report.metadata.description}</p>
            <div class="meta">
                <span>Generated: {report.metadata.generated_at.strftime('%Y-%m-%d %H:%M')}</span>
                <span>Period: {report.metadata.period_start.strftime('%Y-%m-%d')} to {report.metadata.period_end.strftime('%Y-%m-%d')}</span>
            </div>
        </div>
        
        <div class="metrics-grid">
            {sections_html}
        </div>
        
        <div class="footer">
            <p>Generated by Opportunity Connect Report System</p>
        </div>
    </div>
</body>
</html>
        """
    
    @property
    def content_type(self) -> str:
        return "text/html"
    
    @property
    def file_extension(self) -> str:
        return ".html"


# ============================================
# REPORT GENERATORS
# ============================================

class ReportGenerator:
    """Base report generator."""
    
    def __init__(self):
        self.formatters = {
            "json": JSONFormatter(),
            "csv": CSVFormatter(),
            "html": HTMLFormatter()
        }
    
    def get_formatter(self, format_type: str) -> ReportFormatter:
        """Get formatter by type."""
        return self.formatters.get(format_type, JSONFormatter())
    
    def generate(self, format_type: str = "json") -> bytes:
        """Generate report in specified format."""
        report = self._build_report()
        formatter = self.get_formatter(format_type)
        return formatter.format(report)
    
    def save(self, filepath: str, format_type: str = None):
        """Save report to file."""
        if not format_type:
            ext = os.path.splitext(filepath)[1].lower()
            format_type = ext.lstrip('.') or 'json'
        
        content = self.generate(format_type)
        
        with open(filepath, 'wb') as f:
            f.write(content)
        
        logger.info(f"Report saved to {filepath}")
    
    @abstractmethod
    def _build_report(self) -> Report:
        """Build the report. Override in subclasses."""
        pass


class DashboardReport(ReportGenerator):
    """Dashboard summary report."""
    
    def __init__(self, days: int = 7):
        super().__init__()
        self.days = days
    
    def _build_report(self) -> Report:
        from db import get_dashboard_stats
        
        now = datetime.now()
        start = now - timedelta(days=self.days)
        
        stats = get_dashboard_stats()
        
        report = Report(ReportMetadata(
            title="Dashboard Report",
            description=f"Summary metrics for the past {self.days} days",
            generated_at=now,
            generated_by="System",
            period_start=start,
            period_end=now
        ))
        
        # Add metrics
        report.add_metric("total_users", stats.get('total_users', 0), "Total Active Users", 1)
        report.add_metric("new_users", stats.get('new_users_7d', 0), f"New Users ({self.days}d)", 2)
        report.add_metric("total_opportunities", stats.get('total_opportunities', 0), "Active Opportunities", 3)
        report.add_metric("new_opportunities", stats.get('new_opportunities_7d', 0), f"New Opportunities ({self.days}d)", 4)
        report.add_metric("click_rate", f"{stats.get('click_rate_30d', 0):.1f}%", "Click Rate (30d)", 5)
        report.add_metric("application_rate", f"{stats.get('application_rate_30d', 0):.1f}%", "Application Rate (30d)", 6)
        
        return report


class UserReport(ReportGenerator):
    """User analytics report."""
    
    def __init__(self, days: int = 30):
        super().__init__()
        self.days = days
    
    def _build_report(self) -> Report:
        from analytics import OpportunityAnalytics
        
        analytics = OpportunityAnalytics()
        now = datetime.now()
        start = now - timedelta(days=self.days)
        
        report = Report(ReportMetadata(
            title="User Analytics Report",
            description=f"User activity and demographics for the past {self.days} days",
            generated_at=now,
            generated_by="System",
            period_start=start,
            period_end=now
        ))
        
        # User demographics
        demographics = analytics.get_user_demographics()
        
        # Countries table
        countries = demographics.get('by_country', [])
        if countries:
            report.add_table(
                "Users by Country",
                ["Country", "Users"],
                [[c['country'], c['count']] for c in countries[:10]],
                order=1
            )
        
        # Preferences table
        prefs = demographics.get('by_preference', [])
        if prefs:
            report.add_table(
                "User Preferences",
                ["Preference", "Users"],
                [[p['preference'], p['count']] for p in prefs],
                order=2
            )
        
        return report


class OpportunityReport(ReportGenerator):
    """Opportunity performance report."""
    
    def __init__(self, days: int = 30):
        super().__init__()
        self.days = days
    
    def _build_report(self) -> Report:
        from analytics import OpportunityAnalytics
        
        analytics = OpportunityAnalytics()
        now = datetime.now()
        start = now - timedelta(days=self.days)
        
        report = Report(ReportMetadata(
            title="Opportunity Performance Report",
            description=f"Opportunity metrics for the past {self.days} days",
            generated_at=now,
            generated_by="System",
            period_start=start,
            period_end=now
        ))
        
        # Source performance
        source_perf = analytics.get_source_performance()
        if not source_perf.empty:
            report.add_table(
                "Performance by Source",
                ["Source", "Opportunities", "Clicks", "Applications", "CTR"],
                [
                    [row['source'], row['total_opportunities'], row['clicks'], 
                     row['applications'], f"{row.get('click_rate', 0):.1f}%"]
                    for _, row in source_perf.head(10).iterrows()
                ],
                order=1
            )
        
        # Top opportunities
        top_opps = analytics.get_top_opportunities(10)
        if not top_opps.empty:
            report.add_table(
                "Top Performing Opportunities",
                ["Title", "Source", "Clicks", "Applications"],
                [
                    [row['title'][:50], row['source'], row['clicks'], row['applications']]
                    for _, row in top_opps.iterrows()
                ],
                order=2
            )
        
        return report


class WeeklyReport(ReportGenerator):
    """Comprehensive weekly report."""
    
    def _build_report(self) -> Report:
        from analytics import OpportunityAnalytics
        from db import get_dashboard_stats
        
        analytics = OpportunityAnalytics()
        now = datetime.now()
        start = now - timedelta(days=7)
        
        stats = get_dashboard_stats()
        
        report = Report(ReportMetadata(
            title="Weekly Performance Report",
            description="Comprehensive weekly summary of platform performance",
            generated_at=now,
            generated_by="System",
            period_start=start,
            period_end=now
        ))
        
        # Key metrics
        report.add_metric("total_users", stats.get('total_users', 0), "Total Users", 1)
        report.add_metric("new_users", stats.get('new_users_7d', 0), "New Users This Week", 2)
        report.add_metric("opportunities", stats.get('total_opportunities', 0), "Active Opportunities", 3)
        report.add_metric("new_opps", stats.get('new_opportunities_7d', 0), "New This Week", 4)
        
        # Engagement funnel
        funnel = analytics.get_click_funnel(7)
        report.add_table(
            "Engagement Funnel",
            ["Stage", "Count", "Rate"],
            [
                ["Sent", funnel.get('sent', 0), "100%"],
                ["Clicked", funnel.get('clicked', 0), f"{funnel.get('click_rate', 0):.1f}%"],
                ["Applied", funnel.get('applied', 0), f"{funnel.get('overall_conversion', 0):.1f}%"]
            ],
            order=10
        )
        
        return report


class MonthlyReport(ReportGenerator):
    """Comprehensive monthly report."""
    
    def _build_report(self) -> Report:
        from analytics import OpportunityAnalytics
        
        analytics = OpportunityAnalytics()
        full_report = analytics.generate_monthly_report()
        
        now = datetime.now()
        start = now - timedelta(days=30)
        
        report = Report(ReportMetadata(
            title="Monthly Performance Report",
            description="Comprehensive monthly summary",
            generated_at=now,
            generated_by="System",
            period_start=start,
            period_end=now
        ))
        
        report.data = full_report
        
        # Add summary text
        report.add_text(
            "Executive Summary",
            f"This report covers platform performance from {start.strftime('%B %d')} to {now.strftime('%B %d, %Y')}.",
            order=0
        )
        
        return report


# ============================================
# REPORT SCHEDULER
# ============================================

class ReportScheduler:
    """Manages scheduled report generation."""
    
    def __init__(self, output_dir: str = "./reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def generate_scheduled_reports(self):
        """Generate all scheduled reports."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        reports = [
            ("dashboard", DashboardReport(days=7)),
            ("users", UserReport(days=30)),
            ("opportunities", OpportunityReport(days=30)),
            ("weekly", WeeklyReport())
        ]
        
        generated = []
        
        for name, generator in reports:
            try:
                filepath = os.path.join(self.output_dir, f"{name}_{timestamp}.html")
                generator.save(filepath, "html")
                generated.append(filepath)
                
                # Also save JSON
                json_path = os.path.join(self.output_dir, f"{name}_{timestamp}.json")
                generator.save(json_path, "json")
                generated.append(json_path)
                
            except Exception as e:
                logger.error(f"Failed to generate {name} report: {e}")
        
        return generated


# ============================================
# CONVENIENCE FUNCTIONS
# ============================================

def generate_report(
    report_type: str,
    format_type: str = "json",
    output_path: str = None,
    **kwargs
) -> bytes:
    """Generate a report by type."""
    generators = {
        "dashboard": DashboardReport,
        "users": UserReport,
        "opportunities": OpportunityReport,
        "weekly": WeeklyReport,
        "monthly": MonthlyReport
    }
    
    generator_class = generators.get(report_type, DashboardReport)
    generator = generator_class(**kwargs)
    
    if output_path:
        generator.save(output_path, format_type)
        return b""
    
    return generator.generate(format_type)


def get_available_reports() -> List[str]:
    """Get list of available report types."""
    return ["dashboard", "users", "opportunities", "weekly", "monthly"]


if __name__ == "__main__":
    # Test report generation
    scheduler = ReportScheduler()
    files = scheduler.generate_scheduled_reports()
    print(f"Generated {len(files)} reports")
    for f in files:
        print(f"  - {f}")
