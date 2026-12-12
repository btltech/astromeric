"""
API v2 - Compatibility Endpoint
Standardized request/response format for relationship compatibility analysis.
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..exceptions import InvalidCoordinatesError, InvalidDateError, StructuredLogger
from ..products.compatibility import build_compatibility
from ..schemas import ApiResponse, CompatibilityRequest, ProfilePayload, ResponseStatus

logger = StructuredLogger(__name__)
router = APIRouter(prefix="/v2/compatibility", tags=["Compatibility"])


# ============================================================================
# STANDARDIZED RESPONSE MODELS FOR v2
# ============================================================================


class CompatibilityScore(BaseModel):
    """Individual compatibility dimension score."""

    name: str
    score: float
    interpretation: str


class DataConfidence(BaseModel):
    """How far to trust the result, given which birth times are known."""

    score: int
    note: Optional[str] = None


class CompatibilityData(BaseModel):
    """Full compatibility analysis response."""

    person_a: ProfilePayload
    person_b: ProfilePayload
    overall_score: float
    summary: str
    dimensions: List[CompatibilityScore]
    strengths: List[str]
    challenges: List[str]
    recommendations: List[str]
    generated_at: datetime
    confidence: Optional[int] = None
    data_quality_note: Optional[str] = None
    # The shape the iOS app reads.
    data_confidence: Optional[DataConfidence] = None


# ============================================================================
# ENDPOINTS
# ============================================================================


@router.post("/romantic", response_model=ApiResponse[CompatibilityData])
async def calculate_romantic_compatibility(
    request: Request,
    req: CompatibilityRequest,
) -> ApiResponse[CompatibilityData]:
    """
    Calculate romantic compatibility between two people.

    ## Parameters
    - **person_a**: First person's birth data (name, DOB, time, location)
    - **person_b**: Second person's birth data (name, DOB, time, location)
    - **language**: Language code (en, es, fr, de)

    ## Response
    Returns standardized API response with compatibility analysis and guidance.

    ## Errors
    - `INVALID_DATE`: Invalid date format or values
    - `INVALID_COORDINATES`: Invalid latitude/longitude
    """
    request_id = request.state.request_id

    try:
        # Validate both profiles
        for i, profile in enumerate([req.person_a, req.person_b], 1):
            try:
                datetime.fromisoformat(profile.date_of_birth)
            except ValueError as e:
                raise InvalidDateError(
                    f"Person {i}: Invalid date format: {str(e)}",
                    value=profile.date_of_birth,
                )

            if profile.latitude is not None or profile.longitude is not None:
                if profile.latitude is None or profile.longitude is None:
                    raise InvalidCoordinatesError(
                        f"Person {i}: Both latitude and longitude must be provided together"
                    )

        logger.info(
            "Calculating compatibility",
            request_id=request_id,
        )

        # Build profile data for both people (preserve None for time to enable data quality detection)
        profile_a = {
            "name": req.person_a.name,
            "date_of_birth": req.person_a.date_of_birth,
            "time_of_birth": req.person_a.time_of_birth,  # None preserved for confidence scoring
            "latitude": req.person_a.latitude or 0.0,
            "longitude": req.person_a.longitude or 0.0,
            "timezone": req.person_a.timezone or "UTC",
        }

        profile_b = {
            "name": req.person_b.name,
            "date_of_birth": req.person_b.date_of_birth,
            "time_of_birth": req.person_b.time_of_birth,  # None preserved for confidence scoring
            "latitude": req.person_b.latitude or 0.0,
            "longitude": req.person_b.longitude or 0.0,
            "timezone": req.person_b.timezone or "UTC",
        }

        # Calculate compatibility using Pro-Level engine
        compatibility = build_compatibility(
            profile_a, profile_b, lang=getattr(req, "language", "en")
        )

        # Parse dimensions from engine output
        dimensions = []
        raw_dimensions = compatibility.get("dimensions", [])
        if isinstance(raw_dimensions, list):
            for dim in raw_dimensions:
                dimensions.append(
                    CompatibilityScore(
                        name=dim.get("name", "Unknown"),
                        score=float(dim.get("score", 0.5)),
                        interpretation=dim.get("interpretation", ""),
                    )
                )

        # Extract data quality confidence from engine output
        data_conf = compatibility.get("data_confidence", {})

        # Build response with Pro-Level data
        response_data = CompatibilityData(
            person_a=req.person_a,
            person_b=req.person_b,
            overall_score=float(compatibility.get("overall_score", 0.5)),
            summary=compatibility.get("summary", "Compatibility analysis complete."),
            dimensions=dimensions,
            strengths=compatibility.get("strengths", [])[:5],
            challenges=compatibility.get("challenges", [])[:3],
            recommendations=compatibility.get("recommendations", [])[:3],
            generated_at=datetime.now(timezone.utc),
            confidence=data_conf.get("score") if isinstance(data_conf, dict) else None,
            data_quality_note=(
                data_conf.get("note") if isinstance(data_conf, dict) else None
            ),
            data_confidence=data_conf if isinstance(data_conf, dict) else None,
        )

        return ApiResponse(
            status=ResponseStatus.SUCCESS,
            data=response_data,
            message="Compatibility analysis calculated successfully",
            request_id=request_id,
        )
    except InvalidDateError as e:
        logger.error(
            e.message, request_id=request_id, code=e.code, value=e.details.get("value")
        )
        raise HTTPException(
            status_code=400,
            detail={
                "code": e.code,
                "message": e.message,
                "field": "date_of_birth",
                "value": e.details.get("value"),
            },
        )
    except InvalidCoordinatesError as e:
        logger.error(e.message, request_id=request_id, code=e.code)
        raise HTTPException(
            status_code=400,
            detail={
                "code": e.code,
                "message": e.message,
            },
        )
    except Exception as e:
        logger.error(
            f"Compatibility calculation error: {str(e)}",
            request_id=request_id,
            error_type=type(e).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "COMPATIBILITY_ERROR",
                "message": "Failed to calculate compatibility",
            },
        )


@router.post("/friendship", response_model=ApiResponse[CompatibilityData])
async def calculate_friendship_compatibility(
    request: Request,
    req: CompatibilityRequest,
) -> ApiResponse[CompatibilityData]:
    """Calculate friendship compatibility between two people."""
    request_id = request.state.request_id

    try:
        # Validate both profiles
        for i, profile in enumerate([req.person_a, req.person_b], 1):
            try:
                datetime.fromisoformat(profile.date_of_birth)
            except ValueError as e:
                raise InvalidDateError(
                    f"Person {i}: Invalid date format: {str(e)}",
                    value=profile.date_of_birth,
                )

        logger.info(
            "Calculating friendship compatibility",
            request_id=request_id,
        )

        # Build profile data (preserve None for time to enable data quality detection)
        profile_a = {
            "name": req.person_a.name,
            "date_of_birth": req.person_a.date_of_birth,
            "time_of_birth": req.person_a.time_of_birth,
            "latitude": req.person_a.latitude or 0.0,
            "longitude": req.person_a.longitude or 0.0,
            "timezone": req.person_a.timezone or "UTC",
        }

        profile_b = {
            "name": req.person_b.name,
            "date_of_birth": req.person_b.date_of_birth,
            "time_of_birth": req.person_b.time_of_birth,
            "latitude": req.person_b.latitude or 0.0,
            "longitude": req.person_b.longitude or 0.0,
            "timezone": req.person_b.timezone or "UTC",
        }

        # Calculate compatibility using Pro-Level engine
        compatibility = build_compatibility(
            profile_a,
            profile_b,
            lang=getattr(req, "language", "en"),
            relationship_type="friendship",
        )

        # Parse dimensions from engine output
        dimensions = []
        raw_dimensions = compatibility.get("dimensions", [])
        if isinstance(raw_dimensions, list):
            for dim in raw_dimensions:
                dimensions.append(
                    CompatibilityScore(
                        name=dim.get("name", "Unknown"),
                        score=float(dim.get("score", 0.5)),
                        interpretation=dim.get("interpretation", ""),
                    )
                )

        # Extract data quality confidence from engine output
        data_conf = compatibility.get("data_confidence", {})

        # Build response with Pro-Level data
        response_data = CompatibilityData(
            person_a=req.person_a,
            person_b=req.person_b,
            overall_score=float(compatibility.get("overall_score", 0.5)),
            summary=compatibility.get(
                "summary", "Friendship compatibility analysis complete."
            ),
            dimensions=dimensions,
            strengths=compatibility.get("strengths", [])[:5],
            challenges=compatibility.get("challenges", [])[:3],
            recommendations=compatibility.get("recommendations", [])[:3],
            generated_at=datetime.now(timezone.utc),
            confidence=data_conf.get("score") if isinstance(data_conf, dict) else None,
            data_quality_note=(
                data_conf.get("note") if isinstance(data_conf, dict) else None
            ),
            data_confidence=data_conf if isinstance(data_conf, dict) else None,
        )

        return ApiResponse(
            status=ResponseStatus.SUCCESS,
            data=response_data,
            message="Friendship compatibility calculated successfully",
            request_id=request_id,
        )
    except Exception as e:
        logger.error(
            f"Compatibility calculation error: {str(e)}",
            request_id=request_id,
            error_type=type(e).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "COMPATIBILITY_ERROR",
                "message": "Failed to calculate compatibility",
            },
        )
