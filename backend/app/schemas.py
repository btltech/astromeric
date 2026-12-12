"""
Standardized request/response schemas for API v2.
Ensures consistent structure across all endpoints.
"""

from datetime import date as _date
from datetime import datetime, timedelta
from datetime import timezone as _utc_zone
from enum import Enum
from typing import Annotated, Any, Dict, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, WrapSerializer, field_validator

T = TypeVar("T")


def _whole_seconds(value: datetime, handler):
    return handler(value.replace(microsecond=0))


# A datetime serialized without fractional seconds. The iOS app decodes dates
# with JSONDecoder's .iso8601 strategy, which rejects "…33.258095Z" on iOS 17
# and 18, so any timestamp the app reads as a Date must use this type.
Timestamp = Annotated[datetime, WrapSerializer(_whole_seconds)]


# ============================================================================
# STANDARDIZED RESPONSE ENVELOPE
# ============================================================================


class ResponseStatus(str, Enum):
    """Standard response status values."""

    SUCCESS = "success"
    ERROR = "error"
    PARTIAL = "partial"  # For partial failures


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response envelope for all endpoints."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "data": {"key": "value"},
                "message": "Operation completed successfully",
                "request_id": "req_abc123",
                "timestamp": "2026-01-01T13:54:00Z",
            }
        }
    )

    status: ResponseStatus
    data: Optional[T] = None
    error: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    request_id: Optional[str] = Field(
        None, description="Unique request ID for debugging"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated response."""

    items: List[T]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool

    @property
    def total_pages(self) -> int:
        return (self.total + self.page_size - 1) // self.page_size


# ============================================================================
# STANDARDIZED REQUEST MODELS
# ============================================================================


class ProfilePayload(BaseModel):
    """Standardized user profile data."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Jane Doe",
                "date_of_birth": "1990-06-15",
                "time_of_birth": "14:30:00",
                "time_confidence": "exact",
                "place_of_birth": "New York, NY, USA",
                "latitude": 40.7128,
                "longitude": -74.0060,
                "timezone": "America/New_York",
                "house_system": "Placidus",
            }
        }
    )

    name: str = Field(..., min_length=1, max_length=100)
    date_of_birth: str = Field(..., description="ISO format: YYYY-MM-DD")
    time_of_birth: Optional[str] = Field(
        None, description="HH:MM:SS or None for unknown"
    )
    time_confidence: Optional[str] = Field(
        None, description="'exact', 'approximate', or 'unknown'"
    )
    place_of_birth: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    timezone: Optional[str] = None  # IANA timezone
    house_system: Optional[str] = Field(
        None, description="House system (e.g., Placidus, Whole Sign)"
    )
    date: Optional[str] = Field(
        None, description="Optional reference date for calculations (YYYY-MM-DD)"
    )
    current_timezone: Optional[str] = Field(
        None,
        max_length=64,
        description=(
            "IANA timezone of the device right now. Used for 'today', sunrise "
            "and planetary hours; the birth chart still uses the birth place."
        ),
    )

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def _real_birth_date(cls, value: Any) -> Any:
        """A real calendar date. A full timestamp is cut down to its date."""
        if not isinstance(value, str):
            return value
        text = value.strip()[:10]
        try:
            born = _date.fromisoformat(text)
        except ValueError:
            raise ValueError("date_of_birth must be a real date written YYYY-MM-DD")
        # One day of slack: it can already be tomorrow somewhere on Earth.
        if born > datetime.now(_utc_zone.utc).date() + timedelta(days=1):
            raise ValueError("date_of_birth cannot be in the future")
        return born.isoformat()

    @field_validator("time_of_birth", mode="before")
    @classmethod
    def _real_birth_time(cls, value: Any) -> Any:
        """HH:MM or HH:MM:SS on a 24-hour clock; blank means unknown."""
        if value is None or not isinstance(value, str):
            return value
        text = value.strip()
        if not text:
            return None
        parts = text.split(":")
        try:
            numbers = [int(part) for part in parts]
        except ValueError:
            numbers = []
        if (
            len(numbers) not in (2, 3)
            or not 0 <= numbers[0] <= 23
            or any(not 0 <= n <= 59 for n in numbers[1:])
        ):
            raise ValueError("time_of_birth must be a 24-hour time written HH:MM")
        return ":".join(f"{n:02d}" for n in numbers)

    @field_validator("date", mode="before")
    @classmethod
    def _real_reference_date(cls, value: Any) -> Any:
        """The optional reference date, if given, must be a real date."""
        if value is None or not isinstance(value, str) or not value.strip():
            return None if isinstance(value, str) else value
        try:
            return _date.fromisoformat(value.strip()[:10]).isoformat()
        except ValueError:
            raise ValueError("date must be a real date written YYYY-MM-DD")


class NatalProfileRequest(BaseModel):
    """Request for natal profile calculation."""

    profile: ProfilePayload
    include_asteroids: bool = Field(
        False, description="Include minor planets (Chiron, etc.)"
    )
    include_aspects: bool = Field(True, description="Include planetary aspects")
    orb: float = Field(8.0, ge=1, le=20, description="Orb in degrees for aspects")


class ForecastRequest(BaseModel):
    """Request for forecast calculation."""

    profile: ProfilePayload
    scope: str = Field(..., pattern="^(daily|weekly|monthly|yearly)$")
    date: Optional[str] = Field(
        None, description="ISO format: YYYY-MM-DD (defaults to today)"
    )
    include_details: bool = Field(True)
    tone: Optional[str] = Field(
        "balanced_mystical",
        pattern="^(very_practical|balanced_practical|balanced_mystical|very_mystical)$",
        description="Narrative style for forecast text",
    )


class CompatibilityRequest(BaseModel):
    """Request for compatibility analysis."""

    person_a: ProfilePayload
    person_b: ProfilePayload
    relationship_type: str = Field(
        "romantic", pattern="^(romantic|friendship|business)$"
    )


class NumerologyRequest(BaseModel):
    """Request for numerology analysis."""

    profile: ProfilePayload
    include_extended: bool = Field(False, description="Include extended numerology")
    language: Optional[str] = Field("en", description="Language code (e.g., en, es)")
    method: str = Field(
        "pythagorean", description="Numerology system: 'pythagorean' or 'chaldean'"
    )


class NumerologyCompatibilityRequest(BaseModel):
    """Request for numerology compatibility analysis."""

    profile: ProfilePayload
    person_b: ProfilePayload
    language: Optional[str] = Field("en", description="Language code (e.g., en, es)")


# ============================================================================
# ERROR RESPONSE SCHEMAS
# ============================================================================


class ErrorDetail(BaseModel):
    """Detailed error information."""

    code: str = Field(..., description="Error code (e.g., INVALID_DATE)")
    message: str = Field(..., description="Human-readable error message")
    field: Optional[str] = Field(None, description="Field that caused the error")
    value: Optional[Any] = Field(None, description="Value that caused the error")


class ValidationErrorResponse(BaseModel):
    """Response for validation errors."""

    status: ResponseStatus = ResponseStatus.ERROR
    errors: List[ErrorDetail]
    request_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# COMMON FILTER/QUERY MODELS
# ============================================================================


class PaginationParams(BaseModel):
    """Standard pagination parameters."""

    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")
    sort_by: Optional[str] = None
    sort_order: str = Field("asc", pattern="^(asc|desc)$")


class DateRangeFilter(BaseModel):
    """Standard date range filter."""

    start_date: Optional[str] = Field(None, description="ISO format: YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="ISO format: YYYY-MM-DD")


# ============================================================================
# VERSION INFORMATION
# ============================================================================


class ApiVersionInfo(BaseModel):
    """API version information."""

    version: str
    status: str = "stable"  # stable, beta, deprecated
    deprecated_at: Optional[str] = None  # ISO datetime when deprecated
    sunset_at: Optional[str] = None  # ISO datetime when will be removed
    migration_guide: Optional[str] = None  # URL to migration guide


class ApiMetadata(BaseModel):
    """API metadata response."""

    versions: Dict[str, ApiVersionInfo]
    current_version: str
    health_status: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
