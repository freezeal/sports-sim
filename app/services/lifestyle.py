"""미니게임(게임머니 재획득) & 자산 상점(주택/차량) 서비스."""

import random
from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.core.timeutil import local_today
from app.models import (
    AssetCategory,
    MinigamePlay,
    MinigameType,
    ShopItem,
    TransactionType,
    User,
    UserAsset,
)
from app.services import wallet as wallet_service

DAILY_MINIGAME_LIMIT = 15
SELL_REFUND_RATIO = 0.70


class LifestyleError(Exception):
    pass


def remaining_minigame_plays(db: Session, user_id: int, *, today: date | None = None) -> int:
    day = today or local_today()
    used = (
        db.scalar(
            select(func.count())
            .select_from(MinigamePlay)
            .where(MinigamePlay.user_id == user_id, MinigamePlay.played_date == day)
        )
        or 0
    )
    return max(0, DAILY_MINIGAME_LIMIT - used)


def play_minigame(
    db: Session,
    user: User,
    game_type: MinigameType,
    choice: str,
    *,
    rng: random.Random | None = None,
    today: date | None = None,
) -> tuple[MinigamePlay, int, int]:
    """서버에서 미니게임 결과를 판정하고 보상 지급. (기록, 갱신 잔액, 남은 횟수) 반환."""
    day = today or local_today()
    rem = remaining_minigame_plays(db, user.id, today=day)
    if rem <= 0:
        raise LifestyleError(f"오늘 미니게임 횟수({DAILY_MINIGAME_LIMIT}회)를 모두 사용했습니다.")

    rand = rng or random.SystemRandom()
    outcome = "lose"
    reward = 0
    detail = ""

    if game_type == MinigameType.PENALTY_KICK:
        valid = {"left", "center", "right"}
        if choice not in valid:
            raise LifestyleError("방향은 left, center, right 중 하나여야 합니다.")
        keeper = rand.choice(["left", "center", "right"])
        labels = {"left": "왼쪽", "center": "중앙", "right": "오른쪽"}
        if choice != keeper:
            outcome = "win"
            reward = 900
            detail = f"골! {labels[choice]} 구석 슈팅 성공 (골키퍼 {labels[keeper]} 다이빙)"
        else:
            detail = f"아쉽네요! 골키퍼가 {labels[keeper]} 방향을 정확히 막아냈습니다."

    elif game_type == MinigameType.HOME_RUN_DERBY:
        if choice not in {"contact", "power"}:
            raise LifestyleError("스윙 타입은 contact 또는 power여야 합니다.")
        if choice == "contact":
            if rand.random() < 0.65:
                outcome, reward = "win", 500
                detail = "깔끔한 안타성 타구! 담장을 넘기진 못했지만 +500 P 획득!"
            else:
                detail = "유격수 앞 땅볼 아웃! 다음 타석에 도전하세요."
        else:
            if rand.random() < 0.38:
                outcome, reward = "win", 1200
                detail = "비거리 135m 초대형 홈런! +1,200 P 획득!"
            else:
                detail = "헛스윙 삼진! 풀스윙 타이밍이 조금 빨랐습니다."

    elif game_type == MinigameType.FREE_THROW:
        if choice not in {"arc", "fast"}:
            raise LifestyleError("슛 스타일은 arc 또는 fast여야 합니다.")
        prob = 0.72 if choice == "arc" else 0.45
        if rand.random() < prob:
            outcome = "win"
            reward = 450 if choice == "arc" else 900
            detail = (
                f"클린 샷! 림을 깨끗하게 통과했습니다 (+{reward:,} P)."
                if choice == "arc"
                else f"딥쓰리 버저비터 성공! (+{reward:,} P)"
            )
        else:
            detail = "림을 맞고 튕겨 나왔습니다!"

    play = MinigamePlay(
        user_id=user.id,
        game_type=game_type,
        choice=choice,
        outcome=outcome,
        reward=reward,
        detail=detail,
        played_date=day,
    )
    db.add(play)
    db.flush()

    if reward > 0:
        tx = wallet_service.apply_transaction(
            db,
            user.wallet.id,
            reward,
            TransactionType.MINIGAME_REWARD,
            reference=f"minigame:{play.id}",
            memo=f"미니게임 보상 ({game_type.value})",
            idempotency_key=f"minigame:{play.id}",
        )
        balance = tx.balance_after
    else:
        balance = user.wallet.balance

    return play, balance, rem - 1


def list_shop_items(db: Session, category: AssetCategory | None = None) -> list[ShopItem]:
    stmt = select(ShopItem).where(ShopItem.is_active)
    if category is not None:
        stmt = stmt.where(ShopItem.category == category)
    return list(db.scalars(stmt.order_by(ShopItem.price.asc())).all())


def buy_shop_item(db: Session, user: User, item_id: int) -> tuple[UserAsset, int]:
    item = db.get(ShopItem, item_id)
    if item is None or not item.is_active:
        raise LifestyleError("상품을 찾을 수 없습니다.")

    asset = UserAsset(
        user_id=user.id,
        item_id=item.id,
        purchased_price=item.price,
        is_equipped=False,
    )
    db.add(asset)
    db.flush()

    tx = wallet_service.apply_transaction(
        db,
        user.wallet.id,
        -item.price,
        TransactionType.SHOP_PURCHASE,
        reference=f"asset:{asset.id}",
        memo=f"자산 구매: {item.name}",
    )
    return asset, tx.balance_after


def list_user_assets(db: Session, user_id: int) -> list[UserAsset]:
    return list(
        db.scalars(
            select(UserAsset)
            .where(UserAsset.user_id == user_id)
            .options(joinedload(UserAsset.item))
            .order_by(UserAsset.id.desc())
        ).all()
    )


def equip_user_asset(db: Session, user_id: int, asset_id: int) -> UserAsset:
    asset = db.scalar(
        select(UserAsset)
        .where(UserAsset.id == asset_id, UserAsset.user_id == user_id)
        .options(joinedload(UserAsset.item))
    )
    if asset is None:
        raise LifestyleError("보유 자산을 찾을 수 없습니다.")

    # 같은 카테고리 기존 장착 해제
    same_cat_ids = select(ShopItem.id).where(ShopItem.category == asset.item.category)
    db.execute(
        update(UserAsset)
        .where(UserAsset.user_id == user_id, UserAsset.item_id.in_(same_cat_ids))
        .values(is_equipped=False)
    )
    asset.is_equipped = True
    db.flush()
    return asset


def sell_user_asset(db: Session, user: User, asset_id: int) -> tuple[int, int]:
    """보유 자산을 구매가의 70%로 매각. (환급액, 갱신 잔액) 반환."""
    asset = db.scalar(
        select(UserAsset)
        .where(UserAsset.id == asset_id, UserAsset.user_id == user.id)
        .options(joinedload(UserAsset.item))
    )
    if asset is None:
        raise LifestyleError("보유 자산을 찾을 수 없습니다.")

    refund = round(asset.purchased_price * SELL_REFUND_RATIO)
    item_name = asset.item.name
    db.delete(asset)
    db.flush()

    tx = wallet_service.apply_transaction(
        db,
        user.wallet.id,
        refund,
        TransactionType.SHOP_PURCHASE,
        reference=f"sell_asset:{asset_id}",
        memo=f"자산 매각 (70%): {item_name}",
    )
    return refund, tx.balance_after
