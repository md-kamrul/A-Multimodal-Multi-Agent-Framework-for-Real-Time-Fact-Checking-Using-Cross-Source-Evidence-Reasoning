import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from dateutil import parser
from dateutil.relativedelta import relativedelta

logger = logging.getLogger(__name__)


def parse_date(date_string: str) -> Optional[datetime]:
    """
    Parse a date string from various formats (ISO, natural language, etc.)
    Converts to UTC timezone-aware datetime.
    """
    if not date_string:
        return None
        
    try:
        # dateutil parser handles ISO and many natural formats well
        dt = parser.parse(date_string)
        
        # Make timezone-aware if naive (default to UTC)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
            
        return dt
    except Exception as e:
        logger.warning(f"Failed to parse date string '{date_string}': {e}")
        # Note: Bangla dates or very complex NLP dates might require a separate NLP library 
        # like dateparser, but dateutil is standard and fast.
        return None


def get_current_timestamp() -> str:
    """Get the current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


def is_potentially_outdated(event_date: str, threshold_days: int = 365) -> bool:
    """
    Check if a given date is older than the threshold (default 1 year).
    Useful for flagging claims that might be factually correct but temporally outdated.
    """
    dt = parse_date(event_date)
    if not dt:
        return False
        
    now = datetime.now(timezone.utc)
    delta = now - dt
    
    return delta.days > threshold_days


def get_temporal_distance(date1: str, date2: str) -> Optional[timedelta]:
    """
    Calculate the difference between two date strings.
    Returns the timedelta or None if parsing fails.
    """
    dt1 = parse_date(date1)
    dt2 = parse_date(date2)
    
    if not dt1 or not dt2:
        return None
        
    return dt1 - dt2
