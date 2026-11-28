"""초기 데이터 시드.

사용법
    python -m app.seed          # 종목 3개 + 리그 9개 (멱등)
    python -m app.seed --demo   # + 팀이 없는 리그에 '가상(데모)' 팀/선수/감독 생성

데모 데이터는 전부 가상 인물/구단이며(is_demo=True), P1에서 무료 API 어댑터로 실제 데이터로 대체한다.
"""

import argparse
import random
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.domain.attributes import ATTRIBUTE_SETS, attribute_set_for, compute_overall, validate_attributes
from app.models import League, Manager, Match, Player, PlayerRating, Sport, SportCode, Team
from app.services.matches import create_soccer_match

SPORTS = [
    (SportCode.SOCCER, "Soccer", "축구"),
    (SportCode.BASEBALL, "Baseball", "야구"),
    (SportCode.BASKETBALL, "Basketball", "농구"),
]


@dataclass(frozen=True)
class LeagueSeed:
    code: str
    sport: SportCode
    name: str
    name_ko: str
    country: str
    season: str
    # 확인된 외부 ID만 기입. 나머지는 P1 어댑터 구현 시 채움.
    external_ids: dict[str, Any] = field(default_factory=dict)


LEAGUES = [
    LeagueSeed("EPL", SportCode.SOCCER, "Premier League", "프리미어리그", "England", "2026-27",
               {"football_data": "PL", "api_football": 39}),
    LeagueSeed("SERIE_A", SportCode.SOCCER, "Serie A", "세리에 A", "Italy", "2026-27",
               {"football_data": "SA", "api_football": 135}),
    LeagueSeed("BUNDESLIGA", SportCode.SOCCER, "Bundesliga", "분데스리가", "Germany", "2026-27",
               {"football_data": "BL1", "api_football": 78}),
    LeagueSeed("LA_LIGA", SportCode.SOCCER, "LaLiga", "라리가", "Spain", "2026-27",
               {"football_data": "PD", "api_football": 140}),
    LeagueSeed("MLB", SportCode.BASEBALL, "Major League Baseball", "메이저리그", "USA", "2026",
               {"mlb_stats_sport_id": 1}),
    LeagueSeed("KBO", SportCode.BASEBALL, "KBO League", "KBO 리그", "South Korea", "2026"),
    LeagueSeed("NPB", SportCode.BASEBALL, "Nippon Professional Baseball", "일본 프로야구", "Japan", "2026"),
    LeagueSeed("NBA", SportCode.BASKETBALL, "National Basketball Association", "NBA", "USA", "2026-27"),
    LeagueSeed("KBL", SportCode.BASKETBALL, "Korean Basketball League", "KBL", "South Korea", "2026-27"),
]

# ---------------------------------------------------------------- 데모 데이터 구성

DEMO_TEAMS: dict[str, list[str]] = {
    "EPL": ["Northbridge FC", "Ashford Vale", "Kingsport United", "Eastmoor Athletic"],
    "SERIE_A": ["AC Valmonte", "Portorosa Calcio", "San Lucio", "Castelverde FC"],
    "BUNDESLIGA": ["FC Nordheim", "SV Weisstal", "Bergstadt 04", "Rheinfeld SC"],
    "LA_LIGA": ["CD Villaserra", "Puerto Azul CF", "Real Montealto", "UD San Roque"],
    "MLB": ["Bay City Comets", "Lakeview Foxes", "Iron Hill Miners", "Desert Springs Suns"],
    "KBO": ["한빛 레이더스", "서해 마린스", "동백 피닉스", "백두 베어스"],
    "NPB": ["Sakuragawa Herons", "Kitahama Owls", "Minato Sharks", "Aoba Cranes"],
    "NBA": ["Harbor City Pilots", "Pine Ridge Wolves", "Silver Lake Storm", "Red Rock Rockets"],
    "KBL": ["한강 스톰", "남산 이글스", "태백 울브스", "제주 돌핀스"],
}

# (세부 포지션, 포지션 그룹) 로스터 템플릿
ROSTERS: dict[SportCode, list[tuple[str, str]]] = {
    SportCode.SOCCER: [("GK", "GK")] * 2
    + [("CB", "DF")] * 3 + [("LB", "DF"), ("RB", "DF"), ("RB", "DF")]
    + [("CDM", "MF"), ("CM", "MF"), ("CM", "MF"), ("CAM", "MF"), ("LM", "MF"), ("RM", "MF")]
    + [("ST", "FW"), ("ST", "FW"), ("LW", "FW"), ("RW", "FW")],
    SportCode.BASEBALL: [("SP", "P")] * 5 + [("RP", "P")] * 7
    + [("C", "C")] * 2
    + [("1B", "IF"), ("2B", "IF"), ("3B", "IF"), ("SS", "IF"), ("2B", "IF"), ("SS", "IF")]
    + [("LF", "OF"), ("CF", "OF"), ("RF", "OF"), ("CF", "OF")],
    SportCode.BASKETBALL: [("PG", "G"), ("SG", "G"), ("PG", "G"), ("SG", "G"), ("SG", "G")]
    + [("SF", "F"), ("PF", "F"), ("SF", "F"), ("PF", "F"), ("SF", "F")]
    + [("C", "C")] * 3,
}

# 포지션별로 강조되는 능력치 (+보정)
POSITION_BIAS: dict[str, dict[str, int]] = {
    "DF": {"defense": 10, "attack": -8, "shooting": -8},
    "MF": {"passing": 8, "tactical_iq": 6},
    "FW": {"shooting": 10, "attack": 10, "defense": -12},
    "C": {"rebounding": 12, "defense": 6, "shooting": -10, "vision": -6},
    "G": {"passing": 8, "vision": 8, "rebounding": -10},
    "IF": {"fielding": 5},
    "OF": {"speed": 6},
}

NAME_POOLS: dict[str, tuple[list[str], list[str], str]] = {
    # (성, 이름, 조합 방식)
    "ko": (list("김이박최정강조윤장임한오서신권황"),
           ["민준", "서준", "도윤", "예준", "시우", "하준", "지호", "준서", "현우", "건우", "우진", "선우", "민재", "지훈", "태현", "승민"],
           "family_first_nospace"),
    "ja": (["Sato", "Suzuki", "Takahashi", "Tanaka", "Watanabe", "Ito", "Yamamoto", "Nakamura", "Kobayashi", "Kato"],
           ["Haruto", "Sota", "Yuto", "Ren", "Riku", "Hayato", "Kaito", "Takumi", "Daiki", "Shota"],
           "family_first"),
    "west": (["Smith", "Rossi", "Muller", "Garcia", "Brown", "Bianchi", "Schmidt", "Fernandez", "Wilson", "Romano",
              "Fischer", "Lopez", "Taylor", "Ricci", "Walker", "Moreno"],
             ["James", "Lucas", "Marco", "Luca", "Leon", "Felix", "Hugo", "Pablo", "Mateo", "Noah", "Oliver", "Ethan",
              "Diego", "Jonas", "Elias", "Samuel"],
             "given_first"),
}
LEAGUE_NAME_POOL = {"KBO": "ko", "KBL": "ko", "NPB": "ja"}
LEAGUE_NATIONALITY = {"KBO": "South Korea", "KBL": "South Korea", "NPB": "Japan"}


def _clamp(v: float) -> int:
    return max(20, min(99, round(v)))


def _random_name(rng: random.Random, pool_key: str) -> str:
    families, givens, style = NAME_POOLS[pool_key]
    fam, given = rng.choice(families), rng.choice(givens)
    if style == "family_first_nospace":
        return f"{fam}{given}"
    if style == "family_first":
        return f"{fam} {given}"
    return f"{given} {fam}"


def _random_attributes(rng: random.Random, set_key: str, base: float, bias: dict[str, int]) -> dict[str, int]:
    attrs = {k: _clamp(rng.gauss(base + bias.get(k, 0), 8)) for k in ATTRIBUTE_SETS[set_key].keys}
    return validate_attributes(set_key, attrs)


# ---------------------------------------------------------------- 시드 함수


def seed_reference(db: Session) -> None:
    sports: dict[str, Sport] = {}
    for code, name, name_ko in SPORTS:
        sport = db.scalar(select(Sport).where(Sport.code == code)) or Sport(code=code)
        sport.name, sport.name_ko = name, name_ko
        db.add(sport)
        sports[code] = sport
    db.flush()

    for ls in LEAGUES:
        league = db.scalar(select(League).where(League.code == ls.code)) or League(code=ls.code)
        league.sport_id = sports[ls.sport].id
        league.name, league.name_ko, league.country = ls.name, ls.name_ko, ls.country
        league.current_season = ls.season
        league.external_ids = {**(league.external_ids or {}), **ls.external_ids}
        db.add(league)
    db.flush()


def seed_demo(db: Session, seed: int = 42) -> int:
    rng = random.Random(seed)
    created = 0
    leagues = db.scalars(select(League).order_by(League.id)).all()
    for league in leagues:
        if db.scalar(select(func.count()).select_from(Team).where(Team.league_id == league.id)):
            continue  # 이미 팀이 있으면(실데이터 포함) 건드리지 않음
        sport_code = SportCode(league.sport.code)
        pool = LEAGUE_NAME_POOL.get(league.code, "west")
        nationality = LEAGUE_NATIONALITY.get(league.code)

        for team_name in DEMO_TEAMS[league.code]:
            team = Team(league_id=league.id, name=team_name, short_name=team_name[:3].upper(), is_demo=True)
            db.add(team)
            db.flush()

            strength = rng.uniform(58, 80)  # 팀 전력 차이
            for idx, (position, group) in enumerate(ROSTERS[sport_code], start=1):
                attr_set = attribute_set_for(sport_code, group)
                attrs = _random_attributes(rng, attr_set.key, strength, POSITION_BIAS.get(group, {}))
                player = Player(
                    team_id=team.id,
                    name=_random_name(rng, pool),
                    position=position,
                    position_group=group,
                    shirt_number=idx,
                    nationality=nationality,
                )
                player.ratings.append(
                    PlayerRating(
                        season=league.current_season,
                        attribute_set=attr_set.key,
                        attributes=attrs,
                        overall=compute_overall(attr_set.key, attrs),
                        source="demo",
                    )
                )
                db.add(player)

            m_attrs = _random_attributes(rng, "manager", strength, {})
            db.add(
                Manager(
                    team_id=team.id,
                    name=_random_name(rng, pool),
                    nationality=nationality,
                    attributes=m_attrs,
                    overall=compute_overall("manager", m_attrs),
                    source="demo",
                )
            )
            created += 1
    db.flush()

    if db.scalar(select(func.count()).select_from(Match)) == 0:
        soccer_leagues = db.scalars(
            select(League).join(League.sport).where(Sport.code == SportCode.SOCCER).order_by(League.id)
        ).all()
        for lg in soccer_leagues[:2]:
            lg_teams = db.scalars(select(Team).where(Team.league_id == lg.id).order_by(Team.id)).all()
            if len(lg_teams) >= 4:
                create_soccer_match(db, lg_teams[0].id, lg_teams[1].id)
                create_soccer_match(db, lg_teams[2].id, lg_teams[3].id)
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Sports Sim 시드 데이터")
    parser.add_argument("--demo", action="store_true", help="가상 데모 팀/선수/감독 생성")
    parser.add_argument("--seed", type=int, default=42, help="데모 데이터 난수 시드")
    args = parser.parse_args()

    with SessionLocal() as db:
        seed_reference(db)
        created = seed_demo(db, args.seed) if args.demo else 0
        db.commit()
        print(f"종목 {len(SPORTS)}개, 리그 {len(LEAGUES)}개 시드 완료" + (f", 데모 팀 {created}개 생성" if args.demo else ""))


if __name__ == "__main__":
    main()
