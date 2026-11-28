import random
from datetime import date

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models import MinigameType, User
from app.services import lifestyle as lifestyle_service
from app.services import wallet as wallet_service
from app.models import TransactionType
from tests.conftest import register_and_login

settings = get_settings()


def test_minigame_play_and_daily_limit(client, db, seeded):
    headers = register_and_login(client, username="gamer")
    st = client.get("/api/v1/minigames/status", headers=headers).json()
    assert st["remaining_today"] == lifestyle_service.DAILY_MINIGAME_LIMIT

    # 승부차기 API 호출
    r = client.post(
        "/api/v1/minigames/play",
        json={"game_type": "penalty_kick", "choice": "left"},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["remaining_today"] == lifestyle_service.DAILY_MINIGAME_LIMIT - 1
    assert data["play"]["outcome"] in {"win", "lose"}

    # 잘못된 선택지
    assert (
        client.post(
            "/api/v1/minigames/play",
            json={"game_type": "penalty_kick", "choice": "invalid"},
            headers=headers,
        ).status_code
        == 400
    )

    # 남은 횟수 전부 소진 후 16번째 시도 차단
    user = db.scalar(select(User).where(User.username == "gamer"))
    for _ in range(lifestyle_service.DAILY_MINIGAME_LIMIT - 1):
        lifestyle_service.play_minigame(
            db, user, MinigameType.FREE_THROW, "arc", rng=random.Random(1)
        )
    db.commit()

    blocked = client.post(
        "/api/v1/minigames/play",
        json={"game_type": "free_throw", "choice": "arc"},
        headers=headers,
    )
    assert blocked.status_code == 400


def test_shop_buy_equip_and_sell(client, db, seeded):
    headers = register_and_login(client, username="collector")
    items = client.get("/api/v1/shop/items").json()
    assert len(items) == 8

    # 가장 저렴한 차량(15,000 P)은 초기 가입금(10,000 P)으로 구매 불가
    cheapest = items[0]
    assert cheapest["price"] == 15_000
    assert client.post(f"/api/v1/shop/items/{cheapest['id']}/buy", headers=headers).status_code == 400

    # 게임머니 추가 획득 후 구매
    user = db.scalar(select(User).where(User.username == "collector"))
    wallet_service.apply_transaction(db, user.wallet.id, 10_000, TransactionType.MINIGAME_REWARD)
    db.commit()

    bought = client.post(f"/api/v1/shop/items/{cheapest['id']}/buy", headers=headers)
    assert bought.status_code == 201, bought.text
    asset = bought.json()["asset"]
    assert bought.json()["balance"] == settings.signup_bonus + 10_000 - cheapest["price"]

    # 장착
    eq = client.post(f"/api/v1/assets/{asset['id']}/equip", headers=headers)
    assert eq.status_code == 200 and eq.json()["is_equipped"] is True

    # 매각 (70% 환급)
    sold = client.post(f"/api/v1/assets/{asset['id']}/sell", headers=headers)
    assert sold.status_code == 200
    assert sold.json()["refund"] == round(cheapest["price"] * 0.70)
    assert client.get("/api/v1/assets", headers=headers).json() == []

    # 재구매 및 재매각 시 SQLite PK 재사용으로 인한 DuplicateTransaction이 발생하지 않아야 함
    wallet_service.apply_transaction(db, user.wallet.id, 10_000, TransactionType.MINIGAME_REWARD)
    db.commit()
    rebought = client.post(f"/api/v1/shop/items/{cheapest['id']}/buy", headers=headers)
    assert rebought.status_code == 201, rebought.text
    resold = client.post(f"/api/v1/assets/{rebought.json()['asset']['id']}/sell", headers=headers)
    assert resold.status_code == 200, resold.text
