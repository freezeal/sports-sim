from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timeutil import utcnow
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.sports import Team
    from app.models.user import User


class UserScoutProfile(Base):
    """유저의 스카우팅 RPG 프로필."""

    __tablename__ = "user_scout_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)

    level: Mapped[int] = mapped_column(default=1)
    xp: Mapped[int] = mapped_column(default=0)
    stat_points: Mapped[int] = mapped_column(default=0)

    # 기본 4대 능력치 (아이템 보너스 제외 순수 값)
    potential_eye: Mapped[int] = mapped_column(default=30)  # 잠재 능력 파악
    current_eye: Mapped[int] = mapped_column(default=30)    # 현재 능력 파악
    tactical_iq: Mapped[int] = mapped_column(default=30)    # 전술 이해도
    intel: Mapped[int] = mapped_column(default=30)          # 정보력

    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship()


class TeamFollow(Base):
    """유저가 팔로우(관심 등록)한 구단."""

    __tablename__ = "team_follows"
    __table_args__ = (UniqueConstraint("user_id", "team_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    team: Mapped["Team"] = relationship()


class ScoutReveal(Base):
    """유저가 스카우팅으로 해금한 선수/감독 정보."""

    __tablename__ = "scout_reveals"
    __table_args__ = (UniqueConstraint("user_id", "target_type", "target_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[str] = mapped_column(String(16))  # player | manager
    target_id: Mapped[int] = mapped_column(index=True)
    accuracy: Mapped[str] = mapped_column(String(16))  # exact | approx
    revealed_at: Mapped[datetime] = mapped_column(default=utcnow)
