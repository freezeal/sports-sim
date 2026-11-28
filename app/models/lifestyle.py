from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timeutil import utcnow
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class AssetCategory(StrEnum):
    HOUSE = "house"
    VEHICLE = "vehicle"


class AssetTier(StrEnum):
    COMMON = "common"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"


class MinigameType(StrEnum):
    PENALTY_KICK = "penalty_kick"
    HOME_RUN_DERBY = "home_run_derby"
    FREE_THROW = "free_throw"


class ShopItem(Base):
    __tablename__ = "shop_items"
    __table_args__ = (CheckConstraint("price > 0", name="shop_item_price_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    category: Mapped[AssetCategory] = mapped_column(
        Enum(
            AssetCategory,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        ),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100))
    tier: Mapped[AssetTier] = mapped_column(
        Enum(
            AssetTier,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        ),
        default=AssetTier.COMMON,
    )
    price: Mapped[int]
    daily_upkeep: Mapped[int] = mapped_column(default=0)
    description: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)


class UserAsset(Base):
    __tablename__ = "user_assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("shop_items.id"), index=True)
    purchased_price: Mapped[int]
    is_equipped: Mapped[bool] = mapped_column(default=False)
    purchased_at: Mapped[datetime] = mapped_column(default=utcnow)

    user: Mapped["User"] = relationship()
    item: Mapped[ShopItem] = relationship()


class MinigamePlay(Base):
    __tablename__ = "minigame_plays"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    game_type: Mapped[MinigameType] = mapped_column(
        Enum(
            MinigameType,
            native_enum=False,
            length=24,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,
        )
    )
    choice: Mapped[str] = mapped_column(String(30))
    outcome: Mapped[str] = mapped_column(String(16))  # win | lose
    reward: Mapped[int] = mapped_column(default=0)
    detail: Mapped[str] = mapped_column(String(255))
    played_date: Mapped[date] = mapped_column(index=True)
    played_at: Mapped[datetime] = mapped_column(default=utcnow)

    user: Mapped["User"] = relationship()
