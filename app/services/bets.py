"""베팅 체결 및 경기 종료 시 자동 정산 서비스."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.timeutil import utcnow
from app.models import (
    Bet,
    BetPick,
    BetStatus,
    Match,
    MatchStatus,
    TransactionType,
    User,
    Wallet,
)
from app.services import wallet as wallet_service

MIN_STAKE = 100


class BetError(Exception):
    pass


def _pick_odds(match: Match, pick: BetPick) -> float:
    mapping = {
        BetPick.HOME: match.home_odds,
        BetPick.DRAW: match.draw_odds,
        BetPick.AWAY: match.away_odds,
        BetPick.OVER_2_5: match.over_2_5_odds,
        BetPick.UNDER_2_5: match.under_2_5_odds,
        BetPick.BTTS_YES: match.btts_yes_odds,
        BetPick.BTTS_NO: match.btts_no_odds,
    }
    return mapping[pick]


def _is_winning_bet(match: Match, pick: BetPick) -> bool:
    total_goals = match.home_score + match.away_score
    both_scored = match.home_score >= 1 and match.away_score >= 1
    if pick == BetPick.HOME:
        return match.home_score > match.away_score
    if pick == BetPick.DRAW:
        return match.home_score == match.away_score
    if pick == BetPick.AWAY:
        return match.home_score < match.away_score
    if pick == BetPick.OVER_2_5:
        return total_goals >= 3
    if pick == BetPick.UNDER_2_5:
        return total_goals <= 2
    if pick == BetPick.BTTS_YES:
        return both_scored
    if pick == BetPick.BTTS_NO:
        return not both_scored
    return False


def place_bet(db: Session, user: User, match_id: int, pick: BetPick, stake: int) -> tuple[Bet, int]:
    """게임머니를 차감하고 베팅을 체결한다. (Bet, 갱신된 잔액) 반환."""
    if stake < MIN_STAKE:
        raise BetError(f"최소 참여 금액은 {MIN_STAKE:,} P입니다.")

    match = db.scalar(
        select(Match)
        .where(Match.id == match_id)
        .options(joinedload(Match.home_team), joinedload(Match.away_team))
    )
    if match is None:
        raise BetError("경기를 찾을 수 없습니다.")
    if match.status == MatchStatus.FINISHED or match.minute >= 90:
        raise BetError("종료된 경기에는 참여할 수 없습니다.")

    odds = _pick_odds(match, pick)
    potential_payout = round(stake * odds)

    bet = Bet(
        user_id=user.id,
        match_id=match.id,
        pick=pick,
        stake=stake,
        odds=odds,
        potential_payout=potential_payout,
        placed_minute=match.minute,
        status=BetStatus.PENDING,
    )
    db.add(bet)
    db.flush()

    tx = wallet_service.apply_transaction(
        db,
        user.wallet.id,
        -stake,
        TransactionType.BET_STAKE,
        reference=f"bet:{bet.id}",
        memo=f"{match.home_team.name} vs {match.away_team.name} ({pick.value} x{odds:.2f})",
        idempotency_key=f"bet_stake:{bet.id}",
    )
    return bet, tx.balance_after


def settle_match_bets(db: Session, match: Match) -> int:
    """종료된 경기의 미정산(PENDING) 베팅을 일괄 정산한다. 정산 건수 반환."""
    if match.status != MatchStatus.FINISHED:
        return 0

    pending = db.scalars(
        select(Bet).where(Bet.match_id == match.id, Bet.status == BetStatus.PENDING)
    ).all()
    if not pending:
        return 0

    now = utcnow()
    settled = 0

    for bet in pending:
        if _is_winning_bet(match, bet.pick):
            bet.status = BetStatus.WON
            bet.payout = bet.potential_payout
            bet.settled_at = now
            wallet_id = db.scalar(select(Wallet.id).where(Wallet.user_id == bet.user_id))
            if wallet_id is not None:
                wallet_service.apply_transaction(
                    db,
                    wallet_id,
                    bet.payout,
                    TransactionType.BET_PAYOUT,
                    reference=f"bet:{bet.id}",
                    memo=f"예측 적중 ({match.home_team.name} {match.home_score}:{match.away_score} {match.away_team.name})",
                    idempotency_key=f"bet_payout:{bet.id}",
                )
        else:
            bet.status = BetStatus.LOST
            bet.payout = 0
            bet.settled_at = now
        settled += 1

    db.flush()
    return settled


def list_user_bets(
    db: Session,
    user_id: int,
    *,
    match_id: int | None = None,
    status_filter: BetStatus | None = None,
    limit: int = 30,
) -> list[Bet]:
    stmt = (
        select(Bet)
        .where(Bet.user_id == user_id)
        .options(
            joinedload(Bet.match).joinedload(Match.league),
            joinedload(Bet.match).joinedload(Match.home_team),
            joinedload(Bet.match).joinedload(Match.away_team),
        )
    )
    if match_id is not None:
        stmt = stmt.where(Bet.match_id == match_id)
    if status_filter is not None:
        stmt = stmt.where(Bet.status == status_filter)
    return list(db.scalars(stmt.order_by(Bet.id.desc()).limit(limit)).all())
