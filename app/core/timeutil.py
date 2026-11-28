from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def utcnow() -> datetime:
    """DB 저장용 naive UTC 시각 (SQLite는 tz 정보를 보존하지 않으므로 naive UTC로 통일)."""
    return datetime.now(UTC).replace(tzinfo=None)


def local_today() -> date:
    """서비스 기준 타임존(기본 KST)의 오늘 날짜. 일일 보상 리셋 기준."""
    return datetime.now(ZoneInfo(get_settings().timezone)).date()
