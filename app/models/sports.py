from datetime import date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timeutil import utcnow
from app.db.base import Base


class SportCode(StrEnum):
    SOCCER = "soccer"
    BASEBALL = "baseball"
    BASKETBALL = "basketball"


class Sport(Base):
    __tablename__ = "sports"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(50))
    name_ko: Mapped[str] = mapped_column(String(50))

    leagues: Mapped[list["League"]] = relationship(back_populates="sport", order_by="League.id")


class League(Base):
    __tablename__ = "leagues"

    id: Mapped[int] = mapped_column(primary_key=True)
    sport_id: Mapped[int] = mapped_column(ForeignKey("sports.id"), index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)  # 예: EPL, KBO
    name: Mapped[str] = mapped_column(String(100))
    name_ko: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(50))
    current_season: Mapped[str] = mapped_column(String(9))  # "2026" 또는 "2026-27"
    # 외부 데이터 소스별 식별자. 예: {"football_data": "PL", "api_sports": 39}
    external_ids: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)

    sport: Mapped[Sport] = relationship(back_populates="leagues")
    teams: Mapped[list["Team"]] = relationship(back_populates="league", order_by="Team.name")

    @property
    def sport_code(self) -> str:
        return self.sport.code


class Team(Base):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("league_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    short_name: Mapped[str | None] = mapped_column(String(20))
    city: Mapped[str | None] = mapped_column(String(100))
    external_ids: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_demo: Mapped[bool] = mapped_column(default=False)  # 시드용 가상 데이터 여부

    league: Mapped[League] = relationship(back_populates="teams")
    players: Mapped[list["Player"]] = relationship(back_populates="team", order_by="Player.id")
    manager: Mapped["Manager | None"] = relationship(back_populates="team", uselist=False)


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    # 세부 포지션 (예: CB, SS, PG)
    position: Mapped[str] = mapped_column(String(10))
    # 능력치 세트 결정용 포지션 그룹 (축구 GK/DF/MF/FW, 야구 P/C/IF/OF, 농구 G/F/C)
    position_group: Mapped[str] = mapped_column(String(5))
    shirt_number: Mapped[int | None]
    nationality: Mapped[str | None] = mapped_column(String(50))
    birth_date: Mapped[date | None]
    external_ids: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)

    team: Mapped[Team | None] = relationship(back_populates="players")
    ratings: Mapped[list["PlayerRating"]] = relationship(
        back_populates="player", order_by="PlayerRating.season.desc()", cascade="all, delete-orphan"
    )

    @property
    def current_rating(self) -> "PlayerRating | None":
        return self.ratings[0] if self.ratings else None


class PlayerRating(Base):
    """시즌별 선수 능력치(0~100). 종목/포지션별 키 목록은 app.domain.attributes 참고."""

    __tablename__ = "player_ratings"
    __table_args__ = (UniqueConstraint("player_id", "season"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    season: Mapped[str] = mapped_column(String(9))
    attribute_set: Mapped[str] = mapped_column(String(30))  # 예: soccer_outfield
    attributes: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    overall: Mapped[int]
    source: Mapped[str] = mapped_column(String(20))  # api | manual | demo
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    player: Mapped[Player] = relationship(back_populates="ratings")


class Manager(Base):
    """감독. 능력치는 경기 엔진에서 교체 타이밍, 전술 변경, 후반 집중력 보정 등에 사용."""

    __tablename__ = "managers"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    nationality: Mapped[str | None] = mapped_column(String(50))
    attributes: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    overall: Mapped[int] = mapped_column(default=50)
    source: Mapped[str] = mapped_column(String(20), default="manual")
    external_ids: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    team: Mapped[Team | None] = relationship(back_populates="manager")
