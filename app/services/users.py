from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.models import TransactionType, User, Wallet
from app.schemas.auth import UserCreate
from app.services import wallet as wallet_service

# 존재하지 않는 계정 로그인 시에도 비슷한 시간이 걸리도록 하는 더미 해시 (계정 존재 여부 추측 방지)
_DUMMY_HASH = hash_password("dummy-password-for-timing")


class UserAlreadyExists(Exception):
    pass


def register_user(db: Session, payload: UserCreate) -> User:
    email = payload.email.lower()
    exists = db.scalar(select(User.id).where(or_(User.email == email, User.username == payload.username)))
    if exists:
        raise UserAlreadyExists("이미 사용 중인 이메일 또는 아이디입니다.")

    user = User(email=email, username=payload.username, hashed_password=hash_password(payload.password))
    user.wallet = Wallet(balance=0)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise UserAlreadyExists("이미 사용 중인 이메일 또는 아이디입니다.") from exc

    wallet_service.apply_transaction(
        db,
        user.wallet.id,
        get_settings().signup_bonus,
        TransactionType.SIGNUP_BONUS,
        memo="가입 축하 보너스",
        idempotency_key=f"signup:{user.id}",
    )
    return user


def authenticate(db: Session, login: str, password: str) -> User | None:
    """아이디 또는 이메일로 로그인."""
    user = db.scalar(select(User).where(or_(User.username == login, User.email == login.lower())))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    if not verify_password(password, user.hashed_password) or not user.is_active:
        return None
    return user
