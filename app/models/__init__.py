"""모든 모델을 import 해서 Base.metadata에 등록한다 (Alembic autogenerate용)."""

from app.models.bet import Bet, BetPick, BetStatus
from app.models.lifestyle import AssetCategory, AssetTier, MinigamePlay, MinigameType, ShopItem, UserAsset
from app.models.match import Match, MatchEvent, MatchEventType, MatchStatus, OddsSnapshot
from app.models.scout import ScoutReveal, TeamFollow, UserScoutProfile
from app.models.sports import League, Manager, Player, PlayerRating, Sport, SportCode, Team
from app.models.user import User
from app.models.wallet import TransactionType, Wallet, WalletTransaction

__all__ = [
    "AssetCategory",
    "AssetTier",
    "Bet",
    "BetPick",
    "BetStatus",
    "League",
    "Manager",
    "Match",
    "MatchEvent",
    "MatchEventType",
    "MatchStatus",
    "MinigamePlay",
    "MinigameType",
    "OddsSnapshot",
    "Player",
    "PlayerRating",
    "ScoutReveal",
    "ShopItem",
    "Sport",
    "SportCode",
    "Team",
    "TeamFollow",
    "TransactionType",
    "User",
    "UserAsset",
    "UserScoutProfile",
    "Wallet",
    "WalletTransaction",
]
