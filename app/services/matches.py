"""가상 경기 생성, 틱 진행, 배당 스냅샷, 사용자 시뮬레이션 서비스."""

import random

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import get_settings
from app.core.timeutil import utcnow
from app.domain.soccer_engine import (
    SimulationSummary,
    TeamStrength,
    advance_soccer_ticks,
    compute_team_strength,
    perturb_strength_by_coverage,
    simulate_soccer_match,
)
from app.models import (
    League,
    Match,
    MatchEvent,
    MatchStatus,
    OddsSnapshot,
    Player,
    Team,
)
from app.services.bets import settle_match_bets
from app.services.scout import get_team_knowledge_coverage


class MatchError(Exception):
    pass


def _load_team_full(db: Session, team_id: int) -> Team:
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
        raise MatchError(f"팀을 찾을 수 없습니다: {team_id}")
    return team


def create_soccer_match(
    db: Session,
    home_team_id: int,
    away_team_id: int,
    *,
    seed: int | None = None,
) -> Match:
    if home_team_id == away_team_id:
        raise MatchError("홈 팀과 원정 팀은 서로 달라야 합니다.")

    home = _load_team_full(db, home_team_id)
    away = _load_team_full(db, away_team_id)

    if home.league.sport.code != "soccer" or away.league.sport.code != "soccer":
        raise MatchError("현재 가상 경기 엔진은 축구 종목만 지원합니다.")

    match_seed = seed if seed is not None else random.SystemRandom().randint(1, 2_000_000_000)
    h_str = compute_team_strength(home)
    a_str = compute_team_strength(away)

    summary = simulate_soccer_match(
        h_str,
        a_str,
        minute=0,
        home_score=0,
        away_score=0,
        iterations=3000,
        margin=get_settings().house_margin,
        seed=match_seed,
    )

    match = Match(
        league_id=home.league_id,
        home_team_id=home.id,
        away_team_id=away.id,
        status=MatchStatus.SCHEDULED,
        minute=0,
        home_score=0,
        away_score=0,
        home_odds=summary.home_odds,
        draw_odds=summary.draw_odds,
        away_odds=summary.away_odds,
        over_2_5_odds=summary.over_2_5_odds,
        under_2_5_odds=summary.under_2_5_odds,
        btts_yes_odds=summary.btts_yes_odds,
        btts_no_odds=summary.btts_no_odds,
        seed=match_seed,
    )
    db.add(match)
    db.flush()

    db.add(
        OddsSnapshot(
            match_id=match.id,
            minute=0,
            home_odds=summary.home_odds,
            draw_odds=summary.draw_odds,
            away_odds=summary.away_odds,
            home_prob=summary.home_win_prob,
            draw_prob=summary.draw_prob,
            away_prob=summary.away_win_prob,
        )
    )
    db.flush()
    return match


def tick_soccer_match(db: Session, match_id: int, step_minutes: int = 5) -> Match:
    match = db.scalar(
        select(Match)
        .where(Match.id == match_id)
        .options(
            joinedload(Match.league).joinedload(League.sport),
            joinedload(Match.home_team).joinedload(Team.manager),
            joinedload(Match.home_team).selectinload(Team.players).selectinload(Player.ratings),
            joinedload(Match.away_team).joinedload(Team.manager),
            joinedload(Match.away_team).selectinload(Team.players).selectinload(Player.ratings),
        )
    )
    if match is None:
        raise MatchError("경기를 찾을 수 없습니다.")
    if match.status == MatchStatus.FINISHED:
        raise MatchError("이미 종료된 경기입니다.")

    if match.status == MatchStatus.SCHEDULED:
        match.status = MatchStatus.LIVE
        match.started_at = utcnow()

    h_str = compute_team_strength(match.home_team)
    a_str = compute_team_strength(match.away_team)

    next_min, next_h, next_a, tick_events = advance_soccer_ticks(
        match.home_team,
        match.away_team,
        h_str,
        a_str,
        current_minute=match.minute,
        step_minutes=step_minutes,
        home_score=match.home_score,
        away_score=match.away_score,
        seed=match.seed,
    )

    match.minute = next_min
    match.home_score = next_h
    match.away_score = next_a

    for ev in tick_events:
        db.add(
            MatchEvent(
                match_id=match.id,
                minute=ev.minute,
                event_type=ev.event_type,
                team_side=ev.team_side,
                player_id=ev.player_id,
                description=ev.description,
            )
        )

    if next_min >= 90:
        match.status = MatchStatus.FINISHED
        match.finished_at = utcnow()
        settle_match_bets(db, match)

    summary = simulate_soccer_match(
        h_str,
        a_str,
        minute=next_min,
        home_score=next_h,
        away_score=next_a,
        iterations=2500,
        margin=get_settings().house_margin,
        seed=match.seed + next_min,
    )
    match.home_odds = summary.home_odds
    match.draw_odds = summary.draw_odds
    match.away_odds = summary.away_odds
    match.over_2_5_odds = summary.over_2_5_odds
    match.under_2_5_odds = summary.under_2_5_odds
    match.btts_yes_odds = summary.btts_yes_odds
    match.btts_no_odds = summary.btts_no_odds

    db.add(
        OddsSnapshot(
            match_id=match.id,
            minute=next_min,
            home_odds=summary.home_odds,
            draw_odds=summary.draw_odds,
            away_odds=summary.away_odds,
            home_prob=summary.home_win_prob,
            draw_prob=summary.draw_prob,
            away_prob=summary.away_win_prob,
        )
    )
    db.flush()
    return match


def run_user_simulation(
    db: Session,
    home_team_id: int,
    away_team_id: int,
    *,
    minute: int = 0,
    home_score: int = 0,
    away_score: int = 0,
    iterations: int = 2000,
    user_id: int | None = None,
) -> tuple[TeamStrength, TeamStrength, SimulationSummary, dict]:
    if home_team_id == away_team_id:
        raise MatchError("홈 팀과 원정 팀은 서로 달라야 합니다.")

    home = _load_team_full(db, home_team_id)
    away = _load_team_full(db, away_team_id)
    if home.league.sport.code != "soccer" or away.league.sport.code != "soccer":
        raise MatchError("현재 시뮬레이션은 축구 종목만 지원합니다.")

    h_str = compute_team_strength(home)
    a_str = compute_team_strength(away)

    if user_id is not None:
        h_cov = get_team_knowledge_coverage(db, user_id, home)
        a_cov = get_team_knowledge_coverage(db, user_id, away)
        avg_cov = round((h_cov + a_cov) / 2)
        rng = random.SystemRandom()
        h_sim = perturb_strength_by_coverage(h_str, h_cov, rng)
        a_sim = perturb_strength_by_coverage(a_str, a_cov, rng)
    else:
        h_cov, a_cov, avg_cov = 100, 100, 100
        h_sim, a_sim = h_str, a_str

    uncertainty_pct = round((100 - avg_cov) * 0.18)
    confidence_label = (
        "정밀 예측" if avg_cov >= 70 else "보통 신뢰도" if avg_cov >= 30 else "불확실성 높음 (스카우팅 필요)"
    )

    summary = simulate_soccer_match(
        h_sim,
        a_sim,
        minute=minute,
        home_score=home_score,
        away_score=away_score,
        iterations=iterations,
        margin=get_settings().house_margin,
    )
    meta = {
        "home_coverage": h_cov,
        "away_coverage": a_cov,
        "uncertainty_pct": uncertainty_pct,
        "confidence_label": confidence_label,
    }
    return h_str, a_str, summary, meta


def generate_league_round(db: Session, league_code: str) -> list[Match]:
    """해당 축구 리그 팀들을 랜덤 짝지어 1개 라운드 경기를 일괄 생성한다."""
    league = db.scalar(
        select(League).options(joinedload(League.sport)).where(League.code == league_code.upper())
    )
    if league is None:
        raise MatchError("리그를 찾을 수 없습니다.")
    if league.sport.code != "soccer":
        raise MatchError("현재 라운드 자동 편성은 축구 리그만 지원합니다.")

    teams = list(db.scalars(select(Team).where(Team.league_id == league.id)).all())
    if len(teams) < 2:
        raise MatchError("경기를 편성할 팀이 부족합니다.")

    random.SystemRandom().shuffle(teams)
    created: list[Match] = []
    for i in range(0, len(teams) - 1, 2):
        m = create_soccer_match(db, teams[i].id, teams[i + 1].id)
        created.append(m)
    db.flush()
    return created


def compute_league_standings(db: Session, league_code: str) -> list[dict]:
    """종료된 가상 경기 결과를 바탕으로 리그 순위표를 집계한다."""
    league = db.scalar(select(League).where(League.code == league_code.upper()))
    if league is None:
        raise MatchError("리그를 찾을 수 없습니다.")

    teams = list(db.scalars(select(Team).where(Team.league_id == league.id).order_by(Team.name)).all())
    table: dict[int, dict] = {
        t.id: {
            "team_id": t.id,
            "team_name": t.name,
            "short_name": t.short_name,
            "played": 0,
            "won": 0,
            "drawn": 0,
            "lost": 0,
            "gf": 0,
            "ga": 0,
            "gd": 0,
            "points": 0,
        }
        for t in teams
    }

    finished = db.scalars(
        select(Match).where(Match.league_id == league.id, Match.status == MatchStatus.FINISHED)
    ).all()
    for m in finished:
        if m.home_team_id not in table or m.away_team_id not in table:
            continue
        h, a = table[m.home_team_id], table[m.away_team_id]
        h["played"] += 1
        a["played"] += 1
        h["gf"] += m.home_score
        h["ga"] += m.away_score
        a["gf"] += m.away_score
        a["ga"] += m.home_score
        if m.home_score > m.away_score:
            h["won"] += 1
            h["points"] += 3
            a["lost"] += 1
        elif m.home_score < m.away_score:
            a["won"] += 1
            a["points"] += 3
            h["lost"] += 1
        else:
            h["drawn"] += 1
            a["drawn"] += 1
            h["points"] += 1
            a["points"] += 1

    rows = list(table.values())
    for r in rows:
        r["gd"] = r["gf"] - r["ga"]
    rows.sort(key=lambda r: (-r["points"], -r["gd"], -r["gf"], r["team_name"]))
    for idx, r in enumerate(rows, start=1):
        r["rank"] = idx
    return rows
