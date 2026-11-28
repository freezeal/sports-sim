"""모든 모델을 import 해서 Base.metadata에 등록한다 (Alembic autogenerate용)."""

from app.models.bet import Bet, BetPick, BetStatus
from app.models.match import Match, MatchEvent, MatchEventType, MatchStatus, OddsSnapshot
from app.models.sports import League, Manager, Player, PlayerRating, Sport, SportCode, Team
from app.models.user import User
from app.models.wallet import TransactionType, Wallet, WalletTransaction

__all__ = [
    "Bet",
    "BetPick",
    "BetStatus",
    "League",
    "Manager",
    "Match",
    "MatchEvent",
    "MatchEventType",
    "MatchStatus",
    "OddsSnapshot",
    "Player",
    "PlayerRating",
    "Sport",
    "SportCode",
    "Team",
    "TransactionType",
    "User",
    "Wallet",
    "WalletTransaction",
]
