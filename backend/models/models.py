"""
Data Models Module for Opportunity Connect
Defines data classes, validation schemas, and business logic models.
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Union
from enum import Enum
import json
import re
import hashlib


# ============================================
# ENUMS
# ============================================

class UserStatus(Enum):
    """User account status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"


class NotificationFrequency(Enum):
    """Email notification frequency options."""
    DAILY = "daily"
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    MONTHLY = "monthly"
    NONE = "none"


class OpportunityCategory(Enum):
    """Opportunity categories."""
    JOB = "job"
    EDUCATION = "education"
    SCHOLARSHIP = "scholarship"
    TRAINING = "training"
    INTERNSHIP = "internship"
    MENTORSHIP = "mentorship"
    HOUSING = "housing"
    LEGAL = "legal"
    HEALTHCARE = "healthcare"
    LANGUAGE = "language"
    FINANCIAL = "financial"
    COMMUNITY = "community"
    GENERAL = "general"


class OpportunityStatus(Enum):
    """Opportunity status."""
    ACTIVE = "active"
    EXPIRED = "expired"
    CLOSED = "closed"
    DRAFT = "draft"


class ApplicationStatus(Enum):
    """User application status."""
    SAVED = "saved"
    CLICKED = "clicked"
    APPLIED = "applied"
    INTERVIEWING = "interviewing"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class EventType(Enum):
    """Analytics event types."""
    USER_REGISTERED = "user_registered"
    USER_LOGIN = "user_login"
    USER_UPDATED = "user_updated"
    USER_DEACTIVATED = "user_deactivated"
    OPPORTUNITY_VIEWED = "opportunity_viewed"
    OPPORTUNITY_CLICKED = "opportunity_clicked"
    OPPORTUNITY_SAVED = "opportunity_saved"
    OPPORTUNITY_APPLIED = "opportunity_applied"
    OPPORTUNITY_SHARED = "opportunity_shared"
    EMAIL_SENT = "email_sent"
    EMAIL_OPENED = "email_opened"
    EMAIL_CLICKED = "email_clicked"
    SEARCH_PERFORMED = "search_performed"
    RECOMMENDATION_GENERATED = "recommendation_generated"
    SCRAPER_RUN = "scraper_run"
    ERROR_OCCURRED = "error_occurred"


class ScraperStatus(Enum):
    """Scraper run status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ============================================
# BASE MODELS
# ============================================

@dataclass
class BaseModel:
    """Base model with common functionality."""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert model to JSON string."""
        return json.dumps(self.to_dict(), default=str)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BaseModel':
        """Create model from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


# ============================================
# USER MODELS
# ============================================

@dataclass
class UserPreferences(BaseModel):
    """User preference settings."""
    categories: List[str] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    min_salary: Optional[int] = None
    max_commute_miles: Optional[int] = None
    remote_only: bool = False
    languages: List[str] = field(default_factory=lambda: ["english"])
    
    def matches_opportunity(self, opportunity: 'Opportunity') -> float:
        """Calculate match score with an opportunity (0-1)."""
        score = 0.0
        max_score = 0.0
        
        # Category match
        if self.categories:
            max_score += 1.0
            if opportunity.category in self.categories:
                score += 1.0
        
        # Location match
        if self.locations and opportunity.location:
            max_score += 1.0
            opp_location = opportunity.location.lower()
            for loc in self.locations:
                if loc.lower() in opp_location:
                    score += 1.0
                    break
        
        # Keyword match
        if self.keywords:
            max_score += 1.0
            opp_text = f"{opportunity.title} {opportunity.description}".lower()
            matched_keywords = sum(1 for kw in self.keywords if kw.lower() in opp_text)
            if matched_keywords > 0:
                score += min(matched_keywords / len(self.keywords), 1.0)
        
        # Remote preference
        if self.remote_only:
            max_score += 0.5
            if opportunity.is_remote:
                score += 0.5
        
        return score / max_score if max_score > 0 else 0.5


@dataclass
class UserProfile(BaseModel):
    """Extended user profile information."""
    user_id: int
    bio: str = ""
    skills: List[str] = field(default_factory=list)
    experience_years: int = 0
    education_level: str = ""
    certifications: List[str] = field(default_factory=list)
    languages_spoken: List[str] = field(default_factory=list)
    work_authorization: str = ""
    resume_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    availability_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class User(BaseModel):
    """User model with full details."""
    id: Optional[int] = None
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    password_hash: str = ""
    country: str = ""
    phone: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    status: UserStatus = UserStatus.ACTIVE
    notification_frequency: NotificationFrequency = NotificationFrequency.WEEKLY
    preferences: UserPreferences = field(default_factory=UserPreferences)
    profile: Optional[UserProfile] = None
    email_verified: bool = False
    last_login: Optional[datetime] = None
    login_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}".strip()
    
    @property
    def is_active(self) -> bool:
        """Check if user is active."""
        return self.status == UserStatus.ACTIVE
    
    def set_password(self, password: str):
        """Hash and set password."""
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def check_password(self, password: str) -> bool:
        """Verify password."""
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()
    
    def validate(self) -> List[str]:
        """Validate user data. Returns list of errors."""
        errors = []
        
        if not self.first_name:
            errors.append("First name is required")
        if not self.last_name:
            errors.append("Last name is required")
        if not self.email:
            errors.append("Email is required")
        elif not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', self.email):
            errors.append("Invalid email format")
        if not self.country:
            errors.append("Country is required")
        
        return errors


# ============================================
# OPPORTUNITY MODELS
# ============================================

@dataclass
class OpportunityRequirements(BaseModel):
    """Requirements for an opportunity."""
    education: List[str] = field(default_factory=list)
    experience_years: int = 0
    skills: List[str] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    work_authorization: List[str] = field(default_factory=list)
    other: List[str] = field(default_factory=list)


@dataclass
class OpportunityCompensation(BaseModel):
    """Compensation details for an opportunity."""
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str = "USD"
    salary_period: str = "yearly"  # yearly, monthly, hourly
    benefits: List[str] = field(default_factory=list)
    is_paid: bool = True


@dataclass
class Opportunity(BaseModel):
    """Opportunity model with full details."""
    id: Optional[int] = None
    title: str = ""
    description: str = ""
    url: str = ""
    source: str = ""
    source_id: str = ""
    category: str = OpportunityCategory.GENERAL.value
    subcategory: str = ""
    organization: str = ""
    location: str = ""
    city: str = ""
    state: str = ""
    country: str = ""
    is_remote: bool = False
    is_hybrid: bool = False
    status: OpportunityStatus = OpportunityStatus.ACTIVE
    requirements: OpportunityRequirements = field(default_factory=OpportunityRequirements)
    compensation: OpportunityCompensation = field(default_factory=OpportunityCompensation)
    application_url: str = ""
    application_email: str = ""
    application_deadline: Optional[datetime] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    posted_date: Optional[datetime] = None
    scraped_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    view_count: int = 0
    click_count: int = 0
    apply_count: int = 0
    relevance_score: float = 0.0
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_expired(self) -> bool:
        """Check if opportunity has expired."""
        if self.application_deadline:
            return datetime.now() > self.application_deadline
        return self.status == OpportunityStatus.EXPIRED
    
    @property
    def days_until_deadline(self) -> Optional[int]:
        """Get days until application deadline."""
        if self.application_deadline:
            delta = self.application_deadline - datetime.now()
            return max(0, delta.days)
        return None
    
    @property
    def salary_range(self) -> str:
        """Get formatted salary range."""
        comp = self.compensation
        if comp.salary_min and comp.salary_max:
            return f"${comp.salary_min:,} - ${comp.salary_max:,} {comp.salary_period}"
        elif comp.salary_min:
            return f"${comp.salary_min:,}+ {comp.salary_period}"
        elif comp.salary_max:
            return f"Up to ${comp.salary_max:,} {comp.salary_period}"
        return "Not specified"
    
    def validate(self) -> List[str]:
        """Validate opportunity data."""
        errors = []
        
        if not self.title:
            errors.append("Title is required")
        if not self.url:
            errors.append("URL is required")
        elif not re.match(r'^https?://', self.url):
            errors.append("Invalid URL format")
        if not self.source:
            errors.append("Source is required")
        
        return errors
    
    def generate_source_id(self) -> str:
        """Generate unique source ID from URL."""
        return hashlib.md5(self.url.encode()).hexdigest()[:16]


# ============================================
# APPLICATION TRACKING MODELS
# ============================================

@dataclass
class UserApplication(BaseModel):
    """Tracks user's application to an opportunity."""
    id: Optional[int] = None
    user_id: int = 0
    opportunity_id: int = 0
    status: ApplicationStatus = ApplicationStatus.SAVED
    notes: str = ""
    resume_version: str = ""
    cover_letter: str = ""
    applied_at: Optional[datetime] = None
    followed_up_at: Optional[datetime] = None
    response_received_at: Optional[datetime] = None
    interview_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def update_status(self, new_status: ApplicationStatus):
        """Update application status with timestamp."""
        self.status = new_status
        self.updated_at = datetime.now()
        
        if new_status == ApplicationStatus.APPLIED and not self.applied_at:
            self.applied_at = datetime.now()


@dataclass 
class SavedOpportunity(BaseModel):
    """User's saved/bookmarked opportunity."""
    id: Optional[int] = None
    user_id: int = 0
    opportunity_id: int = 0
    folder: str = "default"
    notes: str = ""
    reminder_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)


# ============================================
# ANALYTICS MODELS
# ============================================

@dataclass
class AnalyticsEvent(BaseModel):
    """Analytics event record."""
    id: Optional[int] = None
    event_type: EventType = EventType.OPPORTUNITY_VIEWED
    user_id: Optional[int] = None
    opportunity_id: Optional[int] = None
    session_id: str = ""
    ip_address: str = ""
    user_agent: str = ""
    referrer: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class UserEngagementMetrics(BaseModel):
    """Aggregated user engagement metrics."""
    user_id: int = 0
    total_logins: int = 0
    total_searches: int = 0
    total_views: int = 0
    total_clicks: int = 0
    total_saves: int = 0
    total_applications: int = 0
    avg_session_duration_minutes: float = 0.0
    last_active_at: Optional[datetime] = None
    engagement_score: float = 0.0
    
    def calculate_engagement_score(self) -> float:
        """Calculate overall engagement score (0-100)."""
        score = 0.0
        
        # Weight different activities
        score += min(self.total_logins * 2, 20)
        score += min(self.total_searches * 1, 10)
        score += min(self.total_views * 0.5, 15)
        score += min(self.total_clicks * 2, 20)
        score += min(self.total_saves * 3, 15)
        score += min(self.total_applications * 5, 20)
        
        self.engagement_score = min(score, 100)
        return self.engagement_score


@dataclass
class OpportunityMetrics(BaseModel):
    """Aggregated opportunity performance metrics."""
    opportunity_id: int = 0
    total_views: int = 0
    unique_views: int = 0
    total_clicks: int = 0
    total_saves: int = 0
    total_applications: int = 0
    avg_time_on_page_seconds: float = 0.0
    bounce_rate: float = 0.0
    conversion_rate: float = 0.0
    
    def calculate_conversion_rate(self) -> float:
        """Calculate click-to-apply conversion rate."""
        if self.total_clicks > 0:
            self.conversion_rate = (self.total_applications / self.total_clicks) * 100
        return self.conversion_rate


# ============================================
# EMAIL MODELS
# ============================================

@dataclass
class EmailTemplate(BaseModel):
    """Email template configuration."""
    id: Optional[int] = None
    name: str = ""
    subject: str = ""
    body_html: str = ""
    body_text: str = ""
    template_type: str = ""  # welcome, digest, alert, etc.
    variables: List[str] = field(default_factory=list)
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class EmailLog(BaseModel):
    """Email send log."""
    id: Optional[int] = None
    user_id: int = 0
    template_id: Optional[int] = None
    recipient_email: str = ""
    subject: str = ""
    opportunity_count: int = 0
    status: str = "pending"  # pending, sent, delivered, opened, clicked, bounced, failed
    opened_at: Optional[datetime] = None
    clicked_at: Optional[datetime] = None
    error_message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    sent_at: datetime = field(default_factory=datetime.now)


# ============================================
# SCRAPER MODELS
# ============================================

@dataclass
class ScraperSource(BaseModel):
    """Configuration for a scraper source."""
    id: Optional[int] = None
    name: str = ""
    url: str = ""
    scraper_type: str = "generic"  # generic, api, rss, custom
    config: Dict[str, Any] = field(default_factory=dict)
    selectors: Dict[str, str] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    rate_limit_seconds: int = 1
    is_active: bool = True
    last_scraped_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    failure_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ScraperRun(BaseModel):
    """Scraper execution record."""
    id: Optional[int] = None
    source_id: Optional[int] = None
    status: ScraperStatus = ScraperStatus.PENDING
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    pages_scraped: int = 0
    opportunities_found: int = 0
    opportunities_new: int = 0
    opportunities_updated: int = 0
    opportunities_skipped: int = 0
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def complete(self, status: ScraperStatus = ScraperStatus.COMPLETED):
        """Mark run as complete."""
        self.status = status
        self.completed_at = datetime.now()
        self.duration_seconds = (self.completed_at - self.started_at).total_seconds()


# ============================================
# NOTIFICATION MODELS
# ============================================

@dataclass
class Notification(BaseModel):
    """User notification."""
    id: Optional[int] = None
    user_id: int = 0
    title: str = ""
    message: str = ""
    notification_type: str = "info"  # info, success, warning, alert
    link: str = ""
    is_read: bool = False
    read_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    
    def mark_as_read(self):
        """Mark notification as read."""
        self.is_read = True
        self.read_at = datetime.now()


# ============================================
# REPORT MODELS
# ============================================

@dataclass
class ReportConfig(BaseModel):
    """Report configuration."""
    id: Optional[int] = None
    name: str = ""
    report_type: str = ""  # user_activity, opportunity_performance, engagement, etc.
    schedule: str = ""  # cron expression
    recipients: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)
    format: str = "pdf"  # pdf, csv, excel, json
    is_active: bool = True
    last_run_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ReportResult(BaseModel):
    """Generated report result."""
    id: Optional[int] = None
    config_id: int = 0
    file_path: str = ""
    file_size_bytes: int = 0
    row_count: int = 0
    generated_at: datetime = field(default_factory=datetime.now)
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# ============================================
# SEARCH MODELS
# ============================================

@dataclass
class SearchQuery(BaseModel):
    """Search query parameters."""
    query: str = ""
    categories: List[str] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)
    remote_only: bool = False
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    posted_within_days: Optional[int] = None
    sort_by: str = "relevance"  # relevance, date, salary
    sort_order: str = "desc"
    page: int = 1
    per_page: int = 20
    
    def to_cache_key(self) -> str:
        """Generate cache key for this query."""
        key_data = f"{self.query}:{self.categories}:{self.locations}:{self.remote_only}"
        key_data += f":{self.salary_min}:{self.salary_max}:{self.posted_within_days}"
        key_data += f":{self.sort_by}:{self.sort_order}:{self.page}:{self.per_page}"
        return hashlib.md5(key_data.encode()).hexdigest()


@dataclass
class SearchResult(BaseModel):
    """Search result container."""
    query: SearchQuery = field(default_factory=SearchQuery)
    opportunities: List[Opportunity] = field(default_factory=list)
    total_count: int = 0
    page: int = 1
    per_page: int = 20
    total_pages: int = 0
    search_time_ms: float = 0.0
    facets: Dict[str, Dict[str, int]] = field(default_factory=dict)
    
    def calculate_pagination(self):
        """Calculate pagination values."""
        self.total_pages = (self.total_count + self.per_page - 1) // self.per_page


# ============================================
# API RESPONSE MODELS
# ============================================

@dataclass
class APIResponse(BaseModel):
    """Standard API response wrapper."""
    success: bool = True
    data: Any = None
    message: str = ""
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    @classmethod
    def success_response(cls, data: Any, message: str = "") -> 'APIResponse':
        """Create success response."""
        return cls(success=True, data=data, message=message)
    
    @classmethod
    def error_response(cls, errors: List[str], message: str = "An error occurred") -> 'APIResponse':
        """Create error response."""
        return cls(success=False, errors=errors, message=message)


@dataclass
class PaginatedResponse(BaseModel):
    """Paginated API response."""
    items: List[Any] = field(default_factory=list)
    total: int = 0
    page: int = 1
    per_page: int = 20
    pages: int = 0
    has_next: bool = False
    has_prev: bool = False
    
    def calculate(self):
        """Calculate pagination metadata."""
        self.pages = (self.total + self.per_page - 1) // self.per_page
        self.has_next = self.page < self.pages
        self.has_prev = self.page > 1


# ============================================
# FACTORY FUNCTIONS
# ============================================

def create_user(
    email: str,
    first_name: str,
    last_name: str,
    country: str,
    password: str = None,
    **kwargs
) -> User:
    """Factory function to create a new user."""
    user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        country=country,
        **kwargs
    )
    if password:
        user.set_password(password)
    return user


def create_opportunity(
    title: str,
    url: str,
    source: str,
    category: str = "general",
    **kwargs
) -> Opportunity:
    """Factory function to create a new opportunity."""
    opp = Opportunity(
        title=title,
        url=url,
        source=source,
        category=category,
        **kwargs
    )
    opp.source_id = opp.generate_source_id()
    return opp


# ============================================
# MODEL REGISTRY
# ============================================

MODEL_REGISTRY = {
    "user": User,
    "user_preferences": UserPreferences,
    "user_profile": UserProfile,
    "opportunity": Opportunity,
    "opportunity_requirements": OpportunityRequirements,
    "opportunity_compensation": OpportunityCompensation,
    "user_application": UserApplication,
    "saved_opportunity": SavedOpportunity,
    "analytics_event": AnalyticsEvent,
    "email_log": EmailLog,
    "scraper_source": ScraperSource,
    "scraper_run": ScraperRun,
    "notification": Notification,
    "search_query": SearchQuery,
    "search_result": SearchResult,
}


def get_model_class(model_name: str) -> type:
    """Get model class by name."""
    return MODEL_REGISTRY.get(model_name.lower())
