from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentUser, DbSession
from app.models import AssetCategory, MinigamePlay, UserAsset
from app.schemas.lifestyle import (
    BuyAssetResponse,
    MinigamePlayRequest,
    MinigamePlayResponse,
    MinigameStatusResponse,
    SellAssetResponse,
    ShopItemRead,
    UserAssetRead,
)
from app.services import lifestyle as lifestyle_service
from app.services.wallet import InsufficientFunds

router = APIRouter(tags=["lifestyle"])


@router.get("/minigames/status", response_model=MinigameStatusResponse)
def minigame_status(user: CurrentUser, db: DbSession):
    rem = lifestyle_service.remaining_minigame_plays(db, user.id)
    recent = db.scalars(
        select(MinigamePlay)
        .where(MinigamePlay.user_id == user.id)
        .order_by(MinigamePlay.id.desc())
        .limit(10)
    ).all()
    return MinigameStatusResponse(
        remaining_today=rem,
        daily_limit=lifestyle_service.DAILY_MINIGAME_LIMIT,
        recent_plays=recent,
    )


@router.post("/minigames/play", response_model=MinigamePlayResponse)
def play_minigame(payload: MinigamePlayRequest, user: CurrentUser, db: DbSession):
    try:
        play, balance, rem = lifestyle_service.play_minigame(db, user, payload.game_type, payload.choice)
        db.commit()
    except lifestyle_service.LifestyleError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return MinigamePlayResponse(play=play, balance=balance, remaining_today=rem)


@router.get("/shop/items", response_model=list[ShopItemRead])
def list_shop_items(db: DbSession, category: AssetCategory | None = Query(None)):
    return lifestyle_service.list_shop_items(db, category=category)


@router.post("/shop/items/{item_id}/buy", response_model=BuyAssetResponse, status_code=status.HTTP_201_CREATED)
def buy_item(item_id: int, user: CurrentUser, db: DbSession):
    try:
        asset, balance = lifestyle_service.buy_shop_item(db, user, item_id)
        db.commit()
    except InsufficientFunds as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except lifestyle_service.LifestyleError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    loaded = db.scalar(select(UserAsset).where(UserAsset.id == asset.id).options(joinedload(UserAsset.item)))
    return BuyAssetResponse(asset=UserAssetRead.model_validate(loaded), balance=balance)


@router.get("/assets", response_model=list[UserAssetRead])
def list_my_assets(user: CurrentUser, db: DbSession):
    return lifestyle_service.list_user_assets(db, user.id)


@router.post("/assets/{asset_id}/equip", response_model=UserAssetRead)
def equip_asset(asset_id: int, user: CurrentUser, db: DbSession):
    try:
        asset = lifestyle_service.equip_user_asset(db, user.id, asset_id)
        db.commit()
    except lifestyle_service.LifestyleError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    return asset


@router.post("/assets/{asset_id}/sell", response_model=SellAssetResponse)
def sell_asset(asset_id: int, user: CurrentUser, db: DbSession):
    try:
        refund, balance = lifestyle_service.sell_user_asset(db, user, asset_id)
        db.commit()
    except lifestyle_service.LifestyleError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    return SellAssetResponse(refund=refund, balance=balance)
