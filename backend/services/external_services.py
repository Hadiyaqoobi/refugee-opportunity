"""
External Services Module for Opportunity Connect
Handles integrations with external APIs and services.
"""
import requests
import json
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from abc import ABC, abstractmethod
import hashlib
import hmac
from urllib.parse import urlencode, quote_plus

logger = logging.getLogger(__name__)


# ============================================
# BASE SERVICE CLASS
# ============================================

class BaseService(ABC):
    """Base class for external service integrations."""
    
    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.rate_limit_remaining = None
        self.rate_limit_reset = None
        self.request_count = 0
        self.last_request_time = None
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Dict = None,
        data: Dict = None,
        headers: Dict = None,
        timeout: int = 30
    ) -> requests.Response:
        """Make HTTP request with error handling."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        default_headers = self._get_default_headers()
        if headers:
            default_headers.update(headers)
        
        try:
            self.last_request_time = datetime.now()
            self.request_count += 1
            
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=data,
                headers=default_headers,
                timeout=timeout
            )
            
            self._update_rate_limits(response)
            response.raise_for_status()
            
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers for requests."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "OpportunityConnect/1.0"
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
    
    def _update_rate_limits(self, response: requests.Response):
        """Update rate limit info from response headers."""
        if "X-RateLimit-Remaining" in response.headers:
            self.rate_limit_remaining = int(response.headers["X-RateLimit-Remaining"])
        if "X-RateLimit-Reset" in response.headers:
            self.rate_limit_reset = int(response.headers["X-RateLimit-Reset"])
    
    def is_rate_limited(self) -> bool:
        """Check if we're rate limited."""
        return self.rate_limit_remaining is not None and self.rate_limit_remaining <= 0
    
    @abstractmethod
    def health_check(self) -> bool:
        """Check if service is available."""
        pass


# ============================================
# JOB BOARD INTEGRATIONS
# ============================================

class IndeedService(BaseService):
    """Indeed job search API integration."""
    
    def __init__(self, publisher_id: str):
        super().__init__(base_url="https://api.indeed.com/ads")
        self.publisher_id = publisher_id
    
    def search_jobs(
        self,
        query: str,
        location: str = "",
        job_type: str = "",
        salary: str = "",
        start: int = 0,
        limit: int = 25
    ) -> List[Dict]:
        """Search for jobs on Indeed."""
        params = {
            "publisher": self.publisher_id,
            "q": query,
            "l": location,
            "jt": job_type,
            "salary": salary,
            "start": start,
            "limit": limit,
            "format": "json",
            "v": "2"
        }
        
        response = self._make_request("GET", "apisearch", params=params)
        data = response.json()
        
        return self._parse_jobs(data.get("results", []))
    
    def _parse_jobs(self, jobs: List[Dict]) -> List[Dict]:
        """Parse Indeed job results to standard format."""
        parsed = []
        for job in jobs:
            parsed.append({
                "title": job.get("jobtitle", ""),
                "company": job.get("company", ""),
                "location": job.get("formattedLocation", ""),
                "description": job.get("snippet", ""),
                "url": job.get("url", ""),
                "posted_date": job.get("date", ""),
                "source": "indeed",
                "source_id": job.get("jobkey", ""),
                "salary": job.get("formattedRelativeTime", "")
            })
        return parsed
    
    def health_check(self) -> bool:
        try:
            self.search_jobs("test", limit=1)
            return True
        except Exception:
            return False


class LinkedInService(BaseService):
    """LinkedIn jobs API integration."""
    
    def __init__(self, client_id: str, client_secret: str):
        super().__init__(base_url="https://api.linkedin.com/v2")
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = None
        self.token_expires_at = None
    
    def authenticate(self) -> bool:
        """Authenticate with LinkedIn OAuth."""
        auth_url = "https://www.linkedin.com/oauth/v2/accessToken"
        
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        
        response = requests.post(auth_url, data=data)
        
        if response.status_code == 200:
            token_data = response.json()
            self.access_token = token_data.get("access_token")
            expires_in = token_data.get("expires_in", 3600)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
            return True
        
        return False
    
    def search_jobs(
        self,
        keywords: str,
        location: str = "",
        start: int = 0,
        count: int = 25
    ) -> List[Dict]:
        """Search LinkedIn jobs."""
        if not self.access_token or datetime.now() >= self.token_expires_at:
            self.authenticate()
        
        params = {
            "keywords": keywords,
            "location": location,
            "start": start,
            "count": count
        }
        
        headers = {"Authorization": f"Bearer {self.access_token}"}
        response = self._make_request("GET", "jobSearch", params=params, headers=headers)
        
        return response.json().get("elements", [])
    
    def health_check(self) -> bool:
        return self.authenticate()


class USAJobsService(BaseService):
    """USA Jobs (federal government) API integration."""
    
    def __init__(self, api_key: str, user_agent: str):
        super().__init__(
            api_key=api_key,
            base_url="https://data.usajobs.gov/api"
        )
        self.user_agent = user_agent
    
    def _get_default_headers(self) -> Dict[str, str]:
        return {
            "Authorization-Key": self.api_key,
            "User-Agent": self.user_agent,
            "Host": "data.usajobs.gov"
        }
    
    def search_jobs(
        self,
        keyword: str = "",
        location: str = "",
        page: int = 1,
        results_per_page: int = 25
    ) -> Dict:
        """Search USA Jobs listings."""
        params = {
            "Keyword": keyword,
            "LocationName": location,
            "Page": page,
            "ResultsPerPage": results_per_page
        }
        
        response = self._make_request("GET", "search", params=params)
        data = response.json()
        
        return {
            "jobs": self._parse_jobs(data),
            "total": data.get("SearchResult", {}).get("SearchResultCountAll", 0)
        }
    
    def _parse_jobs(self, data: Dict) -> List[Dict]:
        """Parse USA Jobs results."""
        jobs = []
        items = data.get("SearchResult", {}).get("SearchResultItems", [])
        
        for item in items:
            job = item.get("MatchedObjectDescriptor", {})
            jobs.append({
                "title": job.get("PositionTitle", ""),
                "organization": job.get("OrganizationName", ""),
                "location": job.get("PositionLocationDisplay", ""),
                "description": job.get("UserArea", {}).get("Details", {}).get("JobSummary", ""),
                "url": job.get("PositionURI", ""),
                "salary_min": job.get("PositionRemuneration", [{}])[0].get("MinimumRange", ""),
                "salary_max": job.get("PositionRemuneration", [{}])[0].get("MaximumRange", ""),
                "posted_date": job.get("PublicationStartDate", ""),
                "closing_date": job.get("ApplicationCloseDate", ""),
                "source": "usajobs",
                "source_id": job.get("PositionID", "")
            })
        
        return jobs
    
    def health_check(self) -> bool:
        try:
            result = self.search_jobs(keyword="test", results_per_page=1)
            return "jobs" in result
        except Exception:
            return False


# ============================================
# SCHOLARSHIP & EDUCATION SERVICES
# ============================================

class ScholarshipsComService(BaseService):
    """Scholarships.com API integration."""
    
    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            base_url="https://api.scholarships.com/v1"
        )
    
    def search_scholarships(
        self,
        keyword: str = "",
        degree_level: str = "",
        field_of_study: str = "",
        page: int = 1,
        per_page: int = 25
    ) -> List[Dict]:
        """Search scholarships."""
        params = {
            "q": keyword,
            "degree": degree_level,
            "field": field_of_study,
            "page": page,
            "limit": per_page
        }
        
        response = self._make_request("GET", "scholarships/search", params=params)
        return response.json().get("scholarships", [])
    
    def get_scholarship(self, scholarship_id: str) -> Dict:
        """Get scholarship details."""
        response = self._make_request("GET", f"scholarships/{scholarship_id}")
        return response.json()
    
    def health_check(self) -> bool:
        try:
            self.search_scholarships(keyword="test", per_page=1)
            return True
        except Exception:
            return False


# ============================================
# REFUGEE ORGANIZATION SERVICES
# ============================================

class UNHCRService(BaseService):
    """UNHCR (UN Refugee Agency) API integration."""
    
    def __init__(self, api_key: str = None):
        super().__init__(
            api_key=api_key,
            base_url="https://api.unhcr.org/population/v1"
        )
    
    def get_refugee_statistics(
        self,
        year: int = None,
        country_of_origin: str = None,
        country_of_asylum: str = None
    ) -> Dict:
        """Get refugee population statistics."""
        params = {}
        if year:
            params["year"] = year
        if country_of_origin:
            params["coo"] = country_of_origin
        if country_of_asylum:
            params["coa"] = country_of_asylum
        
        response = self._make_request("GET", "population", params=params)
        return response.json()
    
    def get_countries(self) -> List[Dict]:
        """Get list of countries."""
        response = self._make_request("GET", "countries")
        return response.json().get("items", [])
    
    def health_check(self) -> bool:
        try:
            self.get_countries()
            return True
        except Exception:
            return False


class IRCService(BaseService):
    """International Rescue Committee integration."""
    
    def __init__(self):
        super().__init__(base_url="https://www.rescue.org")
    
    def get_programs(self, location: str = "") -> List[Dict]:
        """Get IRC programs and services."""
        # IRC doesn't have a public API, this would scrape their site
        # Placeholder implementation
        return []
    
    def get_locations(self) -> List[Dict]:
        """Get IRC office locations."""
        return []
    
    def health_check(self) -> bool:
        try:
            response = self.session.get(self.base_url, timeout=10)
            return response.status_code == 200
        except Exception:
            return False


# ============================================
# EMAIL SERVICES
# ============================================

class SendGridService(BaseService):
    """SendGrid email service integration."""
    
    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            base_url="https://api.sendgrid.com/v3"
        )
    
    def send_email(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str = "",
        template_id: str = None,
        dynamic_data: Dict = None
    ) -> Dict:
        """Send email via SendGrid."""
        data = {
            "personalizations": [{
                "to": [{"email": to_email}],
                "dynamic_template_data": dynamic_data or {}
            }],
            "from": {"email": from_email},
            "subject": subject,
            "content": [
                {"type": "text/plain", "value": text_content or html_content},
                {"type": "text/html", "value": html_content}
            ]
        }
        
        if template_id:
            data["template_id"] = template_id
        
        response = self._make_request("POST", "mail/send", data=data)
        
        return {
            "success": response.status_code == 202,
            "message_id": response.headers.get("X-Message-Id")
        }
    
    def send_bulk_email(
        self,
        recipients: List[Dict],
        from_email: str,
        subject: str,
        html_content: str
    ) -> Dict:
        """Send bulk emails."""
        personalizations = []
        for recipient in recipients:
            personalizations.append({
                "to": [{"email": recipient["email"]}],
                "dynamic_template_data": recipient.get("data", {})
            })
        
        data = {
            "personalizations": personalizations,
            "from": {"email": from_email},
            "subject": subject,
            "content": [{"type": "text/html", "value": html_content}]
        }
        
        response = self._make_request("POST", "mail/send", data=data)
        
        return {"success": response.status_code == 202}
    
    def get_stats(self, start_date: str, end_date: str) -> Dict:
        """Get email statistics."""
        params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        response = self._make_request("GET", "stats", params=params)
        return response.json()
    
    def health_check(self) -> bool:
        try:
            response = self._make_request("GET", "user/profile")
            return response.status_code == 200
        except Exception:
            return False


class MailgunService(BaseService):
    """Mailgun email service integration."""
    
    def __init__(self, api_key: str, domain: str):
        super().__init__(
            api_key=api_key,
            base_url=f"https://api.mailgun.net/v3/{domain}"
        )
        self.domain = domain
    
    def _get_default_headers(self) -> Dict[str, str]:
        return {}  # Mailgun uses basic auth
    
    def send_email(
        self,
        to_email: str,
        from_email: str,
        subject: str,
        html_content: str,
        text_content: str = ""
    ) -> Dict:
        """Send email via Mailgun."""
        data = {
            "from": from_email,
            "to": to_email,
            "subject": subject,
            "html": html_content,
            "text": text_content or html_content
        }
        
        response = requests.post(
            f"{self.base_url}/messages",
            auth=("api", self.api_key),
            data=data
        )
        
        return {
            "success": response.status_code == 200,
            "message_id": response.json().get("id")
        }
    
    def health_check(self) -> bool:
        try:
            response = requests.get(
                f"https://api.mailgun.net/v3/domains/{self.domain}",
                auth=("api", self.api_key)
            )
            return response.status_code == 200
        except Exception:
            return False


# ============================================
# ANALYTICS SERVICES
# ============================================

class GoogleAnalyticsService(BaseService):
    """Google Analytics integration."""
    
    def __init__(self, tracking_id: str, api_secret: str):
        super().__init__(base_url="https://www.google-analytics.com")
        self.tracking_id = tracking_id
        self.api_secret = api_secret
    
    def track_event(
        self,
        client_id: str,
        event_name: str,
        event_params: Dict = None
    ) -> bool:
        """Track an event in Google Analytics."""
        data = {
            "client_id": client_id,
            "events": [{
                "name": event_name,
                "params": event_params or {}
            }]
        }
        
        params = {
            "measurement_id": self.tracking_id,
            "api_secret": self.api_secret
        }
        
        response = self._make_request(
            "POST",
            "mp/collect",
            params=params,
            data=data
        )
        
        return response.status_code == 204
    
    def track_page_view(
        self,
        client_id: str,
        page_path: str,
        page_title: str = ""
    ) -> bool:
        """Track page view."""
        return self.track_event(
            client_id=client_id,
            event_name="page_view",
            event_params={
                "page_path": page_path,
                "page_title": page_title
            }
        )
    
    def health_check(self) -> bool:
        return True  # GA4 doesn't have a health endpoint


# ============================================
# GEOLOCATION SERVICES
# ============================================

class GeocodingService(BaseService):
    """Geocoding service for location lookup."""
    
    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            base_url="https://maps.googleapis.com/maps/api"
        )
    
    def geocode(self, address: str) -> Optional[Dict]:
        """Convert address to coordinates."""
        params = {
            "address": address,
            "key": self.api_key
        }
        
        response = self._make_request("GET", "geocode/json", params=params)
        data = response.json()
        
        if data.get("status") == "OK" and data.get("results"):
            result = data["results"][0]
            location = result["geometry"]["location"]
            return {
                "lat": location["lat"],
                "lng": location["lng"],
                "formatted_address": result["formatted_address"],
                "place_id": result["place_id"]
            }
        
        return None
    
    def reverse_geocode(self, lat: float, lng: float) -> Optional[Dict]:
        """Convert coordinates to address."""
        params = {
            "latlng": f"{lat},{lng}",
            "key": self.api_key
        }
        
        response = self._make_request("GET", "geocode/json", params=params)
        data = response.json()
        
        if data.get("status") == "OK" and data.get("results"):
            result = data["results"][0]
            return {
                "formatted_address": result["formatted_address"],
                "place_id": result["place_id"],
                "address_components": result["address_components"]
            }
        
        return None
    
    def health_check(self) -> bool:
        try:
            result = self.geocode("New York, NY")
            return result is not None
        except Exception:
            return False


# ============================================
# SERVICE REGISTRY
# ============================================

class ServiceRegistry:
    """Registry for managing external services."""
    
    def __init__(self):
        self.services: Dict[str, BaseService] = {}
        self.health_status: Dict[str, bool] = {}
        self.last_health_check: Optional[datetime] = None
    
    def register(self, name: str, service: BaseService):
        """Register a service."""
        self.services[name] = service
        logger.info(f"Registered service: {name}")
    
    def get(self, name: str) -> Optional[BaseService]:
        """Get a registered service."""
        return self.services.get(name)
    
    def check_health(self) -> Dict[str, bool]:
        """Check health of all services."""
        for name, service in self.services.items():
            try:
                self.health_status[name] = service.health_check()
            except Exception as e:
                logger.error(f"Health check failed for {name}: {e}")
                self.health_status[name] = False
        
        self.last_health_check = datetime.now()
        return self.health_status
    
    def get_healthy_services(self) -> List[str]:
        """Get list of healthy services."""
        return [name for name, healthy in self.health_status.items() if healthy]
    
    def get_status(self) -> Dict:
        """Get overall service status."""
        return {
            "services": self.health_status,
            "total": len(self.services),
            "healthy": len(self.get_healthy_services()),
            "last_check": self.last_health_check
        }


# Global service registry
service_registry = ServiceRegistry()


def init_services(config: Dict):
    """Initialize all services from config."""
    if config.get("sendgrid_api_key"):
        service_registry.register(
            "email",
            SendGridService(config["sendgrid_api_key"])
        )
    
    if config.get("usajobs_api_key"):
        service_registry.register(
            "usajobs",
            USAJobsService(
                config["usajobs_api_key"],
                config.get("usajobs_user_agent", "OpportunityConnect")
            )
        )
    
    if config.get("google_maps_api_key"):
        service_registry.register(
            "geocoding",
            GeocodingService(config["google_maps_api_key"])
        )
    
    logger.info(f"Initialized {len(service_registry.services)} services")
