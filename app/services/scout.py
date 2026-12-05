"""스카우팅 RPG & 블라인드(Fog of War) 정보 해금 서비스."""

import random
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import (
    League,
    Player,
    ScoutReveal,
    Team,
    TeamFollow,
    TransactionType,
    User,
    UserAsset,
    UserScoutProfile,
)
from app.services import wallet as wallet_service

BASE_SCOUT_COST = 500
FOLLOW_DISCOUNT = 0.80  # 팔로우한 팀 스카우팅 20% 할인

STAT_KEYS = ("potential_eye", "current_eye", "tactical_iq", "intel")

# 장착한 상점 아이템(주택/차량)별 스카우트 능력치 보너스
ITEM_STAT_BONUSES: dict[str, dict[str, int]] = {
    "car_compact": {"intel": 5},
    "car_gt": {"current_eye": 8, "intel": 8},
    "car_hyper": {"current_eye": 15, "potential_eye": 12},
    "car_bespoke": {"tactical_iq": 15, "intel": 18},
    "house_studio": {"potential_eye": 5},
    "house_apt": {"tactical_iq": 8, "potential_eye": 8},
    "house_villa": {"potential_eye": 15, "current_eye": 12},
    "house_penthouse": {"potential_eye": 15, "current_eye": 15, "tactical_iq": 15, "intel": 15},
}


class ScoutError(Exception):
    pass


@dataclass(slots=True)
class EffectiveScoutStats:
    profile: UserScoutProfile
    bonuses: dict[str, int]
    total: dict[str, int]
    next_level_xp: int


def get_or_create_profile(db: Session, user_id: int) -> UserScoutProfile:
    profile = db.scalar(select(UserScoutProfile).where(UserScoutProfile.user_id == user_id))
    if profile is None:
        profile = UserScoutProfile(user_id=user_id)
        db.add(profile)
        db.flush()
    return profile


def compute_item_bonuses(db: Session, user_id: int) -> dict[str, int]:
    bonuses = {k: 0 for k in STAT_KEYS}
    equipped = db.scalars(
        select(UserAsset)
        .where(UserAsset.user_id == user_id, UserAsset.is_equipped.is_(True))
        .options(joinedload(UserAsset.item))
    ).all()
    for asset in equipped:
        for stat, val in ITEM_STAT_BONUSES.get(asset.item.code, {}).items():
            bonuses[stat] += val
    return bonuses


def get_effective_stats(db: Session, user_id: int) -> EffectiveScoutStats:
    profile = get_or_create_profile(db, user_id)
    bonuses = compute_item_bonuses(db, user_id)
    total = {
        k: min(100, getattr(profile, k) + bonuses[k])
        for k in STAT_KEYS
    }
    return EffectiveScoutStats(
        profile=profile,
        bonuses=bonuses,
        total=total,
        next_level_xp=profile.level * 100,
    )


def allocate_stat_point(db: Session, user_id: int, stat_key: str, points: int = 1) -> EffectiveScoutStats:
    if stat_key not in STAT_KEYS:
        raise ScoutError(f"알 수 없는 스탯입니다: {stat_key}")
    if points < 1:
        raise ScoutError("투자 포인트는 1 이상이어야 합니다.")

    profile = get_or_create_profile(db, user_id)
    if profile.stat_points < points:
        raise ScoutError("남은 스탯 포인트가 부족합니다.")
    current_val = getattr(profile, stat_key)
    if current_val + points > 99:
        raise ScoutError("기본 능력치는 99를 초과할 수 없습니다.")

    setattr(profile, stat_key, current_val + points)
    profile.stat_points -= points
    db.flush()
    return get_effective_stats(db, user_id)


def toggle_follow_team(db: Session, user_id: int, team_id: int) -> bool:
    if db.get(Team, team_id) is None:
        raise ScoutError("구단을 찾을 수 없습니다.")
    existing = db.scalar(
        select(TeamFollow).where(TeamFollow.user_id == user_id, TeamFollow.team_id == team_id)
    )
    if existing is not None:
        db.delete(existing)
        db.flush()
        return False
    db.add(TeamFollow(user_id=user_id, team_id=team_id))
    db.flush()
    return True


def _add_xp(profile: UserScoutProfile, gained: int) -> int:
    profile.xp += gained
    levels_up = 0
    while profile.xp >= profile.level * 100:
        profile.xp -= profile.level * 100
        profile.level += 1
        profile.stat_points += 2
        levels_up += 1
    return levels_up


def run_scouting(
    db: Session,
    user: User,
    team_id: int,
    *,
    rng: random.Random | None = None,
) -> dict:
    team = db.scalar(
        select(Team)
        .where(Team.id == team_id)
        .options(joinedload(Team.manager), selectinload(Team.players))
    )
    if team is None:
        raise ScoutError("구단을 찾을 수 없습니다.")

    is_followed = (
        db.scalar(select(TeamFollow.id).where(TeamFollow.user_id == user.id, TeamFollow.team_id == team_id))
        is not None
    )
    cost = round(BASE_SCOUT_COST * FOLLOW_DISCOUNT) if is_followed else BASE_SCOUT_COST

    tx = wallet_service.apply_transaction(
        db,
        user.wallet.id,
        -cost,
        TransactionType.SIMULATION_FEE,
        reference=f"scout:{team.id}",
        memo=f"구단 스카우팅: {team.name}",
    )

    eff = get_effective_stats(db, user.id)
    rand = rng or random.SystemRandom()

    success_prob = min(0.95, 0.45 + eff.total["intel"] * 0.0045 + (0.05 if is_followed else 0.0))
    if rand.random() > success_prob:
        levels_up = _add_xp(eff.profile, 10)
        db.flush()
        return {
            "outcome": "fail",
            "cost": cost,
            "balance": tx.balance_after,
            "revealed_players": 0,
            "revealed_manager": False,
            "xp_gained": 10,
            "levels_up": levels_up,
            "message": f"{team.name} 스카우팅 실패! 보안이 철통같아 정보를 얻지 못했습니다. (XP +10)",
        }

    # 기존 해금 목록
    reveals = db.scalars(
        select(ScoutReveal).where(ScoutReveal.user_id == user.id, ScoutReveal.team_id == team.id)
    ).all()
    player_rev = {r.target_id: r for r in reveals if r.target_type == "player"}
    mgr_rev = next((r for r in reveals if r.target_type == "manager"), None)

    exact_prob = min(0.92, 0.35 + eff.total["potential_eye"] * 0.0055)
    reveal_count = 2 + eff.total["current_eye"] // 25  # 기본 3명 ~ 최대 6명

    # 미확인 선수 우선, 그 다음 approx -> exact 업그레이드 후보
    unrevealed = [p for p in team.players if p.id not in player_rev]
    upgradeable = [p for p in team.players if p.id in player_rev and player_rev[p.id].accuracy == "approx"]
    candidates = unrevealed + upgradeable
    rand.shuffle(candidates)

    revealed_players = 0
    for p in candidates[:reveal_count]:
        acc = "exact" if rand.random() < exact_prob else "approx"
        if p.id in player_rev:
            if acc == "exact":
                player_rev[p.id].accuracy = "exact"
                revealed_players += 1
        else:
            db.add(
                ScoutReveal(
                    user_id=user.id,
                    team_id=team.id,
                    target_type="player",
                    target_id=p.id,
                    accuracy=acc,
                )
            )
            revealed_players += 1

    revealed_manager = False
    if team.manager is not None and (mgr_rev is None or mgr_rev.accuracy == "approx"):
        mgr_prob = min(0.88, 0.25 + eff.total["tactical_iq"] * 0.006)
        if rand.random() < mgr_prob:
            acc = "exact" if rand.random() < exact_prob else "approx"
            if mgr_rev is None:
                db.add(
                    ScoutReveal(
                        user_id=user.id,
                        team_id=team.id,
                        target_type="manager",
                        target_id=team.manager.id,
                        accuracy=acc,
                    )
                )
                revealed_manager = True
            elif acc == "exact":
                mgr_rev.accuracy = "exact"
                revealed_manager = True

    xp_gained = 35 if (revealed_players > 0 or revealed_manager) else 20
    levels_up = _add_xp(eff.profile, xp_gained)
    db.flush()

    msg = f"{team.name} 스카우팅 성공! 선수 {revealed_players}명"
    if revealed_manager:
        msg += " + 감독"
    msg += f" 정보 확보 (XP +{xp_gained})"
    if levels_up > 0:
        msg += f" • 🎉 레벨업! (Lv.{eff.profile.level}, 스탯 포인트 +{levels_up * 2})"

    return {
        "outcome": "success",
        "cost": cost,
        "balance": tx.balance_after,
        "revealed_players": revealed_players,
        "revealed_manager": revealed_manager,
        "xp_gained": xp_gained,
        "levels_up": levels_up,
        "message": msg,
    }


def get_team_knowledge_coverage(db: Session, user_id: int | None, team: Team) -> int:
    """유저가 해당 구단의 선수/감독을 몇 % 스카우팅했는지(0~100) 반환."""
    if user_id is None:
        return 0
    total_targets = len(team.players) + (1 if team.manager else 0)
    if total_targets == 0:
        return 0
    reveals = db.scalars(
        select(ScoutReveal).where(ScoutReveal.user_id == user_id, ScoutReveal.team_id == team.id)
    ).all()
    return min(100, round((len(reveals) / total_targets) * 100))


def _noisy_dict(attrs: dict[str, int], seed: int) -> dict[str, int]:
    rng = random.Random(seed)
    return {k: max(20, min(99, v + rng.randint(-6, 6))) for k, v in attrs.items()}


def get_fog_team_detail(db: Session, user_id: int | None, team_id: int) -> dict:
    team = db.scalar(
        select(Team)
        .where(Team.id == team_id)
        .options(
            joinedload(Team.league).joinedload(League.sport),
            joinedload(Team.manager),
            selectinload(Team.players).selectinload(Player.ratings),
        )
    )
    if team is None:
        raise ScoutError("구단을 찾을 수 없습니다.")

    is_followed = False
    player_rev: dict[int, str] = {}
    mgr_acc: str | None = None

    if user_id is not None:
        is_followed = (
            db.scalar(select(TeamFollow.id).where(TeamFollow.user_id == user_id, TeamFollow.team_id == team_id))
            is not None
        )
        reveals = db.scalars(
            select(ScoutReveal).where(ScoutReveal.user_id == user_id, ScoutReveal.team_id == team_id)
        ).all()
        player_rev = {r.target_id: r.accuracy for r in reveals if r.target_type == "player"}
        mgr_acc = next((r.accuracy for r in reveals if r.target_type == "manager"), None)

    manager_out = None
    if team.manager is not None:
        m = team.manager
        if mgr_acc == "exact":
            m_attrs, m_ovr, m_status = m.attributes, m.overall, "exact"
        elif mgr_acc == "approx":
            m_attrs = _noisy_dict(m.attributes, (user_id or 0) * 10000 + m.id)
            m_ovr = round(sum(m_attrs.values()) / max(1, len(m_attrs)))
            m_status = "approx"
        else:
            m_attrs, m_ovr, m_status = None, None, "hidden"
        manager_out = {
            "id": m.id,
            "name": m.name,
            "nationality": m.nationality,
            "scout_status": m_status,
            "attributes": m_attrs,
            "overall": m_ovr,
        }

    players_out = []
    exact_or_approx_count = 0
    for p in team.players:
        acc = player_rev.get(p.id)
        rating = p.current_rating
        rating_out = None
        if rating is not None:
            if acc == "exact":
                exact_or_approx_count += 1
                rating_out = {
                    "season": rating.season,
                    "attribute_set": rating.attribute_set,
                    "attributes": rating.attributes,
                    "overall": rating.overall,
                    "scout_status": "exact",
                }
            elif acc == "approx":
                exact_or_approx_count += 1
                noisy = _noisy_dict(rating.attributes, (user_id or 0) * 10000 + p.id)
                rating_out = {
                    "season": rating.season,
                    "attribute_set": rating.attribute_set,
                    "attributes": noisy,
                    "overall": round(sum(noisy.values()) / max(1, len(noisy))),
                    "scout_status": "approx",
                }
            else:
                rating_out = {
                    "season": rating.season,
                    "attribute_set": rating.attribute_set,
                    "attributes": None,
                    "overall": None,
                    "scout_status": "hidden",
                }
        players_out.append(
            {
                "id": p.id,
                "name": p.name,
                "position": p.position,
                "position_group": p.position_group,
                "shirt_number": p.shirt_number,
                "nationality": p.nationality,
                "current_rating": rating_out,
            }
        )

    total_targets = len(team.players) + (1 if team.manager else 0)
    revealed_targets = exact_or_approx_count + (1 if mgr_acc else 0)
    coverage = round((revealed_targets / max(1, total_targets)) * 100)

    return {
        "id": team.id,
        "league_id": team.league_id,
        "name": team.name,
        "short_name": team.short_name,
        "is_demo": team.is_demo,
        "is_followed": is_followed,
        "scout_cost": round(BASE_SCOUT_COST * FOLLOW_DISCOUNT) if is_followed else BASE_SCOUT_COST,
        "knowledge_coverage": coverage,
        "league": {
            "id": team.league.id,
            "code": team.league.code,
            "name": team.league.name,
            "name_ko": team.league.name_ko,
            "country": team.league.country,
            "sport_code": team.league.sport.code,
            "current_season": team.league.current_season,
        },
        "manager": manager_out,
        "players": players_out,
    }
