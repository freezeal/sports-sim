from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timeutil import utcnow
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.sports import League, Player, Team


class MatchStatus(StrEnum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    FINISHED = "finished"


class MatchEventType(StrEnum):
    KICKOFF = "kickoff"
    SHOT = "shot"
    SHOT_ON_TARGET = "shot_on_target"
    GOAL = "goal"
    YELLOW_CARD = "yellow_card"
    SUBSTITUTION = "substitution"
    FULLTIME = "fulltime"


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"), index=True)
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)

    status: Mapped[MatchStatus] = mapped_column(
        Enum(
            MatchStatus,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        ),
        default=MatchStatus.SCHEDULED,
        index=True,
    )
    minute: Mapped[int] = mapped_column(default=0)
    home_score: Mapped[int] = mapped_column(default=0)
    away_score: Mapped[int] = mapped_column(default=0)

    # 현재(최신) 배당률
    home_odds: Mapped[float] = mapped_column(default=2.0)
    draw_odds: Mapped[float] = mapped_column(default=3.2)
    away_odds: Mapped[float] = mapped_column(default=3.5)
    over_2_5_odds: Mapped[float] = mapped_column(default=1.85)
    under_2_5_odds: Mapped[float] = mapped_column(default=1.95)
    btts_yes_odds: Mapped[float] = mapped_column(default=1.80)
    btts_no_odds: Mapped[float] = mapped_column(default=1.95)

    # 재현 가능성(디버깅/검증)용 난수 시드
    seed: Mapped[int]
    started_at: Mapped[datetime | None] = mapped_column(default=None)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    league: Mapped["League"] = relationship()
    home_team: Mapped["Team"] = relationship(foreign_keys=[home_team_id])
    away_team: Mapped["Team"] = relationship(foreign_keys=[away_team_id])
    events: Mapped[list["MatchEvent"]] = relationship(
        back_populates="match", order_by="MatchEvent.id.desc()", cascade="all, delete-orphan"
    )
    odds_snapshots: Mapped[list["OddsSnapshot"]] = relationship(
        back_populates="match", order_by="OddsSnapshot.id.asc()", cascade="all, delete-orphan"
    )


class MatchEvent(Base):
    __tablename__ = "match_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    minute: Mapped[int]
    event_type: Mapped[MatchEventType] = mapped_column(
        Enum(
            MatchEventType,
            native_enum=False,
            length=24,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        )
    )
    team_side: Mapped[str] = mapped_column(String(10))  # home | away | neutral
    player_id: Mapped[int | None] = mapped_column(ForeignKey("players.id"), default=None)
    description: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    match: Mapped[Match] = relationship(back_populates="events")
    player: Mapped["Player | None"] = relationship()

    @property
    def player_name(self) -> str | None:
        return self.player.name if self.player else None


class OddsSnapshot(Base):
    __tablename__ = "odds_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    minute: Mapped[int]
    home_odds: Mapped[float]
    draw_odds: Mapped[float]
    away_odds: Mapped[float]
    home_prob: Mapped[float]
    draw_prob: Mapped[float]
    away_prob: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    match: Mapped[Match] = relationship(back_populates="odds_snapshots")
