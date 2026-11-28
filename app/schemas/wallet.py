from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.wallet import TransactionType


class WalletRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    balance: int
    updated_at: datetime


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: TransactionType
    amount: int
    balance_after: int
    reference: str | None
    memo: str | None
    created_at: datetime


class TransactionList(BaseModel):
    items: list[TransactionRead]
    total: int
    limit: int
    offset: int


class ReliefResponse(BaseModel):
    transaction: TransactionRead
    balance: int
