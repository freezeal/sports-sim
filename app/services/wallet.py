"""게임머니 원장 서비스.

규칙
- 잔액은 오직 apply_transaction()을 통해서만 변경한다.
- 잔액 차감은 조건부 UPDATE(balance + amount >= 0)로 원자적으로 처리 → 동시 요청에도 음수 잔액 불가.
- commit은 호출자(라우터/상위 서비스)가 한다. 여러 작업을 하나의 트랜잭션으로 묶기 위함.
"""

from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.timeutil import local_today, utcnow
from app.models import Bet, BetStatus, TransactionType, User, Wallet, WalletTransaction


class WalletError(Exception):
    pass


class InsufficientFunds(WalletError):
    pass


class DuplicateTransaction(WalletError):
    pass


class NotEligibleForRelief(WalletError):
    pass


class ReliefAlreadyClaimed(WalletError):
    pass


def apply_transaction(
    db: Session,
    wallet_id: int,
    amount: int,
    tx_type: TransactionType,
    *,
    reference: str | None = None,
    memo: str | None = None,
    idempotency_key: str | None = None,
) -> WalletTransaction:
    if amount == 0:
        raise ValueError("amount는 0일 수 없습니다.")

    if idempotency_key:
        existing = db.scalar(
            select(WalletTransaction).where(WalletTransaction.idempotency_key == idempotency_key)
        )
        if existing is not None:
            raise DuplicateTransaction(idempotency_key)

    result = db.execute(
        update(Wallet)
        .where(Wallet.id == wallet_id, Wallet.balance + amount >= 0)
        .values(balance=Wallet.balance + amount, updated_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        if db.get(Wallet, wallet_id) is None:
            raise WalletError(f"지갑을 찾을 수 없습니다: {wallet_id}")
        raise InsufficientFunds("잔액이 부족합니다.")

    balance_after = db.scalar(select(Wallet.balance).where(Wallet.id == wallet_id))
    # 세션에 로드된 Wallet 객체가 있으면 다음 접근 때 DB 값을 다시 읽도록 만료
    if (cached := db.get(Wallet, wallet_id)) is not None:
        db.expire(cached, ["balance", "updated_at"])

    tx = WalletTransaction(
        wallet_id=wallet_id,
        type=tx_type,
        amount=amount,
        balance_after=balance_after,
        reference=reference,
        memo=memo,
        idempotency_key=idempotency_key,
    )
    db.add(tx)
    try:
        db.flush()
    except IntegrityError as exc:  # 동시 요청으로 idempotency_key 충돌
        raise DuplicateTransaction(idempotency_key or "") from exc
    return tx


def list_transactions(
    db: Session, wallet_id: int, *, limit: int = 20, offset: int = 0
) -> tuple[list[WalletTransaction], int]:
    base = select(WalletTransaction).where(WalletTransaction.wallet_id == wallet_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = db.scalars(
        base.order_by(WalletTransaction.id.desc()).limit(limit).offset(offset)
    ).all()
    return list(items), total


def relief_key(user_id: int, day: date) -> str:
    return f"relief:{user_id}:{day.isoformat()}"


def claim_bankruptcy_relief(db: Session, user: User, *, today: date | None = None) -> WalletTransaction:
    """파산 구제금: 잔액이 기준 미만이고 미정산 예측이 없을 때 하루 1회 지급."""
    settings = get_settings()
    key = relief_key(user.id, today or local_today())

    if db.scalar(select(WalletTransaction.id).where(WalletTransaction.idempotency_key == key)):
        raise ReliefAlreadyClaimed("오늘은 이미 구제금을 받았습니다.")

    has_pending_bet = db.scalar(
        select(Bet.id).where(Bet.user_id == user.id, Bet.status == BetStatus.PENDING)
    )
    if has_pending_bet is not None:
        raise NotEligibleForRelief("진행 중인 미정산 예측이 있을 때는 구제금을 신청할 수 없습니다.")

    balance = db.scalar(select(Wallet.balance).where(Wallet.user_id == user.id))
    if balance is None:
        raise WalletError("지갑이 없습니다.")
    if balance >= settings.relief_threshold:
        raise NotEligibleForRelief(
            f"잔액이 {settings.relief_threshold:,} 미만일 때만 구제금을 받을 수 있습니다."
        )

    try:
        return apply_transaction(
            db,
            user.wallet.id,
            settings.relief_amount,
            TransactionType.BANKRUPTCY_RELIEF,
            memo="파산 구제금",
            idempotency_key=key,
        )
    except DuplicateTransaction as exc:
        raise ReliefAlreadyClaimed("오늘은 이미 구제금을 받았습니다.") from exc
