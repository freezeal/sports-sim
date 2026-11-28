from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentUser, DbSession
from app.models import Bet, BetStatus, Match
from app.schemas.bets import BetCreate, BetPlaceResponse, BetRead
from app.services import bets as bet_service
from app.services.wallet import InsufficientFunds

router = APIRouter(prefix="/bets", tags=["bets"])


@router.post("", response_model=BetPlaceResponse, status_code=status.HTTP_201_CREATED)
def create_bet(payload: BetCreate, user: CurrentUser, db: DbSession):
    """게임머니를 걸고 경기 예측에 참여한다."""
    try:
        bet, balance = bet_service.place_bet(db, user, payload.match_id, payload.pick, payload.stake)
        db.commit()
    except InsufficientFunds as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except bet_service.BetError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    loaded = db.scalar(
        select(Bet)
        .where(Bet.id == bet.id)
        .options(
            joinedload(Bet.match).joinedload(Match.league),
            joinedload(Bet.match).joinedload(Match.home_team),
            joinedload(Bet.match).joinedload(Match.away_team),
        )
    )
    return BetPlaceResponse(bet=BetRead.model_validate(loaded), balance=balance)


@router.get("", response_model=list[BetRead])
def list_my_bets(
    user: CurrentUser,
    db: DbSession,
    match_id: int | None = Query(None),
    bet_status: BetStatus | None = Query(None, alias="status"),
    limit: int = Query(30, ge=1, le=100),
):
    return bet_service.list_user_bets(db, user.id, match_id=match_id, status_filter=bet_status, limit=limit)
