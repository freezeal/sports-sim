from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.api.deps import AdminUser, DbSession
from app.models import (
    Bet,
    BetStatus,
    League,
    Manager,
    Match,
    Player,
    ShopItem,
    Team,
    TransactionType,
    User,
    UserAsset,
    Wallet,
    WalletTransaction,
)
from app.services import wallet as wallet_service

router = APIRouter(prefix="/admin", tags=["admin"])


class BalanceAdjustRequest(BaseModel):
    amount: int = Field(..., description="양수=지급, 음수=회수 (0 불가)")
    memo: str = Field("관리자 조정", max_length=200)


@router.get("/overview")
def admin_overview(_admin: AdminUser, db: DbSession):
    return {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "total_balance": db.scalar(select(func.coalesce(func.sum(Wallet.balance), 0))) or 0,
        "leagues": db.scalar(select(func.count()).select_from(League)) or 0,
        "teams": db.scalar(select(func.count()).select_from(Team)) or 0,
        "players": db.scalar(select(func.count()).select_from(Player)) or 0,
        "managers": db.scalar(select(func.count()).select_from(Manager)) or 0,
        "matches": db.scalar(select(func.count()).select_from(Match)) or 0,
        "bets": db.scalar(select(func.count()).select_from(Bet)) or 0,
        "total_bet_stake": db.scalar(select(func.coalesce(func.sum(Bet.stake), 0))) or 0,
        "shop_items": db.scalar(select(func.count()).select_from(ShopItem)) or 0,
        "user_assets": db.scalar(select(func.count()).select_from(UserAsset)) or 0,
        "transactions": db.scalar(select(func.count()).select_from(WalletTransaction)) or 0,
    }


@router.get("/users")
def admin_list_users(_admin: AdminUser, db: DbSession, limit: int = Query(50, ge=1, le=200)):
    users = db.scalars(
        select(User).options(joinedload(User.wallet)).order_by(User.id.asc()).limit(limit)
    ).all()
    bet_counts = dict(
        db.execute(select(Bet.user_id, func.count()).group_by(Bet.user_id)).all()
    )
    asset_counts = dict(
        db.execute(select(UserAsset.user_id, func.count()).group_by(UserAsset.user_id)).all()
    )
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "is_admin": u.is_admin,
            "is_active": u.is_active,
            "balance": u.wallet.balance if u.wallet else 0,
            "bet_count": bet_counts.get(u.id, 0),
            "asset_count": asset_counts.get(u.id, 0),
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.post("/users/{user_id}/adjust-balance")
def admin_adjust_balance(
    user_id: int, payload: BalanceAdjustRequest, _admin: AdminUser, db: DbSession
):
    if payload.amount == 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "금액은 0일 수 없습니다.")
    user = db.scalar(select(User).where(User.id == user_id).options(joinedload(User.wallet)))
    if user is None or user.wallet is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "유저를 찾을 수 없습니다.")
    try:
        tx = wallet_service.apply_transaction(
            db,
            user.wallet.id,
            payload.amount,
            TransactionType.ADMIN_ADJUST,
            memo=payload.memo,
        )
        db.commit()
    except wallet_service.InsufficientFunds as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return {"user_id": user.id, "balance": tx.balance_after, "transaction_id": tx.id}


@router.get("/matches")
def admin_list_matches(_admin: AdminUser, db: DbSession, limit: int = Query(50, ge=1, le=200)):
    matches = db.scalars(
        select(Match)
        .options(
            joinedload(Match.league),
            joinedload(Match.home_team),
            joinedload(Match.away_team),
        )
        .order_by(Match.id.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": m.id,
            "league": m.league.code,
            "home_team": m.home_team.name,
            "away_team": m.away_team.name,
            "status": m.status.value,
            "minute": m.minute,
            "home_score": m.home_score,
            "away_score": m.away_score,
            "home_odds": m.home_odds,
            "draw_odds": m.draw_odds,
            "away_odds": m.away_odds,
            "seed": m.seed,
            "created_at": m.created_at,
        }
        for m in matches
    ]


@router.delete("/matches/{match_id}")
def admin_delete_match(match_id: int, _admin: AdminUser, db: DbSession):
    """경기 삭제. 미정산(PENDING) 베팅이 있으면 전액 환불 후 삭제한다."""
    match = db.scalar(
        select(Match)
        .where(Match.id == match_id)
        .options(joinedload(Match.home_team), joinedload(Match.away_team))
    )
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "경기를 찾을 수 없습니다.")

    pending_bets = db.scalars(
        select(Bet).where(Bet.match_id == match_id, Bet.status == BetStatus.PENDING)
    ).all()
    refunded = 0
    for bet in pending_bets:
        wallet_id = db.scalar(select(Wallet.id).where(Wallet.user_id == bet.user_id))
        if wallet_id is not None:
            wallet_service.apply_transaction(
                db,
                wallet_id,
                bet.stake,
                TransactionType.BET_REFUND,
                reference=f"bet:{bet.id}",
                memo=f"경기 삭제로 인한 환불 ({match.home_team.name} vs {match.away_team.name})",
            )
            refunded += 1

    db.delete(match)
    db.commit()
    return {"deleted_match_id": match_id, "refunded_bets": refunded}


@router.get("/bets")
def admin_list_bets(_admin: AdminUser, db: DbSession, limit: int = Query(50, ge=1, le=200)):
    bets = db.scalars(
        select(Bet)
        .options(
            joinedload(Bet.user),
            joinedload(Bet.match).joinedload(Match.home_team),
            joinedload(Bet.match).joinedload(Match.away_team),
        )
        .order_by(Bet.id.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": b.id,
            "username": b.user.username,
            "match_id": b.match_id,
            "match_label": f"{b.match.home_team.name} vs {b.match.away_team.name}",
            "pick": b.pick.value,
            "stake": b.stake,
            "odds": b.odds,
            "potential_payout": b.potential_payout,
            "payout": b.payout,
            "status": b.status.value,
            "placed_minute": b.placed_minute,
            "created_at": b.created_at,
        }
        for b in bets
    ]


@router.get("/transactions")
def admin_list_transactions(
    _admin: AdminUser, db: DbSession, limit: int = Query(50, ge=1, le=200)
):
    rows = db.execute(
        select(WalletTransaction, User.username)
        .join(Wallet, WalletTransaction.wallet_id == Wallet.id)
        .join(User, Wallet.user_id == User.id)
        .order_by(WalletTransaction.id.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": tx.id,
            "username": username,
            "type": tx.type.value,
            "amount": tx.amount,
            "balance_after": tx.balance_after,
            "reference": tx.reference,
            "memo": tx.memo,
            "created_at": tx.created_at,
        }
        for tx, username in rows
    ]


@router.get("/leagues-summary")
def admin_leagues_summary(_admin: AdminUser, db: DbSession):
    leagues = db.scalars(
        select(League).options(joinedload(League.sport)).order_by(League.id.asc())
    ).all()
    team_counts = dict(db.execute(select(Team.league_id, func.count()).group_by(Team.league_id)).all())
    player_counts = dict(
        db.execute(
            select(Team.league_id, func.count(Player.id))
            .join(Player, Player.team_id == Team.id)
            .group_by(Team.league_id)
        ).all()
    )
    return [
        {
            "id": lg.id,
            "code": lg.code,
            "name_ko": lg.name_ko,
            "sport_code": lg.sport.code,
            "season": lg.current_season,
            "teams": team_counts.get(lg.id, 0),
            "players": player_counts.get(lg.id, 0),
        }
        for lg in leagues
    ]
