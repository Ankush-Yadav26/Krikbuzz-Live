from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# --- Auth ---
class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: EmailStr) -> str:
        return str(v).strip().lower()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: EmailStr) -> str:
        return str(v).strip().lower()


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    token: str
    user: UserOut


# --- Balls ---
class BallOut(BaseModel):
    id: int
    match_id: str
    seq: int
    innings: int
    display_innings: int = 1
    over_number: int
    ball_number: int
    over_notation: str
    batsman: str
    bowler: str
    runs: int
    extras: int
    extra_type: Optional[str] = None
    is_wicket: bool
    dismissal_type: Optional[str] = None
    dismissed_batsman: Optional[str] = None
    is_legal_delivery: bool
    total_runs: int
    commentary: Optional[str] = None
    commentary_status: str
    event_label: str
    created_at: datetime


class BallsResponse(BaseModel):
    balls: list[BallOut]


# --- Matches & Scorecard ---
class ScoreSummaryOut(BaseModel):
    match_id: str
    innings: int
    display_innings: int
    batting_team: str
    bowling_team: str
    runs: int
    wickets: int
    legal_balls: int
    overs: str
    run_rate: float
    required_run_rate: Optional[float] = None
    target: Optional[int] = None
    runs_needed: Optional[int] = None
    balls_remaining: Optional[int] = None
    extras: int
    last_seq: int
    current_over: int
    next_open_over: int
    status: str
    result_text: Optional[str] = None


class MatchOut(BaseModel):
    id: str
    match_name: str
    team_a: str
    team_b: str
    total_overs: int
    status: str
    current_innings: int
    display_innings: int
    cycle_start_innings: int
    batting_team: str
    bowling_team: str
    target: Optional[int] = None
    result_text: Optional[str] = None
    venue: str
    created_at: datetime
    updated_at: datetime
    score: Optional[ScoreSummaryOut] = None
    simulator_running: bool = False


class MatchUpdateRequest(BaseModel):
    match_name: Optional[str] = Field(default=None, min_length=3, max_length=200)
    team_a: Optional[str] = Field(default=None, min_length=2, max_length=100)
    team_b: Optional[str] = Field(default=None, min_length=2, max_length=100)
    venue: Optional[str] = Field(default=None, min_length=2, max_length=200)
    total_overs: Optional[int] = Field(default=None, ge=1, le=50)


# --- Predictions ---
PredictionBucket = Literal["0-5", "6-10", "11+"]


class PredictionCreateRequest(BaseModel):
    innings: int = Field(..., ge=1)
    over: int = Field(..., ge=1, le=50)
    bucket: PredictionBucket


class PredictionOut(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    match_id: str
    innings: int
    over: int
    over_number: int
    bucket: str
    points: Optional[int] = None
    actual_runs: Optional[int] = None
    actual_bucket: Optional[str] = None
    is_scored: bool
    created_at: datetime


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    name: str
    points: int
    total_predictions: int
    scored_predictions: int
    exact_hits: int


class LeaderboardResponse(BaseModel):
    match_id: str
    leaderboard: list[LeaderboardEntry]


# --- Chat ---
class ChatCreateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def clean_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty")
        return cleaned


class ChatOut(BaseModel):
    id: int
    user_id: int
    user_name: str
    user_role: str = "fan"
    match_id: str
    text: str
    moderation_status: str
    moderation_reason: Optional[str] = None
    created_at: datetime


# --- Ask the Match ---
class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)

    @field_validator("question")
    @classmethod
    def clean_question(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Question is too short")
        return cleaned


class AskResponse(BaseModel):
    answer: str
    grounded: bool = True
    source: str = "groq"


# --- Simulator ---
class SimulatorRequest(BaseModel):
    action: Optional[Literal["start", "stop", "status", "step"]] = "start"


class SimulatorStatusResponse(BaseModel):
    match_id: str
    running: bool
    interval_seconds: float
    last_seq: int
    status: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)

