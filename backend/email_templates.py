"""
Email Templates Module for Opportunity Connect
Provides HTML email templates and rendering functionality.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import html


# ============================================
# BASE TEMPLATES
# ============================================

BASE_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: #333333;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 600px;
            margin: 0 auto;
            background-color: #ffffff;
        }}
        .header {{
            background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
            color: white;
            padding: 30px 20px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 24px;
            margin-bottom: 5px;
        }}
        .header p {{
            font-size: 14px;
            opacity: 0.9;
        }}
        .content {{
            padding: 30px 20px;
        }}
        .greeting {{
            font-size: 18px;
            margin-bottom: 20px;
        }}
        .section {{
            margin-bottom: 25px;
        }}
        .section-title {{
            font-size: 16px;
            font-weight: 600;
            color: #1d4ed8;
            margin-bottom: 15px;
            padding-bottom: 8px;
            border-bottom: 2px solid #e5e7eb;
        }}
        .opportunity-card {{
            background-color: #f9fafb;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 12px;
            border-left: 4px solid #2563eb;
        }}
        .opportunity-title {{
            font-size: 15px;
            font-weight: 600;
            color: #111827;
            margin-bottom: 8px;
        }}
        .opportunity-title a {{
            color: #1d4ed8;
            text-decoration: none;
        }}
        .opportunity-title a:hover {{
            text-decoration: underline;
        }}
        .opportunity-meta {{
            font-size: 13px;
            color: #6b7280;
        }}
        .opportunity-meta span {{
            margin-right: 15px;
        }}
        .opportunity-description {{
            font-size: 14px;
            color: #4b5563;
            margin-top: 8px;
        }}
        .category-badge {{
            display: inline-block;
            background-color: #dbeafe;
            color: #1d4ed8;
            font-size: 11px;
            font-weight: 500;
            padding: 3px 8px;
            border-radius: 12px;
            text-transform: uppercase;
        }}
        .cta-button {{
            display: inline-block;
            background-color: #2563eb;
            color: white !important;
            text-decoration: none;
            padding: 12px 24px;
            border-radius: 6px;
            font-weight: 500;
            margin-top: 10px;
        }}
        .cta-button:hover {{
            background-color: #1d4ed8;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 15px;
            margin: 20px 0;
        }}
        .stat-card {{
            background-color: #f0f9ff;
            border-radius: 8px;
            padding: 15px;
            text-align: center;
        }}
        .stat-value {{
            font-size: 24px;
            font-weight: 700;
            color: #1d4ed8;
        }}
        .stat-label {{
            font-size: 12px;
            color: #6b7280;
            margin-top: 4px;
        }}
        .footer {{
            background-color: #f9fafb;
            padding: 20px;
            text-align: center;
            font-size: 12px;
            color: #6b7280;
        }}
        .footer a {{
            color: #2563eb;
            text-decoration: none;
        }}
        .divider {{
            height: 1px;
            background-color: #e5e7eb;
            margin: 20px 0;
        }}
        .highlight-box {{
            background-color: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 12px 15px;
            margin: 15px 0;
            border-radius: 0 8px 8px 0;
        }}
        @media only screen and (max-width: 600px) {{
            .stats-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        {content}
    </div>
</body>
</html>
'''


# ============================================
# EMAIL BUILDERS
# ============================================

class EmailBuilder:
    """Builder class for constructing HTML emails."""
    
    def __init__(self):
        self.sections = []
        self.title = "Opportunity Connect"
    
    def set_title(self, title: str) -> 'EmailBuilder':
        """Set email title."""
        self.title = title
        return self
    
    def add_header(
        self,
        title: str,
        subtitle: str = ""
    ) -> 'EmailBuilder':
        """Add email header."""
        self.sections.append(f'''
        <div class="header">
            <h1>{html.escape(title)}</h1>
            {f'<p>{html.escape(subtitle)}</p>' if subtitle else ''}
        </div>
        ''')
        return self
    
    def add_greeting(self, name: str) -> 'EmailBuilder':
        """Add personalized greeting."""
        self.sections.append(f'''
        <div class="content">
            <p class="greeting">Hello {html.escape(name)},</p>
        ''')
        return self
    
    def add_text(self, text: str) -> 'EmailBuilder':
        """Add paragraph text."""
        self.sections.append(f'<p style="margin-bottom: 15px;">{html.escape(text)}</p>')
        return self
    
    def add_opportunity(
        self,
        title: str,
        url: str,
        category: str = "",
        location: str = "",
        deadline: str = "",
        description: str = ""
    ) -> 'EmailBuilder':
        """Add an opportunity card."""
        meta_items = []
        if category:
            meta_items.append(f'<span class="category-badge">{html.escape(category)}</span>')
        if location:
            meta_items.append(f'<span>📍 {html.escape(location)}</span>')
        if deadline:
            meta_items.append(f'<span>⏰ {html.escape(deadline)}</span>')
        
        self.sections.append(f'''
        <div class="opportunity-card">
            <div class="opportunity-title">
                <a href="{html.escape(url)}">{html.escape(title)}</a>
            </div>
            <div class="opportunity-meta">
                {' '.join(meta_items)}
            </div>
            {f'<div class="opportunity-description">{html.escape(description[:200])}...</div>' if description else ''}
        </div>
        ''')
        return self
    
    def add_opportunities_section(
        self,
        title: str,
        opportunities: List[Dict[str, Any]]
    ) -> 'EmailBuilder':
        """Add a section of opportunities."""
        self.sections.append(f'''
        <div class="section">
            <h2 class="section-title">{html.escape(title)}</h2>
        ''')
        
        for opp in opportunities:
            self.add_opportunity(
                title=opp.get('title', 'Untitled'),
                url=opp.get('url', '#'),
                category=opp.get('category', ''),
                location=opp.get('location', ''),
                deadline=opp.get('deadline', ''),
                description=opp.get('description', '')
            )
        
        self.sections.append('</div>')
        return self
    
    def add_stats(self, stats: Dict[str, Any]) -> 'EmailBuilder':
        """Add statistics grid."""
        stat_cards = []
        for label, value in stats.items():
            stat_cards.append(f'''
            <div class="stat-card">
                <div class="stat-value">{html.escape(str(value))}</div>
                <div class="stat-label">{html.escape(label)}</div>
            </div>
            ''')
        
        self.sections.append(f'''
        <div class="stats-grid">
            {''.join(stat_cards)}
        </div>
        ''')
        return self
    
    def add_cta_button(self, text: str, url: str) -> 'EmailBuilder':
        """Add call-to-action button."""
        self.sections.append(f'''
        <div style="text-align: center; margin: 20px 0;">
            <a href="{html.escape(url)}" class="cta-button">{html.escape(text)}</a>
        </div>
        ''')
        return self
    
    def add_highlight(self, text: str) -> 'EmailBuilder':
        """Add highlighted box."""
        self.sections.append(f'''
        <div class="highlight-box">
            {html.escape(text)}
        </div>
        ''')
        return self
    
    def add_divider(self) -> 'EmailBuilder':
        """Add horizontal divider."""
        self.sections.append('<div class="divider"></div>')
        return self
    
    def add_footer(
        self,
        unsubscribe_url: str = "#",
        website_url: str = "#"
    ) -> 'EmailBuilder':
        """Add email footer."""
        self.sections.append('</div>')  # Close content div
        self.sections.append(f'''
        <div class="footer">
            <p>You're receiving this because you signed up for Opportunity Connect.</p>
            <p style="margin-top: 10px;">
                <a href="{html.escape(website_url)}">Visit Website</a> · 
                <a href="{html.escape(unsubscribe_url)}">Unsubscribe</a>
            </p>
            <p style="margin-top: 15px; font-size: 11px;">
                © {datetime.now().year} Opportunity Connect. Helping refugees find opportunities.
            </p>
        </div>
        ''')
        return self
    
    def build(self) -> str:
        """Build and return the complete HTML email."""
        content = '\n'.join(self.sections)
        return BASE_TEMPLATE.format(title=self.title, content=content)
    
    def reset(self) -> 'EmailBuilder':
        """Reset builder for reuse."""
        self.sections = []
        self.title = "Opportunity Connect"
        return self


# ============================================
# PRE-BUILT TEMPLATES
# ============================================

class EmailTemplates:
    """Pre-built email templates."""
    
    @staticmethod
    def welcome_email(user_name: str, preferences: List[str]) -> str:
        """Generate welcome email for new users."""
        builder = EmailBuilder()
        
        return (builder
            .set_title("Welcome to Opportunity Connect")
            .add_header(
                "Welcome to Opportunity Connect! 🎉",
                "Your journey to new opportunities starts here"
            )
            .add_greeting(user_name)
            .add_text(
                "Thank you for joining Opportunity Connect! We're excited to help you "
                "discover opportunities that match your interests and goals."
            )
            .add_highlight(
                f"Your interests: {', '.join(preferences)}"
            )
            .add_text(
                "We'll send you personalized updates about jobs, scholarships, training "
                "programs, and other opportunities relevant to refugees and newcomers."
            )
            .add_divider()
            .add_text("Here's what you can expect from us:")
            .add_text("✅ Curated opportunities matching your preferences")
            .add_text("✅ Regular updates based on your chosen frequency")
            .add_text("✅ Easy access to resources and support")
            .add_cta_button("Browse Opportunities", "https://opportunityconnect.org/browse")
            .add_footer()
            .build()
        )
    
    @staticmethod
    def daily_digest(
        user_name: str,
        opportunities: List[Dict[str, Any]],
        stats: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate daily opportunity digest email."""
        builder = EmailBuilder()
        
        builder.set_title("Your Daily Opportunities")
        builder.add_header(
            "Your Daily Opportunities 📬",
            f"{len(opportunities)} new opportunities for you"
        )
        builder.add_greeting(user_name)
        builder.add_text(
            f"Here are {len(opportunities)} new opportunities we found for you today. "
            "Click on any title to learn more and apply."
        )
        
        if stats:
            builder.add_stats(stats)
        
        # Group opportunities by category
        by_category: Dict[str, List] = {}
        for opp in opportunities:
            cat = opp.get('category', 'Other').title()
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(opp)
        
        for category, opps in by_category.items():
            builder.add_opportunities_section(f"{category} Opportunities", opps)
        
        builder.add_divider()
        builder.add_text(
            "Don't see what you're looking for? Update your preferences or browse all opportunities."
        )
        builder.add_cta_button("View All Opportunities", "https://opportunityconnect.org/browse")
        builder.add_footer()
        
        return builder.build()
    
    @staticmethod
    def weekly_digest(
        user_name: str,
        opportunities: List[Dict[str, Any]],
        weekly_stats: Dict[str, Any]
    ) -> str:
        """Generate weekly opportunity digest email."""
        builder = EmailBuilder()
        
        return (builder
            .set_title("Your Weekly Opportunities")
            .add_header(
                "Your Weekly Roundup 📊",
                f"Week of {datetime.now().strftime('%B %d, %Y')}"
            )
            .add_greeting(user_name)
            .add_text(
                "Here's your weekly summary of opportunities and what's been happening "
                "in the Opportunity Connect community."
            )
            .add_stats(weekly_stats)
            .add_opportunities_section("Top Opportunities This Week", opportunities[:10])
            .add_divider()
            .add_highlight(
                "💡 Pro tip: The earlier you apply, the better your chances! "
                "Many opportunities close quickly."
            )
            .add_cta_button("Browse All Opportunities", "https://opportunityconnect.org/browse")
            .add_footer()
            .build()
        )
    
    @staticmethod
    def opportunity_alert(
        user_name: str,
        opportunity: Dict[str, Any]
    ) -> str:
        """Generate single opportunity alert email."""
        builder = EmailBuilder()
        
        return (builder
            .set_title(f"New Opportunity: {opportunity.get('title', 'Check This Out!')}")
            .add_header(
                "🔔 New Opportunity Alert!",
                "We found something perfect for you"
            )
            .add_greeting(user_name)
            .add_text(
                "We found an opportunity that matches your interests perfectly. "
                "Don't miss out - check it out below!"
            )
            .add_opportunity(
                title=opportunity.get('title', ''),
                url=opportunity.get('url', '#'),
                category=opportunity.get('category', ''),
                location=opportunity.get('location', ''),
                deadline=opportunity.get('deadline', ''),
                description=opportunity.get('description', '')
            )
            .add_cta_button("Apply Now", opportunity.get('url', '#'))
            .add_divider()
            .add_text("Want more opportunities like this? Make sure your preferences are up to date.")
            .add_footer()
            .build()
        )
    
    @staticmethod
    def password_reset(user_name: str, reset_url: str) -> str:
        """Generate password reset email."""
        builder = EmailBuilder()
        
        return (builder
            .set_title("Reset Your Password")
            .add_header(
                "Password Reset Request",
                "Secure your account"
            )
            .add_greeting(user_name)
            .add_text(
                "We received a request to reset your password. If you didn't make this "
                "request, you can safely ignore this email."
            )
            .add_text("Click the button below to reset your password:")
            .add_cta_button("Reset Password", reset_url)
            .add_divider()
            .add_text(
                "This link will expire in 24 hours. If you need a new link, please "
                "request another password reset."
            )
            .add_footer()
            .build()
        )
    
    @staticmethod
    def subscription_confirmed(
        user_name: str,
        frequency: str,
        preferences: List[str]
    ) -> str:
        """Generate subscription confirmation email."""
        builder = EmailBuilder()
        
        return (builder
            .set_title("Subscription Confirmed")
            .add_header(
                "You're All Set! ✅",
                "Your preferences have been saved"
            )
            .add_greeting(user_name)
            .add_text("Great news! Your subscription preferences have been confirmed.")
            .add_stats({
                "Frequency": frequency.title(),
                "Categories": len(preferences),
                "Status": "Active"
            })
            .add_highlight(
                f"Interests: {', '.join(preferences)}"
            )
            .add_text(
                f"You'll receive {frequency} updates about opportunities matching your interests. "
                "You can update your preferences anytime."
            )
            .add_cta_button("Manage Preferences", "https://opportunityconnect.org/settings")
            .add_footer()
            .build()
        )


# ============================================
# UTILITY FUNCTIONS
# ============================================

def render_plain_text(html_content: str) -> str:
    """Convert HTML email to plain text."""
    import re
    
    # Remove style and script tags
    text = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL)
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
    
    # Replace common elements
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'<p[^>]*>', '\n\n', text)
    text = re.sub(r'</p>', '', text)
    text = re.sub(r'<div[^>]*>', '\n', text)
    text = re.sub(r'</div>', '', text)
    text = re.sub(r'<h[1-6][^>]*>', '\n\n', text)
    text = re.sub(r'</h[1-6]>', '\n', text)
    
    # Extract links
    text = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>([^<]*)</a>', r'\2 (\1)', text)
    
    # Remove remaining tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Decode HTML entities
    text = html.unescape(text)
    
    # Clean up whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' +', ' ', text)
    
    return text.strip()


def preview_email(template_html: str, output_path: str = None):
    """Preview email in browser or save to file."""
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(template_html)
        print(f"Email preview saved to: {output_path}")
    else:
        import tempfile
        import webbrowser
        
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.html',
            delete=False,
            encoding='utf-8'
        ) as f:
            f.write(template_html)
            temp_path = f.name
        
        webbrowser.open(f'file://{temp_path}')


# ============================================
# CLI INTERFACE
# ============================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Email Template Generator")
    parser.add_argument(
        "template",
        choices=["welcome", "daily", "weekly", "alert"],
        help="Template type to generate"
    )
    parser.add_argument("--preview", "-p", action="store_true", help="Preview in browser")
    parser.add_argument("--output", "-o", help="Save to file")
    
    args = parser.parse_args()
    
    # Sample data
    sample_opps = [
        {
            "title": "Software Developer - Entry Level",
            "url": "https://example.com/job/1",
            "category": "job",
            "location": "New York, NY",
            "deadline": "Dec 31, 2025",
            "description": "Great opportunity for refugee software developers"
        },
        {
            "title": "Full Scholarship for Graduate Studies",
            "url": "https://example.com/scholarship/1",
            "category": "scholarship",
            "location": "Boston, MA",
            "description": "Covers tuition and living expenses"
        }
    ]
    
    if args.template == "welcome":
        html = EmailTemplates.welcome_email("John", ["Job", "Scholarship", "Training"])
    elif args.template == "daily":
        html = EmailTemplates.daily_digest("John", sample_opps, {"New": 5, "Jobs": 3, "Scholarships": 2})
    elif args.template == "weekly":
        html = EmailTemplates.weekly_digest("John", sample_opps, {"Total": 25, "Applied": 3, "Saved": 8})
    elif args.template == "alert":
        html = EmailTemplates.opportunity_alert("John", sample_opps[0])
    
    if args.preview or args.output:
        preview_email(html, args.output)
    else:
        print(html)
