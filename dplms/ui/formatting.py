"""Small display helpers (dates, money, 'time ago')."""
from datetime import datetime


def fmt_date(value) -> str:
    return value.strftime("%d %b %Y") if value else "-"


def le(amount) -> str:
    return f"Le {amount:,.2f}"


def time_ago(value: datetime) -> str:
    now = datetime.now(value.tzinfo) if value.tzinfo else datetime.now()
    seconds = int((now - value).total_seconds())
    if seconds < 60:
        return "Just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    if seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    if seconds < 172800:
        return "Yesterday"
    return fmt_date(value)
