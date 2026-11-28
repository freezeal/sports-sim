from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timeutil import utcnow
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class TransactionType(StrEnum):
    SIGNUP_BONUS = "signup_bonus"
    BANKRUPTCY_RELIEF = "bankruptcy_relief"
    BET_STAKE = "bet_stake"
    BET_PAYOUT = "bet_payout"
    BET_REFUND = "bet_refund"
    SIMULATION_FEE = "simulation_fee"
    MINIGAME_REWARD = "minigame_reward"
    SHOP_PURCHASE = "shop_purchase"
    ASSET_UPKEEP = "asset_upkeep"
    ADMIN_ADJUST = "admin_adjust"


class Wallet(Base):
    """게임머니 지갑. balance는 원장(WalletTransaction)의 누적 결과를 캐싱한 값."""

    __tablename__ = "wallets"
    __table_args__ = (CheckConstraint("balance >= 0", name="balance_non_negative"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    balance: Mapped[int] = mapped_column(default=0)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="wallet")
    transactions: Mapped[list["WalletTransaction"]] = relationship(
        back_populates="wallet", order_by="WalletTransaction.id.desc()"
    )


class WalletTransaction(Base):
    """게임머니 원장(append-only). 잔액 변경은 반드시 이 테이블에 기록과 함께 이뤄진다."""

    __tablename__ = "wallet_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id", ondelete="CASCADE"), index=True)
    type: Mapped[TransactionType] = mapped_column(
        Enum(
            TransactionType,
            native_enum=False,
            length=32,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        )
    )
    amount: Mapped[int]  # 양수=입금, 음수=출금
    balance_after: Mapped[int]
    reference: Mapped[str | None] = mapped_column(String(100))  # 예: "bet:123", "item:45"
    memo: Mapped[str | None] = mapped_column(String(255))
    # 중복 지급/차감 방지 키 (예: "signup:1", "relief:1:2026-11-28")
    idempotency_key: Mapped[str | None] = mapped_column(String(100), unique=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)

    wallet: Mapped["Wallet"] = relationship(back_populates="transactions")
