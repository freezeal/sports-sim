from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession
from app.domain.attributes import ATTRIBUTE_SETS, attribute_set_for
from app.domain.rating_engine import compute_rating_from_raw
from app.models import League, Player, PlayerRating, Sport, Team
from app.schemas.sports import (
    AttributeSetRead,
    LeagueRead,
    PlayerDetail,
    PlayerRatingRead,
    SportRead,
    TeamDetail,
    TeamRead,
)
from app.services import matches as match_service
from app.services.adapters.base import AdapterError, ApiKeyMissing
from app.services.sync import sync_league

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


@router.get("/leagues/{code}/standings")
def get_league_standings(code: str, db: DbSession):
    """종료된 가상 경기 기준 리그 순위표."""
    try:
        return match_service.compute_league_standings(db, code)
    except match_service.MatchError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.post("/leagues/{code}/rounds/generate", status_code=status.HTTP_201_CREATED)
def generate_round(code: str, db: DbSession):
    """해당 축구 리그 팀들로 1개 라운드 경기를 일괄 생성한다."""
    try:
        created = match_service.generate_league_round(db, code)
        db.commit()
    except match_service.MatchError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return {"league_code": code.upper(), "created_count": len(created), "match_ids": [m.id for m in created]}


@router.post("/leagues/{code}/sync")
def sync_league_rosters(code: str, db: DbSession):
    """무료 외부 API로 리그 구단/선수/감독 데이터를 동기화한다."""
    league = db.scalar(select(League).options(joinedload(League.sport)).where(League.code == code.upper()))
    if league is None:
        raise _not_found("리그")
    try:
        result = sync_league(db, league)
        db.commit()
    except ApiKeyMissing as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except AdapterError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    return {
        "league_code": result.league_code,
        "source": result.source,
        "teams_synced": result.teams_synced,
        "players_synced": result.players_synced,
    }


@router.post("/players/{player_id}/recalculate", response_model=PlayerRatingRead)
def recalculate_player_rating(player_id: int, raw_stats: dict[str, Any] = Body(...), db: DbSession = ...):
    """원시 경기 기록으로 선수 능력치를 재계산해 저장한다."""
    player = db.scalar(
        select(Player)
        .where(Player.id == player_id)
        .options(joinedload(Player.team).joinedload(Team.league).joinedload(League.sport), selectinload(Player.ratings))
    )
    if player is None or player.team is None:
        raise _not_found("선수")

    league = player.team.league
    attr_set = attribute_set_for(league.sport.code, player.position_group)
    attrs, ovr = compute_rating_from_raw(attr_set.key, raw_stats)

    rating = db.scalar(
        select(PlayerRating).where(PlayerRating.player_id == player.id, PlayerRating.season == league.current_season)
    )
    if rating is None:
        rating = PlayerRating(player_id=player.id, season=league.current_season, attribute_set=attr_set.key)
    rating.attributes = attrs
    rating.overall = ovr
    rating.source = "manual"
    db.add(rating)
    db.commit()
    db.refresh(rating)
    return rating
