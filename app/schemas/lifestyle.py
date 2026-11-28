from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.lifestyle import AssetCategory, AssetTier, MinigameType


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ShopItemRead(_ORM):
    id: int
    code: str
    category: AssetCategory
    name: str
    tier: AssetTier
    price: int
    daily_upkeep: int
    description: str


class UserAssetRead(_ORM):
    id: int
    purchased_price: int
    is_equipped: bool
    purchased_at: datetime
    item: ShopItemRead


class BuyAssetResponse(BaseModel):
    asset: UserAssetRead
    balance: int


class SellAssetResponse(BaseModel):
    refund: int
    balance: int


class MinigamePlayRequest(BaseModel):
    game_type: MinigameType
    choice: str


class MinigamePlayRead(_ORM):
    id: int
    game_type: MinigameType
    choice: str
    outcome: str
    reward: int
    detail: str
    played_at: datetime


class MinigamePlayResponse(BaseModel):
    play: MinigamePlayRead
    balance: int
    remaining_today: int


class MinigameStatusResponse(BaseModel):
    remaining_today: int
    daily_limit: int
    recent_plays: list[MinigamePlayRead]
