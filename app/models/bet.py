from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timeutil import utcnow
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.match import Match
    from app.models.user import User


class BetPick(StrEnum):
    HOME = "home"
    DRAW = "draw"
    AWAY = "away"
    OVER_2_5 = "over_2_5"
    UNDER_2_5 = "under_2_5"
    BTTS_YES = "btts_yes"
    BTTS_NO = "btts_no"


class BetStatus(StrEnum):
    PENDING = "pending"
    WON = "won"
    LOST = "lost"
    REFUNDED = "refunded"


class Bet(Base):
    __tablename__ = "bets"
    __table_args__ = (CheckConstraint("stake > 0", name="bet_stake_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)

    pick: Mapped[BetPick] = mapped_column(
        Enum(
            BetPick,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        )
    )
    stake: Mapped[int]
    odds: Mapped[float]
    potential_payout: Mapped[int]
    payout: Mapped[int] = mapped_column(default=0)
    placed_minute: Mapped[int] = mapped_column(default=0)

    status: Mapped[BetStatus] = mapped_column(
        Enum(
            BetStatus,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        ),
        default=BetStatus.PENDING,
        index=True,
    )
    settled_at: Mapped[datetime | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)

    user: Mapped["User"] = relationship()
    match: Mapped["Match"] = relationship()
