from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession
from app.domain.attributes import ATTRIBUTE_SETS
from app.models import League, Player, Sport, Team
from app.schemas.sports import (
    AttributeSetRead,
    LeagueRead,
    PlayerDetail,
    SportRead,
    TeamDetail,
    TeamRead,
)

router = APIRouter(tags=["sports"])


def _not_found(what: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"{what}을(를) 찾을 수 없습니다.")


@router.get("/sports", response_model=list[SportRead])
def list_sports(db: DbSession):
    return db.scalars(select(Sport).order_by(Sport.id)).all()


@router.get("/leagues", response_model=list[LeagueRead])
def list_leagues(db: DbSession, sport: str | None = Query(None, description="soccer | baseball | basketball")):
    stmt = select(League).join(League.sport).options(joinedload(League.sport)).where(League.is_active)
    if sport:
        stmt = stmt.where(Sport.code == sport)
    return db.scalars(stmt.order_by(League.id)).all()


@router.get("/leagues/{code}", response_model=LeagueRead)
def get_league(code: str, db: DbSession):
    league = db.scalar(select(League).options(joinedload(League.sport)).where(League.code == code.upper()))
    if league is None:
        raise _not_found("리그")
    return league


@router.get("/leagues/{code}/teams", response_model=list[TeamRead])
def list_league_teams(code: str, db: DbSession):
    league = db.scalar(select(League).where(League.code == code.upper()))
    if league is None:
        raise _not_found("리그")
    return db.scalars(select(Team).where(Team.league_id == league.id).order_by(Team.name)).all()


@router.get("/teams/{team_id}", response_model=TeamDetail)
def get_team(team_id: int, db: DbSession):
    team = db.scalar(
        select(Team)
        .where(Team.id == team_id)
        .options(
            joinedload(Team.league).joinedload(League.sport),
            joinedload(Team.manager),
            selectinload(Team.players).selectinload(Player.ratings),
        )
    )
    if team is None:
        raise _not_found("팀")
    return team


@router.get("/players/{player_id}", response_model=PlayerDetail)
def get_player(player_id: int, db: DbSession):
    player = db.scalar(select(Player).where(Player.id == player_id).options(selectinload(Player.ratings)))
    if player is None:
        raise _not_found("선수")
    return player


@router.get("/meta/attributes", response_model=list[AttributeSetRead])
def list_attribute_sets():
    """종목/포지션별 능력치 정의 (프론트엔드 라벨 표시용)."""
    return [
        AttributeSetRead(
            key=s.key,
            label_ko=s.label_ko,
            attributes=[{"key": a.key, "label_ko": a.label_ko, "description": a.description} for a in s.attributes],
        )
        for s in ATTRIBUTE_SETS.values()
    ]
