from datetime import date

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models import TransactionType, User
from app.services import wallet as wallet_service
from tests.conftest import register_and_login

settings = get_settings()


def _user(db, username="tester") -> User:
    return db.scalar(select(User).where(User.username == username))


def test_signup_bonus(client):
    headers = register_and_login(client)
    assert client.get("/api/v1/wallet", headers=headers).json()["balance"] == settings.signup_bonus

    txs = client.get("/api/v1/wallet/transactions", headers=headers).json()
    assert txs["total"] == 1
    assert txs["items"][0]["type"] == "signup_bonus"
    assert txs["items"][0]["balance_after"] == settings.signup_bonus


def test_debit_and_insufficient_funds(client, db):
    register_and_login(client)
    user = _user(db)

    tx = wallet_service.apply_transaction(db, user.wallet.id, -3_000, TransactionType.BET_STAKE, reference="bet:1")
    assert tx.balance_after == settings.signup_bonus - 3_000
    assert user.wallet.balance == settings.signup_bonus - 3_000  # 캐시가 만료되어 최신 값

    with pytest.raises(wallet_service.InsufficientFunds):
        wallet_service.apply_transaction(db, user.wallet.id, -10**9, TransactionType.BET_STAKE)
    db.commit()


def test_idempotency_key(client, db):
    register_and_login(client)
    user = _user(db)
    wallet_service.apply_transaction(db, user.wallet.id, 100, TransactionType.MINIGAME_REWARD, idempotency_key="k1")
    with pytest.raises(wallet_service.DuplicateTransaction):
        wallet_service.apply_transaction(db, user.wallet.id, 100, TransactionType.MINIGAME_REWARD, idempotency_key="k1")


def test_relief_flow(client, db):
    headers = register_and_login(client)

    # 잔액이 충분하면 구제 불가
    assert client.post("/api/v1/wallet/relief", headers=headers).status_code == 400

    # 잔액 전부 소진
    user = _user(db)
    wallet_service.apply_transaction(db, user.wallet.id, -settings.signup_bonus, TransactionType.BET_STAKE)
    db.commit()

    r = client.post("/api/v1/wallet/relief", headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["balance"] == settings.relief_amount

    # 하루 1회 제한 (잔액을 다시 0으로 만들어도)
    wallet_service.apply_transaction(db, user.wallet.id, -settings.relief_amount, TransactionType.BET_STAKE)
    db.commit()
    assert client.post("/api/v1/wallet/relief", headers=headers).status_code == 409


def test_relief_next_day(client, db):
    register_and_login(client)
    user = _user(db)
    wallet_service.apply_transaction(db, user.wallet.id, -settings.signup_bonus, TransactionType.BET_STAKE)
    wallet_service.claim_bankruptcy_relief(db, user, today=date(2026, 11, 28))
    wallet_service.apply_transaction(db, user.wallet.id, -settings.relief_amount, TransactionType.BET_STAKE)
    tx = wallet_service.claim_bankruptcy_relief(db, user, today=date(2026, 11, 29))
    assert tx.balance_after == settings.relief_amount


def test_transactions_pagination(client, db):
    headers = register_and_login(client)
    user = _user(db)
    for i in range(5):
        wallet_service.apply_transaction(db, user.wallet.id, 10, TransactionType.MINIGAME_REWARD, reference=f"g:{i}")
    db.commit()
    r = client.get("/api/v1/wallet/transactions?limit=2&offset=0", headers=headers).json()
    assert r["total"] == 6 and len(r["items"]) == 2
    assert r["items"][0]["reference"] == "g:4"  # 최신순
