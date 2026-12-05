from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.match import MatchEventType, MatchStatus


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MatchCreate(BaseModel):
    home_team_id: int
    away_team_id: int
    seed: int | None = None


class MatchTickRequest(BaseModel):
    minutes: int = Field(5, ge=1, le=90)


class MatchTeamBrief(_ORM):
    id: int
    name: str
    short_name: str | None


class MatchLeagueBrief(_ORM):
    id: int
    code: str
    name_ko: str


class MatchEventRead(_ORM):
    id: int
    minute: int
    event_type: MatchEventType
    team_side: str
    player_id: int | None
    player_name: str | None = None
    description: str
    created_at: datetime


class OddsSnapshotRead(_ORM):
    minute: int
    home_odds: float
    draw_odds: float
    away_odds: float
    home_prob: float
    draw_prob: float
    away_prob: float


class MatchRead(_ORM):
    id: int
    league: MatchLeagueBrief
    home_team: MatchTeamBrief
    away_team: MatchTeamBrief
    status: MatchStatus
    minute: int
    home_score: int
    away_score: int
    home_odds: float
    draw_odds: float
    away_odds: float
    over_2_5_odds: float
    under_2_5_odds: float
    btts_yes_odds: float
    btts_no_odds: float
    created_at: datetime


class MatchDetail(MatchRead):
    events: list[MatchEventRead]
    odds_snapshots: list[OddsSnapshotRead]


class SimulationRequest(BaseModel):
    home_team_id: int
    away_team_id: int
    minute: int = Field(0, ge=0, le=89)
    home_score: int = Field(0, ge=0, le=30)
    away_score: int = Field(0, ge=0, le=30)
    iterations: int = Field(2000, ge=100, le=10000)


class TeamStrengthRead(BaseModel):
    team_id: int
    team_name: str
    attack: float
    defense: float
    midfield: float
    goalkeeping: float
    late_focus: float
    aggression: float


class ScorelineProbRead(BaseModel):
    home_score: int
    away_score: int
    probability: float


class SimulationResponse(BaseModel):
    home_team: TeamStrengthRead
    away_team: TeamStrengthRead
    iterations: int
    home_win_prob: float
    draw_prob: float
    away_win_prob: float
    home_odds: float
    draw_odds: float
    away_odds: float
    over_2_5_odds: float
    under_2_5_odds: float
    btts_yes_odds: float
    btts_no_odds: float
    expected_home_goals: float
    expected_away_goals: float
    home_coverage: int
    away_coverage: int
    uncertainty_pct: int
    confidence_label: str
    top_scores: list[ScorelineProbRead]
