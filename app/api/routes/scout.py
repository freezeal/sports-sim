from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.models import TeamFollow, User
from app.services import scout as scout_service
from app.services.wallet import InsufficientFunds

router = APIRouter(prefix="/scout", tags=["scout"])

_optional_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{get_settings().api_prefix}/auth/login", auto_error=False
)


def _get_optional_user(db: DbSession, token: str | None = Depends(_optional_oauth2)) -> User | None:
    if not token:
        return None
    sub = decode_access_token(token)
    if sub is None or not sub.isdigit():
        return None
    return db.get(User, int(sub))


class AllocateStatRequest(BaseModel):
    stat_key: str
    points: int = Field(1, ge=1, le=20)


@router.get("/profile")
def get_scout_profile(user: CurrentUser, db: DbSession):
    eff = scout_service.get_effective_stats(db, user.id)
    db.commit()
    p = eff.profile
    return {
        "level": p.level,
        "xp": p.xp,
        "next_level_xp": eff.next_level_xp,
        "stat_points": p.stat_points,
        "base": {
            "potential_eye": p.potential_eye,
            "current_eye": p.current_eye,
            "tactical_iq": p.tactical_iq,
            "intel": p.intel,
        },
        "item_bonuses": eff.bonuses,
        "total": eff.total,
    }


@router.post("/profile/allocate")
def allocate_stat(payload: AllocateStatRequest, user: CurrentUser, db: DbSession):
    try:
        eff = scout_service.allocate_stat_point(db, user.id, payload.stat_key, payload.points)
        db.commit()
    except scout_service.ScoutError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    p = eff.profile
    return {
        "level": p.level,
        "xp": p.xp,
        "next_level_xp": eff.next_level_xp,
        "stat_points": p.stat_points,
        "base": {
            "potential_eye": p.potential_eye,
            "current_eye": p.current_eye,
            "tactical_iq": p.tactical_iq,
            "intel": p.intel,
        },
        "item_bonuses": eff.bonuses,
        "total": eff.total,
    }


@router.get("/follows")
def list_followed_teams(user: CurrentUser, db: DbSession):
    follows = db.scalars(
        select(TeamFollow)
        .where(TeamFollow.user_id == user.id)
        .options(joinedload(TeamFollow.team))
        .order_by(TeamFollow.id.desc())
    ).all()
    return [{"team_id": f.team_id, "team_name": f.team.name, "short_name": f.team.short_name} for f in follows]


@router.post("/teams/{team_id}/follow")
def toggle_follow(team_id: int, user: CurrentUser, db: DbSession):
    try:
        followed = scout_service.toggle_follow_team(db, user.id, team_id)
        db.commit()
    except scout_service.ScoutError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    return {"team_id": team_id, "is_followed": followed}


@router.get("/teams/{team_id}")
def get_fog_team(team_id: int, db: DbSession, user: User | None = Depends(_get_optional_user)):
    try:
        return scout_service.get_fog_team_detail(db, user.id if user else None, team_id)
    except scout_service.ScoutError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.post("/teams/{team_id}/run")
def run_team_scouting(team_id: int, user: CurrentUser, db: DbSession):
    try:
        result = scout_service.run_scouting(db, user, team_id)
        db.commit()
    except InsufficientFunds as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except scout_service.ScoutError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    return result
