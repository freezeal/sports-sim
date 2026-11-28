from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.bet import BetPick, BetStatus
from app.schemas.matches import MatchRead


class BetCreate(BaseModel):
    match_id: int
    pick: BetPick
    stake: int = Field(ge=100, le=10_000_000)


class BetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    match_id: int
    pick: BetPick
    stake: int
    odds: float
    potential_payout: int
    payout: int
    placed_minute: int
    status: BetStatus
    settled_at: datetime | None
    created_at: datetime
    match: MatchRead


class BetPlaceResponse(BaseModel):
    bet: BetRead
    balance: int
