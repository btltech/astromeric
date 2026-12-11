"""
API v2 - Cosmic Guide AI Endpoint
Standardized request/response format for AI-powered guidance and interpretations.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .. import free_ai
from ..ai_service import (
    GEMINI_ONLY,
    DailyQuotaExhausted,
    explain_reading,
    explain_with_gemini,
    fallback_summary,
    has_ai_access,
)
from ..engine.astrology import get_zodiac_sign
from ..engine.cosmic_guide import ask_cosmic_guide
from ..exceptions import StructuredLogger
from ..schemas import ApiResponse, ProfilePayload, ResponseStatus

logger = StructuredLogger(__name__)
router = APIRouter(prefix="/v2/cosmic-guide", tags=["Cosmic Guide"])


# ============================================================================
# STANDARDIZED RESPONSE MODELS FOR v2
# ============================================================================


class GuidanceResponse(BaseModel):
    """AI-generated guidance response."""

    question: str
    guidance: str
    interpretation: str
    recommendations: List[str]
    affirmation: str
    generated_at: datetime
    # Website visitors only: their free daily AI answer (see app/free_ai.py).
    free_ai: Optional[Dict[str, str]] = None


class InterpretationData(BaseModel):
    """Detailed astrological interpretation."""

    topic: str
    summary: str
    detailed_interpretation: str
    planetary_influences: Dict[str, str]
    timing_insights: str
    practical_advice: List[str]
    generated_at: datetime


class ChatRequest(BaseModel):
    """Chat request with cosmic guide."""

    message: str
    sun_sign: Optional[str] = None
    moon_sign: Optional[str] = None
    rising_sign: Optional[str] = None
    birth_time_assumed: Optional[bool] = False  # true when chart uses noon default
    time_confidence: Optional[str] = None  # "exact", "approximate", or "unknown"
    history: Optional[List[Dict[str, str]]] = None
    system_prompt: Optional[str] = None
    tone: Optional[str] = None
    # The reading the visitor is looking at, so a follow-up question can refer to it.
    reading_summary: Optional[str] = Field(default=None, max_length=700)
    reading_transits: Optional[List[str]] = Field(default=None, max_length=6)


class ChatResponse(BaseModel):
    """Chat response from cosmic guide."""

    response: str
    provider: str
    model: Optional[str] = None
    # Website visitors only: their free daily AI answer (see app/free_ai.py).
    free_ai: Optional[Dict[str, str]] = None


class FreeAIStatus(BaseModel):
    """Whether this website visitor can still get today's free AI answer."""

    status: str
    resets_at: Optional[str] = None


async def _claim_free_ai(request: Request, owner: bool):
    """Reserve a website visitor's free answer; None for the owner and the apps."""
    if owner or not free_ai.is_offered(request):
        return None
    return await run_in_threadpool(free_ai.claim, request)


async def _settle_free_ai(state, answered: bool, daily_quota_hit: bool):
    if state is None:
        return None
    return await run_in_threadpool(free_ai.settle, state, answered, daily_quota_hit)


# ============================================================================
# ENDPOINTS
# ============================================================================


@router.get("/free-ai", response_model=ApiResponse[FreeAIStatus])
async def free_ai_status(request: Request) -> ApiResponse[FreeAIStatus]:
    """Whether this website visitor still has today's free AI answer."""
    if not free_ai.is_offered(request):
        data = FreeAIStatus(status="not_offered")
    else:
        state = await run_in_threadpool(free_ai.check, request)
        data = FreeAIStatus(**state.public())
    return ApiResponse(status=ResponseStatus.SUCCESS, data=data)


@router.post("/chat")
async def chat_with_cosmic_guide(
    request: Request,
    req: ChatRequest,
):
    """
    Chat with the cosmic guide AI assistant.

    ## Parameters
    - **message**: The user's message/question
    - **sun_sign**: Optional sun sign for personalization
    - **moon_sign**: Optional moon sign for personalization
    - **rising_sign**: Optional rising sign for personalization
    - **history**: Optional conversation history

    ## Response
    Returns AI-generated response with cosmic wisdom.
    """
    request_id = getattr(request.state, "request_id", None)

    try:
        if not req.message or len(req.message.strip()) == 0:
            raise ValueError("Message cannot be empty")

        logger.info(
            "Cosmic guide chat request",
            request_id=request_id,
            message_length=len(req.message),
            has_signs=bool(req.sun_sign or req.moon_sign or req.rising_sign),
            tone=req.tone,
            has_system_prompt=bool(req.system_prompt),
        )

        # Build chart data for personalization
        chart_data = None
        if req.sun_sign or req.moon_sign or req.rising_sign:
            planets = []
            if req.sun_sign:
                planets.append({"name": "Sun", "sign": req.sun_sign})
            if req.moon_sign:
                planets.append({"name": "Moon", "sign": req.moon_sign})

            chart_data = {"planets": planets}
            if req.rising_sign:
                chart_data["houses"] = [{"house": 1, "sign": req.rising_sign}]

        owner = has_ai_access(request)
        free_state = await _claim_free_ai(request, owner)

        reading_data = {}
        if req.reading_summary and req.reading_summary.strip():
            reading_data["summary"] = req.reading_summary.strip()
        transits = [t.strip()[:60] for t in (req.reading_transits or []) if t.strip()]
        if transits:
            reading_data["transits"] = transits

        # Use the proper cosmic guide engine
        result = await ask_cosmic_guide(
            question=req.message,
            chart_data=chart_data,
            reading_data=reading_data or None,
            conversation_history=req.history,
            birth_time_assumed=req.birth_time_assumed or False,
            time_confidence=req.time_confidence,
            # A website visitor's free answer is the Cosmic Guide's own; they
            # can't swap its prompt. (free_state is None for the owner and apps.)
            system_prompt=req.system_prompt if free_state is None else None,
            tone=req.tone,
            use_ai=owner or bool(free_state and free_state.granted),
            ai_provider=None if owner else GEMINI_ONLY,
        )
        free_state = await _settle_free_ai(
            free_state,
            answered=result.get("provider") != "fallback",
            daily_quota_hit=result.get("reason") == "daily_quota",
        )

        response_text = result.get(
            "response",
            "The cosmic energies are aligning to bring you clarity. Trust in the journey and remain open to the wisdom that unfolds.",
        )
        provider = result.get("provider", "gemini")

        return ApiResponse(
            status=ResponseStatus.SUCCESS,
            data=ChatResponse(
                response=response_text,
                provider=provider,
                model=result.get("model"),
                free_ai=free_state.public() if free_state else None,
            ),
            request_id=request_id,
        )
    except ValueError as e:
        logger.error(f"Invalid chat request: {str(e)}", request_id=request_id)
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_MESSAGE",
                "message": str(e),
            },
        )
    except Exception as e:
        logger.error(
            f"Chat error: {str(e)}",
            request_id=request_id,
            error_type=type(e).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "CHAT_ERROR",
                "message": "Failed to generate cosmic guidance",
            },
        )


@router.post("/guidance", response_model=ApiResponse[GuidanceResponse])
async def get_cosmic_guidance(
    request: Request,
    question: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = Body(default=None),
) -> ApiResponse[GuidanceResponse]:
    """
    Get AI-powered cosmic guidance for a specific question.

    ## Parameters
    - **question**: The question to ask the cosmic guide
    - **profile**: Optional birth profile for personalized guidance

    ## Response
    Returns AI-generated guidance with interpretation and recommendations.
    """
    request_id = request.state.request_id

    try:
        payload = payload or {}
        effective_question = question or payload.get("question") or payload.get("topic")

        effective_profile = None
        if "profile" in payload and isinstance(payload["profile"], dict):
            effective_profile = ProfilePayload(**payload["profile"])
        elif "name" in payload and "date_of_birth" in payload:
            effective_profile = ProfilePayload(**payload)

        context = payload.get("context")

        if not effective_question or len(effective_question.strip()) == 0:
            raise ValueError("Question cannot be empty")

        logger.info(
            "Generating cosmic guidance",
            request_id=request_id,
            question=effective_question[:100],
            personalized=effective_profile is not None,
        )

        sections = []
        if context:
            sections.append({"title": "Context", "highlights": [context]})
        if effective_profile:
            # The sign is all the guidance needs; the birth date itself never
            # goes to the AI provider.
            sections.append(
                {
                    "title": "Profile",
                    "highlights": [
                        "Sun sign: "
                        + get_zodiac_sign(
                            effective_profile.date_of_birth,
                            getattr(effective_profile, "time_of_birth", None),
                            getattr(effective_profile, "timezone", None),
                        )
                    ],
                }
            )
        elif isinstance(payload.get("sun_sign"), str) and payload["sun_sign"].strip():
            sections.append(
                {
                    "title": "Profile",
                    "highlights": [f"Sun sign: {payload['sun_sign'].strip()[:20]}"],
                }
            )

        owner = has_ai_access(request)
        free_state = await _claim_free_ai(request, owner)
        guidance_text = None
        daily_quota_hit = False
        if owner or (free_state and free_state.granted):
            try:
                result = await run_in_threadpool(
                    explain_reading,
                    scope="guidance",
                    headline=effective_question,
                    theme=None,
                    sections=sections,
                    numerology=None,
                    simple_language=True,
                    provider=None if owner else GEMINI_ONLY,
                )
            except DailyQuotaExhausted:
                result = None
                daily_quota_hit = True
            guidance_text = result.text if result else None
        free_state = await _settle_free_ai(
            free_state, bool(guidance_text), daily_quota_hit
        )
        if not guidance_text:
            guidance_text = fallback_summary(
                effective_question,
                sections,
                "Trust the timing and take one grounded next step.",
            )

        response_data = GuidanceResponse(
            question=effective_question,
            guidance=guidance_text,
            interpretation="Your question resonates with current cosmic energies",
            recommendations=[
                "Trust your inner wisdom",
                "Take action aligned with your values",
                "Remain open to unexpected opportunities",
            ],
            affirmation="I am guided by the universe's infinite wisdom",
            generated_at=datetime.now(timezone.utc),
            free_ai=free_state.public() if free_state else None,
        )

        return ApiResponse(
            status=ResponseStatus.SUCCESS,
            data=response_data,
            message="Cosmic guidance generated successfully",
            request_id=request_id,
        )
    except ValueError as e:
        logger.error(f"Invalid guidance request: {str(e)}", request_id=request_id)
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_QUESTION",
                "message": str(e),
            },
        )
    except Exception as e:
        logger.error(
            f"Guidance generation error: {str(e)}",
            request_id=request_id,
            error_type=type(e).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "GUIDANCE_ERROR",
                "message": "Failed to generate cosmic guidance",
            },
        )


@router.post("/interpret", response_model=ApiResponse[InterpretationData])
async def get_detailed_interpretation(
    request: Request,
    topic: Optional[str] = None,
    context: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = Body(default=None),
) -> ApiResponse[InterpretationData]:
    """
    Get detailed AI interpretation of an astrological topic.

    ## Parameters
    - **topic**: The astrological topic to interpret
    - **context**: Optional context for personalized interpretation

    ## Response
    Returns detailed interpretation with planetary influences and practical advice.
    """
    request_id = request.state.request_id

    try:
        payload = payload or {}
        effective_topic = topic or payload.get("question") or "general"
        effective_context = context
        parts = [payload.get("chart_data"), payload.get("reading_data")]
        body_context = " | ".join(part for part in parts if part)
        if body_context:
            effective_context = (
                body_context
                if not effective_context
                else f"{effective_context} | {body_context}"
            )

        if not effective_topic or len(effective_topic.strip()) == 0:
            raise ValueError("Topic cannot be empty")

        logger.info(
            "Generating interpretation",
            request_id=request_id,
            topic=effective_topic[:100],
        )

        # Generate interpretation using AI
        sections = []
        if effective_context:
            sections.append({"title": "Context", "highlights": [effective_context]})
        if has_ai_access(request):
            interpretation_text = await run_in_threadpool(
                explain_with_gemini,
                scope="interpretation",
                headline=effective_topic,
                theme=None,
                sections=sections,
                numerology=None,
                simple_language=False,
            )
        else:
            interpretation_text = None
        if not interpretation_text:
            interpretation_text = fallback_summary(
                effective_topic,
                sections,
                "Look for the pattern before acting.",
            )

        response_data = InterpretationData(
            topic=effective_topic,
            summary=interpretation_text[:200],
            detailed_interpretation=interpretation_text,
            planetary_influences={
                "Sun": "Core identity and life direction",
                "Moon": "Emotional nature and inner needs",
                "Mercury": "Communication and thinking patterns",
            },
            timing_insights="This influence is currently strong and will peak next month",
            practical_advice=[
                "Align your actions with astrological timing",
                "Leverage planetary transits for best outcomes",
                "Journal your observations and synchronicities",
            ],
            generated_at=datetime.now(timezone.utc),
        )

        return ApiResponse(
            status=ResponseStatus.SUCCESS,
            data=response_data,
            message="Interpretation generated successfully",
            request_id=request_id,
        )
    except ValueError as e:
        logger.error(f"Invalid interpretation request: {str(e)}", request_id=request_id)
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_TOPIC",
                "message": str(e),
            },
        )
    except Exception as e:
        logger.error(
            f"Interpretation error: {str(e)}",
            request_id=request_id,
            error_type=type(e).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "INTERPRETATION_ERROR",
                "message": "Failed to generate interpretation",
            },
        )
