from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.wallet import ReliefResponse, TransactionList, TransactionRead, WalletRead
from app.services import wallet as wallet_service

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("", response_model=WalletRead)
def get_wallet(user: CurrentUser):
    return user.wallet


@router.get("/transactions", response_model=TransactionList)
def list_transactions(
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    items, total = wallet_service.list_transactions(db, user.wallet.id, limit=limit, offset=offset)
    return TransactionList(
        items=[TransactionRead.model_validate(t) for t in items], total=total, limit=limit, offset=offset
    )


@router.post("/relief", response_model=ReliefResponse)
def claim_relief(user: CurrentUser, db: DbSession):
    """파산 구제금 신청 (잔액이 기준 미만일 때 하루 1회)."""
    try:
        tx = wallet_service.claim_bankruptcy_relief(db, user)
        db.commit()
    except wallet_service.NotEligibleForRelief as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except wallet_service.ReliefAlreadyClaimed as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return ReliefResponse(transaction=TransactionRead.model_validate(tx), balance=tx.balance_after)
