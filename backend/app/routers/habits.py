"""API v2 - Habit Tracking Endpoint.

Habits are stored in the database, one list per install. Like the friends
endpoints, the caller is identified only by the secret owner key in the
X-Owner-Key header; requests without one are refused, so no one can read
another install's habits. Each habit has one row per day, so ticking a habit
off and on again on the same day counts once.
"""

from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import get_db
from ..exceptions import StructuredLogger
from ..models import HabitDay, HabitRecord
from ..schemas import ApiResponse, ResponseStatus
from .friends import _OWNER_KEY_RE

logger = StructuredLogger(__name__)
router = APIRouter(prefix="/v2/habits", tags=["Habits"])

# Public ids start here so they never match the small ids handed out by the
# old shared in-memory store, which apps may still hold on to.
ID_OFFSET = 1_000_000


def habits_owner(x_owner_key: Optional[str] = Header(None)) -> str:
    if not _OWNER_KEY_RE.match(x_owner_key or ""):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "HABITS_OWNER_KEY_REQUIRED",
                "message": "Habit sync isn't available in this version of the app. "
                "Your habits are kept on this device.",
            },
        )
    return x_owner_key or ""


def _utc(moment: Optional[datetime]) -> Optional[datetime]:
    """Whole seconds in UTC: the database hands back naive times, and the apps'
    ISO 8601 parsers reject fractional seconds and missing offsets."""
    if moment is None:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).replace(microsecond=0)


def _public_id(record: HabitRecord) -> str:
    return str(record.id + ID_OFFSET)


def _find_habit(db: Session, owner: str, habit_id: str) -> Optional[HabitRecord]:
    try:
        row_id = int(str(habit_id).strip()) - ID_OFFSET
    except ValueError:
        return None
    if row_id <= 0:
        return None
    return (
        db.query(HabitRecord)
        .filter(HabitRecord.id == row_id, HabitRecord.owner_id == owner)
        .first()
    )


def _today_utc() -> date:
    return datetime.now(timezone.utc).date()


def _compute_summary(db: Session, habit: HabitRecord) -> "HabitSummary":
    days = db.query(HabitDay).filter(HabitDay.habit_id == habit.id).all()
    done = sorted(date.fromisoformat(d.day) for d in days if d.completed)
    completed_set = set(done)

    longest_streak, run, prev = 0, 0, None
    for d in done:
        run = run + 1 if prev is not None and (d - prev).days == 1 else 1
        longest_streak = max(longest_streak, run)
        prev = d

    # The current streak ends today, or yesterday if today isn't done yet.
    current_streak = 0
    today = _today_utc()
    cursor = today if today in completed_set else today - timedelta(days=1)
    while cursor in completed_set:
        current_streak += 1
        cursor -= timedelta(days=1)

    total_days = len(days)
    last_done = max((d for d in days if d.completed), key=lambda d: d.day, default=None)
    return HabitSummary(
        habit_id=_public_id(habit),
        habit_name=habit.name,
        total_days=total_days,
        completed_days=len(done),
        current_streak=current_streak,
        longest_streak=longest_streak,
        completion_rate=round(len(done) / total_days, 4) if total_days else 0.0,
        last_completed=_utc(last_done.logged_at) if last_done else None,
    )


def _habit_response(db: Session, habit: HabitRecord) -> "HabitResponse":
    return HabitResponse(
        id=_public_id(habit),
        name=habit.name,
        description=habit.description or "",
        category=habit.category,
        created_date=_utc(habit.created_at),
        entries=[],
        summary=_compute_summary(db, habit),
    )


# ============================================================================
# STANDARDIZED RESPONSE MODELS FOR v2
# ============================================================================


class HabitEntry(BaseModel):
    """Single habit tracking entry."""

    id: str
    habit_name: str
    category: str
    date: datetime
    completed: bool
    notes: Optional[str] = None
    streak_days: int = 0


class HabitSummary(BaseModel):
    """Habit tracking summary."""

    habit_id: str
    habit_name: str
    total_days: int
    completed_days: int
    current_streak: int
    longest_streak: int
    completion_rate: float
    last_completed: Optional[datetime] = None


class HabitResponse(BaseModel):
    """Complete habit with entries and summary."""

    id: str
    name: str
    description: str
    category: str
    created_date: datetime
    entries: List[HabitEntry]
    summary: HabitSummary


class CreateHabitBody(BaseModel):
    name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    frequency: Optional[str] = None
    description: Optional[str] = None


class LogHabitEntryBody(BaseModel):
    habit_id: str | int = Field(..., description="Habit identifier")
    completed: bool
    note: Optional[str] = None


# ============================================================================
# ENDPOINTS
# ============================================================================


@router.post("/create", response_model=ApiResponse[HabitResponse])
async def create_habit(
    request: Request,
    body: Optional[CreateHabitBody] = Body(default=None),
    # Back-compat (query params) for older clients
    name: Optional[str] = None,
    category: Optional[str] = None,
    description: Optional[str] = None,
    owner: str = Depends(habits_owner),
    db: Session = Depends(get_db),
) -> ApiResponse[HabitResponse]:
    """Create a new habit to track."""
    request_id = request.state.request_id
    habit_name = ((body.name if body else name) or "").strip()
    habit_category = ((body.category if body else category) or "").strip()
    habit_description = (
        body.description if body and body.description is not None else description
    ) or ""
    if not habit_name or not habit_category:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_HABIT",
                "message": "Habit name and category are required",
            },
        )

    record = HabitRecord(
        owner_id=owner,
        name=habit_name[:120],
        description=habit_description.strip(),
        category=habit_category[:40],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("Created habit", request_id=request_id, category=record.category)
    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        data=_habit_response(db, record),
        message=f"Habit '{record.name}' created successfully",
        request_id=request_id,
    )


@router.post("/log-entry", response_model=ApiResponse[HabitEntry])
async def log_habit_entry(
    request: Request,
    body: Optional[LogHabitEntryBody] = Body(default=None),
    # Back-compat (query params)
    habit_id: Optional[str] = None,
    completed: Optional[bool] = None,
    notes: Optional[str] = None,
    owner: str = Depends(habits_owner),
    db: Session = Depends(get_db),
) -> ApiResponse[HabitEntry]:
    """Mark a habit done (or not done) for today."""
    request_id = request.state.request_id
    resolved_id = str((body.habit_id if body else habit_id) or "").strip()
    resolved_completed = body.completed if body else completed
    resolved_notes = body.note if body else notes
    if not resolved_id or resolved_completed is None:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_HABIT_LOG",
                "message": "habit_id and completed are required",
            },
        )

    habit = _find_habit(db, owner, resolved_id)
    if habit is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "HABIT_NOT_FOUND", "message": "Habit not found"},
        )

    today = _today_utc().isoformat()
    day = (
        db.query(HabitDay)
        .filter(HabitDay.habit_id == habit.id, HabitDay.day == today)
        .first()
    )
    if day is None:
        day = HabitDay(habit_id=habit.id, day=today)
        db.add(day)
    day.completed = bool(resolved_completed)
    day.notes = resolved_notes
    day.logged_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(day)

    summary = _compute_summary(db, habit)
    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        data=HabitEntry(
            id=f"entry_{day.id}",
            habit_name=habit.name,
            category=habit.category,
            date=_utc(day.logged_at),
            completed=day.completed,
            notes=day.notes,
            streak_days=summary.current_streak,
        ),
        message="Habit entry logged successfully",
        request_id=request_id,
    )


@router.get("/habit/{habit_id}", response_model=ApiResponse[HabitSummary])
async def get_habit_summary(
    request: Request,
    habit_id: str,
    owner: str = Depends(habits_owner),
    db: Session = Depends(get_db),
) -> ApiResponse[HabitSummary]:
    """Completion rate and streaks for one habit."""
    habit = _find_habit(db, owner, habit_id)
    if habit is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "HABIT_NOT_FOUND", "message": "Habit not found"},
        )
    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        data=_compute_summary(db, habit),
        message="Habit summary retrieved successfully",
        request_id=request.state.request_id,
    )


@router.get("/list", response_model=ApiResponse[List[HabitResponse]])
async def list_habits(
    request: Request,
    owner: str = Depends(habits_owner),
    db: Session = Depends(get_db),
) -> ApiResponse[List[HabitResponse]]:
    """This install's habits, newest first."""
    rows = (
        db.query(HabitRecord)
        .filter(HabitRecord.owner_id == owner)
        .order_by(HabitRecord.created_at.desc(), HabitRecord.id.desc())
        .all()
    )
    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        data=[_habit_response(db, r) for r in rows],
        message="Habits retrieved successfully",
        request_id=request.state.request_id,
    )


@router.delete("/habit/{habit_id}", response_model=ApiResponse[dict])
async def delete_habit(
    request: Request,
    habit_id: str,
    owner: str = Depends(habits_owner),
    db: Session = Depends(get_db),
) -> ApiResponse[dict]:
    """Delete one of this install's habits and its history."""
    habit = _find_habit(db, owner, habit_id)
    if habit is not None:
        db.query(HabitDay).filter(HabitDay.habit_id == habit.id).delete()
        db.delete(habit)
        db.commit()
    return ApiResponse(
        status=ResponseStatus.SUCCESS,
        data={"deleted": habit is not None},
        message="Habit deleted",
        request_id=request.state.request_id,
    )
