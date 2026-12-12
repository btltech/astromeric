"""
API v2 - Timing Advisor Endpoints
Best times for activities based on planetary hours and transits.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..chart_service import build_transit_chart
from ..engine.current_place import local_now
from ..engine.timing_advisor import (
    ACTIVITY_PROFILES,
    find_best_days,
    get_available_activities,
    get_timing_advice,
)
from ..numerology_engine import build_numerology
from ..schemas import ApiResponse, ProfilePayload, ResponseStatus

router = APIRouter(prefix="/v2/timing", tags=["Timing"])


def _profile_to_dict(payload: ProfilePayload) -> Dict:
    """Convert ProfilePayload to dict."""
    return {
        "name": payload.name,
        "date_of_birth": payload.date_of_birth,
        "time_of_birth": payload.time_of_birth or "12:00",
        "latitude": payload.latitude or 0.0,
        "longitude": payload.longitude or 0.0,
        "timezone": payload.timezone or "UTC",
    }


def _sky_now(latitude: float, longitude: float, tz: str) -> Dict:
    """Where the planets are right now, seen from the given place.

    Retrogrades and the void-of-course Moon are read from this chart, so it has
    to be today's sky and never the person's birth chart.
    """
    try:
        return build_transit_chart(
            {"latitude": latitude, "longitude": longitude, "timezone": tz or "UTC"},
            datetime.now(timezone.utc),
        )
    except Exception:
        return {"planets": []}


def _today_here(profile: ProfilePayload, tz: str) -> datetime:
    """Now on the clock the screen is using: the request's zone, else the person's."""
    try:
        if tz and tz != "UTC":
            return datetime.now(ZoneInfo(tz))
    except Exception:
        pass
    return local_now(profile)


class TimingAdviceRequest(BaseModel):
    """Request for timing advice."""

    activity: str = Field(
        ...,
        description="Activity type: business_meeting, travel, romance_date, signing_contracts, job_interview, starting_project, creative_work, financial_decision, meditation_spiritual",
    )
    profile: Optional[ProfilePayload] = None
    latitude: float = Field(40.7128, ge=-90, le=90)
    longitude: float = Field(-74.006, ge=-180, le=180)
    tz: str = Field("UTC", description="Timezone for calculations")


class BestDaysRequest(BaseModel):
    """Request for finding best days."""

    activity: str = Field(..., description="Activity type")
    days_ahead: int = Field(7, ge=1, le=14)
    profile: Optional[ProfilePayload] = None
    latitude: float = Field(40.7128, ge=-90, le=90)
    longitude: float = Field(-74.006, ge=-180, le=180)
    tz: str = Field("UTC")


class TimingScore(BaseModel):
    """Timing score response."""

    score: int
    rating: str
    analysis: Dict[str, Any]
    best_hours: List[Dict[str, Any]]


class BestDay(BaseModel):
    """Best day entry."""

    date: str
    score: int
    rating: str
    highlights: List[str]


@router.post("/advice", response_model=ApiResponse[Dict[str, Any]])
async def get_timing_advice_endpoint(
    request: Request,
    req: TimingAdviceRequest,
):
    """
    Get timing advice for an activity.

    ## Parameters
    - **activity**: Type of activity (see activity types)
    - **profile**: Optional birth profile for personalization
    - **latitude/longitude**: Location for planetary hours
    - **tz**: Timezone

    ## Response
    Returns score (0-100), rating, and detailed analysis with best hours.

    ## Activity Types
    - business_meeting, travel, romance_date
    - signing_contracts, job_interview, starting_project
    - creative_work, financial_decision
    - meditation_spiritual
    """
    if req.activity not in ACTIVITY_PROFILES:
        valid_activities = list(ACTIVITY_PROFILES.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Invalid activity. Valid options: {', '.join(valid_activities)}",
        )

    personal_day = None
    personal_year = None
    transit_chart = _sky_now(req.latitude, req.longitude, req.tz)

    if req.profile:
        profile_dict = _profile_to_dict(req.profile)

        numerology = build_numerology(
            profile_dict["name"],
            profile_dict["date_of_birth"],
            _today_here(req.profile, req.tz),
        )
        cycles = numerology.get("cycles", {})
        personal_day = cycles.get("personal_day", {}).get("number")
        personal_year = cycles.get("personal_year", {}).get("number")

    advice = get_timing_advice(
        activity=req.activity,
        transit_chart=transit_chart,
        latitude=req.latitude,
        longitude=req.longitude,
        timezone=req.tz,
        personal_day=personal_day,
        personal_year=personal_year,
    )

    return ApiResponse(status=ResponseStatus.SUCCESS, data=advice)


@router.post("/best-days", response_model=ApiResponse[Dict[str, Any]])
async def find_best_days_endpoint(
    request: Request,
    req: BestDaysRequest,
):
    """
    Find the best days for an activity in the upcoming period.

    ## Response
    Returns sorted list of days with their scores.
    """
    if req.activity not in ACTIVITY_PROFILES:
        valid_activities = list(ACTIVITY_PROFILES.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Invalid activity. Valid options: {', '.join(valid_activities)}",
        )

    personal_year_number = None
    transit_chart = _sky_now(req.latitude, req.longitude, req.tz)

    if req.profile:
        profile_dict = _profile_to_dict(req.profile)

        numerology = build_numerology(
            profile_dict["name"],
            profile_dict["date_of_birth"],
            _today_here(req.profile, req.tz),
        )
        personal_year_number = (
            numerology.get("cycles", {}).get("personal_year", {}).get("number")
        )

    best_days = find_best_days(
        activity=req.activity,
        transit_chart=transit_chart,
        latitude=req.latitude,
        longitude=req.longitude,
        timezone=req.tz,
        days_ahead=req.days_ahead,
        personal_day_cycle=personal_year_number,
    )

    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        data={
            "activity": req.activity,
            "activity_name": ACTIVITY_PROFILES[req.activity]["name"],
            "days_ahead": req.days_ahead,
            "best_days": best_days,
        },
    )


@router.get("/activities", response_model=ApiResponse[Dict[str, Any]])
async def list_timing_activities(request: Request):
    """
    Get list of supported activities with descriptions.

    ## Response
    Returns all available activity types with their favorable conditions.
    """
    return ApiResponse(
        status=ResponseStatus.SUCCESS, data={"activities": get_available_activities()}
    )
