"""
Utility Functions Module for Opportunity Connect
Common utility functions, helpers, and tools used across the application.
"""
import re
import hashlib
import secrets
import string
import json
import csv
import io
import gzip
import base64
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional, Union, Callable, TypeVar
from functools import wraps, lru_cache
from collections import defaultdict
import unicodedata
import logging
import time
import threading
from contextlib import contextmanager

logger = logging.getLogger(__name__)

T = TypeVar('T')


# ============================================
# STRING UTILITIES
# ============================================

def slugify(text: str, max_length: int = 100) -> str:
    """Convert text to URL-friendly slug."""
    # Normalize unicode
    text = unicodedata.normalize('NFKD', text)
    text = text.encode('ascii', 'ignore').decode('ascii')
    
    # Convert to lowercase and replace spaces
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[-\s]+', '-', text)
    
    return text[:max_length].rstrip('-')


def truncate(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to max length with suffix."""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)].rsplit(' ', 1)[0] + suffix


def clean_html(html: str) -> str:
    """Remove HTML tags from text."""
    clean = re.sub(r'<[^>]+>', '', html)
    clean = re.sub(r'\s+', ' ', clean)
    return clean.strip()


def extract_emails(text: str) -> List[str]:
    """Extract email addresses from text."""
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return list(set(re.findall(pattern, text)))


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text."""
    pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    return list(set(re.findall(pattern, text)))


def extract_phone_numbers(text: str) -> List[str]:
    """Extract phone numbers from text."""
    pattern = r'[\+]?[(]?[0-9]{1,3}[)]?[-\s\.]?[(]?[0-9]{1,3}[)]?[-\s\.]?[0-9]{3,6}[-\s\.]?[0-9]{3,6}'
    return list(set(re.findall(pattern, text)))


def mask_email(email: str) -> str:
    """Mask email address for privacy."""
    if '@' not in email:
        return email
    
    local, domain = email.split('@')
    if len(local) <= 2:
        masked_local = '*' * len(local)
    else:
        masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
    
    return f"{masked_local}@{domain}"


def mask_phone(phone: str) -> str:
    """Mask phone number for privacy."""
    digits = re.sub(r'\D', '', phone)
    if len(digits) < 4:
        return '*' * len(digits)
    return '*' * (len(digits) - 4) + digits[-4:]


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace in text."""
    return ' '.join(text.split())


def title_case(text: str) -> str:
    """Convert to title case, handling edge cases."""
    small_words = {'a', 'an', 'the', 'and', 'but', 'or', 'for', 'nor', 'on', 'at', 'to', 'by', 'of', 'in'}
    
    words = text.lower().split()
    result = []
    
    for i, word in enumerate(words):
        if i == 0 or word not in small_words:
            result.append(word.capitalize())
        else:
            result.append(word)
    
    return ' '.join(result)


# ============================================
# DATE/TIME UTILITIES
# ============================================

def parse_date(date_str: str, formats: List[str] = None) -> Optional[datetime]:
    """Parse date string with multiple format support."""
    if not date_str:
        return None
    
    formats = formats or [
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %B %Y",
        "%d %b %Y"
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    
    return None


def format_date(dt: datetime, format_str: str = "%Y-%m-%d") -> str:
    """Format datetime to string."""
    if not dt:
        return ""
    return dt.strftime(format_str)


def relative_time(dt: datetime) -> str:
    """Get human-readable relative time."""
    if not dt:
        return ""
    
    now = datetime.now()
    diff = now - dt
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} day{'s' if days > 1 else ''} ago"
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    elif seconds < 31536000:
        months = int(seconds / 2592000)
        return f"{months} month{'s' if months > 1 else ''} ago"
    else:
        years = int(seconds / 31536000)
        return f"{years} year{'s' if years > 1 else ''} ago"


def time_until(dt: datetime) -> str:
    """Get human-readable time until date."""
    if not dt:
        return ""
    
    now = datetime.now()
    diff = dt - now
    
    if diff.total_seconds() < 0:
        return "expired"
    
    days = diff.days
    
    if days == 0:
        hours = int(diff.seconds / 3600)
        if hours == 0:
            minutes = int(diff.seconds / 60)
            return f"{minutes} minute{'s' if minutes > 1 else ''}"
        return f"{hours} hour{'s' if hours > 1 else ''}"
    elif days == 1:
        return "tomorrow"
    elif days < 7:
        return f"{days} days"
    elif days < 30:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks > 1 else ''}"
    elif days < 365:
        months = days // 30
        return f"{months} month{'s' if months > 1 else ''}"
    else:
        years = days // 365
        return f"{years} year{'s' if years > 1 else ''}"


def get_date_range(period: str) -> tuple[datetime, datetime]:
    """Get start and end dates for a period."""
    now = datetime.now()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    
    ranges = {
        "today": (today, now),
        "yesterday": (today - timedelta(days=1), today),
        "this_week": (today - timedelta(days=today.weekday()), now),
        "last_week": (
            today - timedelta(days=today.weekday() + 7),
            today - timedelta(days=today.weekday())
        ),
        "this_month": (today.replace(day=1), now),
        "last_month": (
            (today.replace(day=1) - timedelta(days=1)).replace(day=1),
            today.replace(day=1)
        ),
        "last_7_days": (today - timedelta(days=7), now),
        "last_30_days": (today - timedelta(days=30), now),
        "last_90_days": (today - timedelta(days=90), now),
        "this_year": (today.replace(month=1, day=1), now),
        "last_year": (
            today.replace(year=today.year - 1, month=1, day=1),
            today.replace(month=1, day=1)
        )
    }
    
    return ranges.get(period, (today - timedelta(days=30), now))


def is_business_day(dt: datetime) -> bool:
    """Check if date is a business day (Mon-Fri)."""
    return dt.weekday() < 5


def next_business_day(dt: datetime = None) -> datetime:
    """Get next business day."""
    dt = dt or datetime.now()
    next_day = dt + timedelta(days=1)
    
    while not is_business_day(next_day):
        next_day += timedelta(days=1)
    
    return next_day


# ============================================
# NUMBER/CURRENCY UTILITIES
# ============================================

def format_number(num: Union[int, float], decimal_places: int = 0) -> str:
    """Format number with thousands separator."""
    if num is None:
        return ""
    
    if decimal_places > 0:
        return f"{num:,.{decimal_places}f}"
    return f"{int(num):,}"


def format_currency(
    amount: Union[int, float],
    currency: str = "USD",
    show_cents: bool = True
) -> str:
    """Format amount as currency."""
    symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "CAD": "C$",
        "AUD": "A$"
    }
    
    symbol = symbols.get(currency, currency + " ")
    
    if show_cents:
        return f"{symbol}{amount:,.2f}"
    return f"{symbol}{int(amount):,}"


def format_percentage(value: float, decimal_places: int = 1) -> str:
    """Format value as percentage."""
    return f"{value:.{decimal_places}f}%"


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def abbreviate_number(num: int) -> str:
    """Abbreviate large numbers (1000 -> 1K)."""
    if num < 1000:
        return str(num)
    elif num < 1000000:
        return f"{num/1000:.1f}K".rstrip('0').rstrip('.')
    elif num < 1000000000:
        return f"{num/1000000:.1f}M".rstrip('0').rstrip('.')
    else:
        return f"{num/1000000000:.1f}B".rstrip('0').rstrip('.')


def parse_salary(salary_str: str) -> tuple[Optional[int], Optional[int]]:
    """Parse salary string to min/max values."""
    if not salary_str:
        return None, None
    
    # Remove currency symbols and normalize
    cleaned = re.sub(r'[^\d\-kKmM,.]', '', salary_str)
    
    # Handle K and M suffixes
    cleaned = re.sub(r'(\d+)[kK]', lambda m: str(int(m.group(1)) * 1000), cleaned)
    cleaned = re.sub(r'(\d+)[mM]', lambda m: str(int(m.group(1)) * 1000000), cleaned)
    
    # Find all numbers
    numbers = re.findall(r'\d+(?:,\d{3})*(?:\.\d+)?', cleaned)
    numbers = [int(float(n.replace(',', ''))) for n in numbers]
    
    if len(numbers) == 0:
        return None, None
    elif len(numbers) == 1:
        return numbers[0], numbers[0]
    else:
        return min(numbers), max(numbers)


# ============================================
# SECURITY UTILITIES
# ============================================

def generate_token(length: int = 32) -> str:
    """Generate secure random token."""
    return secrets.token_urlsafe(length)


def generate_password(
    length: int = 16,
    include_special: bool = True
) -> str:
    """Generate secure random password."""
    chars = string.ascii_letters + string.digits
    if include_special:
        chars += "!@#$%^&*"
    
    return ''.join(secrets.choice(chars) for _ in range(length))


def hash_string(text: str, algorithm: str = "sha256") -> str:
    """Hash string with specified algorithm."""
    if algorithm == "md5":
        return hashlib.md5(text.encode()).hexdigest()
    elif algorithm == "sha1":
        return hashlib.sha1(text.encode()).hexdigest()
    else:
        return hashlib.sha256(text.encode()).hexdigest()


def verify_hash(text: str, hash_value: str, algorithm: str = "sha256") -> bool:
    """Verify text against hash."""
    return hash_string(text, algorithm) == hash_value


def encode_base64(data: Union[str, bytes]) -> str:
    """Encode data to base64."""
    if isinstance(data, str):
        data = data.encode()
    return base64.b64encode(data).decode()


def decode_base64(data: str) -> bytes:
    """Decode base64 data."""
    return base64.b64decode(data)


# ============================================
# VALIDATION UTILITIES
# ============================================

def is_valid_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def is_valid_url(url: str) -> bool:
    """Validate URL format."""
    pattern = r'^https?://[^\s<>"{}|\\^`\[\]]+'
    return bool(re.match(pattern, url))


def is_valid_phone(phone: str) -> bool:
    """Validate phone number format."""
    digits = re.sub(r'\D', '', phone)
    return 10 <= len(digits) <= 15


def is_valid_zip_code(zip_code: str, country: str = "US") -> bool:
    """Validate ZIP/postal code."""
    patterns = {
        "US": r'^\d{5}(-\d{4})?$',
        "CA": r'^[A-Za-z]\d[A-Za-z][ -]?\d[A-Za-z]\d$',
        "UK": r'^[A-Za-z]{1,2}\d[A-Za-z\d]? ?\d[A-Za-z]{2}$'
    }
    
    pattern = patterns.get(country, r'^[A-Za-z0-9 -]{3,10}$')
    return bool(re.match(pattern, zip_code))


def sanitize_input(text: str) -> str:
    """Sanitize user input."""
    if not text:
        return ""
    
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Remove control characters
    text = ''.join(c for c in text if unicodedata.category(c) != 'Cc')
    
    # Normalize whitespace
    text = normalize_whitespace(text)
    
    return text


# ============================================
# DATA STRUCTURE UTILITIES
# ============================================

def flatten_dict(d: Dict, parent_key: str = '', sep: str = '.') -> Dict:
    """Flatten nested dictionary."""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def unflatten_dict(d: Dict, sep: str = '.') -> Dict:
    """Unflatten dictionary."""
    result = {}
    for key, value in d.items():
        parts = key.split(sep)
        current = result
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        current[parts[-1]] = value
    return result


def deep_merge(dict1: Dict, dict2: Dict) -> Dict:
    """Deep merge two dictionaries."""
    result = dict1.copy()
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def get_nested(d: Dict, path: str, default: Any = None, sep: str = '.') -> Any:
    """Get nested dictionary value by path."""
    keys = path.split(sep)
    current = d
    
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    
    return current


def set_nested(d: Dict, path: str, value: Any, sep: str = '.') -> None:
    """Set nested dictionary value by path."""
    keys = path.split(sep)
    current = d
    
    for key in keys[:-1]:
        current = current.setdefault(key, {})
    
    current[keys[-1]] = value


def group_by(items: List[Dict], key: str) -> Dict[str, List[Dict]]:
    """Group list of dicts by key."""
    result = defaultdict(list)
    for item in items:
        result[item.get(key)].append(item)
    return dict(result)


def chunk_list(lst: List[T], size: int) -> List[List[T]]:
    """Split list into chunks of specified size."""
    return [lst[i:i + size] for i in range(0, len(lst), size)]


def unique_by(items: List[Dict], key: str) -> List[Dict]:
    """Get unique items by key."""
    seen = set()
    result = []
    for item in items:
        value = item.get(key)
        if value not in seen:
            seen.add(value)
            result.append(item)
    return result


# ============================================
# CACHING UTILITIES
# ============================================

class SimpleCache:
    """Simple in-memory cache with TTL."""
    
    def __init__(self, default_ttl: int = 300):
        self.cache: Dict[str, tuple[Any, float]] = {}
        self.default_ttl = default_ttl
        self._lock = threading.Lock()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        with self._lock:
            if key in self.cache:
                value, expiry = self.cache[key]
                if time.time() < expiry:
                    return value
                del self.cache[key]
        return None
    
    def set(self, key: str, value: Any, ttl: int = None) -> None:
        """Set value in cache."""
        ttl = ttl or self.default_ttl
        with self._lock:
            self.cache[key] = (value, time.time() + ttl)
    
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        with self._lock:
            self.cache.pop(key, None)
    
    def clear(self) -> None:
        """Clear all cached values."""
        with self._lock:
            self.cache.clear()
    
    def cleanup(self) -> int:
        """Remove expired entries. Returns count removed."""
        now = time.time()
        removed = 0
        with self._lock:
            expired = [k for k, (_, exp) in self.cache.items() if now >= exp]
            for key in expired:
                del self.cache[key]
                removed += 1
        return removed


# Global cache instance
cache = SimpleCache()


def cached(ttl: int = 300, key_prefix: str = ""):
    """Decorator for caching function results."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            key_parts = [key_prefix or func.__name__]
            key_parts.extend(str(a) for a in args)
            key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
            cache_key = ":".join(key_parts)
            
            # Check cache
            result = cache.get(cache_key)
            if result is not None:
                return result
            
            # Execute and cache
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            return result
        
        return wrapper
    return decorator


# ============================================
# TIMING UTILITIES
# ============================================

@contextmanager
def timer(name: str = "Operation"):
    """Context manager for timing operations."""
    start = time.perf_counter()
    yield
    elapsed = time.perf_counter() - start
    logger.info(f"{name} took {elapsed:.3f}s")


def timed(func: Callable) -> Callable:
    """Decorator for timing function execution."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        logger.debug(f"{func.__name__} took {elapsed:.3f}s")
        return result
    return wrapper


class RateLimiter:
    """Simple rate limiter."""
    
    def __init__(self, max_calls: int, period: float):
        self.max_calls = max_calls
        self.period = period
        self.calls: List[float] = []
        self._lock = threading.Lock()
    
    def acquire(self) -> bool:
        """Try to acquire permission. Returns True if allowed."""
        with self._lock:
            now = time.time()
            
            # Remove old calls
            self.calls = [t for t in self.calls if now - t < self.period]
            
            if len(self.calls) < self.max_calls:
                self.calls.append(now)
                return True
            
            return False
    
    def wait(self) -> None:
        """Wait until permission is available."""
        while not self.acquire():
            time.sleep(0.1)


# ============================================
# FILE UTILITIES
# ============================================

def read_json_file(filepath: str) -> Dict:
    """Read JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json_file(filepath: str, data: Any, indent: int = 2) -> None:
    """Write data to JSON file."""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, default=str)


def read_csv_file(filepath: str) -> List[Dict]:
    """Read CSV file to list of dicts."""
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)


def write_csv_file(filepath: str, data: List[Dict], fieldnames: List[str] = None) -> None:
    """Write list of dicts to CSV file."""
    if not data:
        return
    
    fieldnames = fieldnames or list(data[0].keys())
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)


def compress_data(data: Union[str, bytes]) -> bytes:
    """Compress data with gzip."""
    if isinstance(data, str):
        data = data.encode()
    return gzip.compress(data)


def decompress_data(data: bytes) -> bytes:
    """Decompress gzip data."""
    return gzip.decompress(data)
