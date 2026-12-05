from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.models import League, Match, MatchEvent, MatchStatus, User
from app.schemas.matches import (
    MatchCreate,
    MatchDetail,
    MatchRead,
    MatchTickRequest,
    SimulationRequest,
    SimulationResponse,
)
from app.services import matches as match_service

router = APIRouter(tags=["matches"])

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


def _load_match_read(db: DbSession, match_id: int) -> Match:
    match = db.scalar(
        select(Match)
        .where(Match.id == match_id)
        .options(
            joinedload(Match.league),
            joinedload(Match.home_team),
            joinedload(Match.away_team),
            selectinload(Match.events).joinedload(MatchEvent.player),
            selectinload(Match.odds_snapshots),
        )
    )
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "경기를 찾을 수 없습니다.")
    return match


@router.get("/matches", response_model=list[MatchRead])
def list_matches(
    db: DbSession,
    league: str | None = Query(None, description="리그 코드 (예: EPL)"),
    match_status: MatchStatus | None = Query(None, alias="status"),
    limit: int = Query(20, ge=1, le=50),
):
    stmt = (
        select(Match)
        .join(Match.league)
        .options(
            joinedload(Match.league),
            joinedload(Match.home_team),
            joinedload(Match.away_team),
        )
    )
    if league:
        stmt = stmt.where(League.code == league.upper())
    if match_status:
        stmt = stmt.where(Match.status == match_status)
    return db.scalars(stmt.order_by(Match.id.desc()).limit(limit)).all()


@router.post("/matches", response_model=MatchDetail, status_code=status.HTTP_201_CREATED)
def create_match(payload: MatchCreate, db: DbSession):
    """새 축구 가상 경기를 생성하고 초기 배당을 계산한다."""
    try:
        match = match_service.create_soccer_match(
            db, payload.home_team_id, payload.away_team_id, seed=payload.seed
        )
        db.commit()
    except match_service.MatchError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return _load_match_read(db, match.id)


@router.get("/matches/{match_id}", response_model=MatchDetail)
def get_match(match_id: int, db: DbSession):
    return _load_match_read(db, match_id)


@router.post("/matches/{match_id}/tick", response_model=MatchDetail)
def tick_match(match_id: int, payload: MatchTickRequest, db: DbSession):
    """가상 경기를 지정한 분만큼 진행시키고 라이브 배당을 갱신한다."""
    try:
        match_service.tick_soccer_match(db, match_id, step_minutes=payload.minutes)
        db.commit()
    except match_service.MatchError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return _load_match_read(db, match_id)


@router.post("/simulations/soccer", response_model=SimulationResponse)
def run_soccer_simulation(
    payload: SimulationRequest,
    db: DbSession,
    user: User | None = Depends(_get_optional_user),
):
    """사용자 '내 시뮬레이션' API. 스카우팅 파악률에 따라 신뢰도(오차 범위)가 달라진다."""
    try:
        h_str, a_str, summary, meta = match_service.run_user_simulation(
            db,
            payload.home_team_id,
            payload.away_team_id,
            minute=payload.minute,
            home_score=payload.home_score,
            away_score=payload.away_score,
            iterations=payload.iterations,
            user_id=user.id if user else None,
        )
    except match_service.MatchError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return SimulationResponse(
        home_team=asdict(h_str),
        away_team=asdict(a_str),
        iterations=summary.iterations,
        home_win_prob=summary.home_win_prob,
        draw_prob=summary.draw_prob,
        away_win_prob=summary.away_win_prob,
        home_odds=summary.home_odds,
        draw_odds=summary.draw_odds,
        away_odds=summary.away_odds,
        over_2_5_odds=summary.over_2_5_odds,
        under_2_5_odds=summary.under_2_5_odds,
        btts_yes_odds=summary.btts_yes_odds,
        btts_no_odds=summary.btts_no_odds,
        expected_home_goals=summary.expected_home_goals,
        expected_away_goals=summary.expected_away_goals,
        home_coverage=meta["home_coverage"],
        away_coverage=meta["away_coverage"],
        uncertainty_pct=meta["uncertainty_pct"],
        confidence_label=meta["confidence_label"],
        top_scores=[asdict(s) for s in summary.top_scores],
    )
