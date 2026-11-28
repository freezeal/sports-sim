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
) -> tuple[TeamStrength, TeamStrength, SimulationSummary]:
    if home_team_id == away_team_id:
        raise MatchError("홈 팀과 원정 팀은 서로 달라야 합니다.")

    home = _load_team_full(db, home_team_id)
    away = _load_team_full(db, away_team_id)
    if home.league.sport.code != "soccer" or away.league.sport.code != "soccer":
        raise MatchError("현재 시뮬레이션은 축구 종목만 지원합니다.")

    h_str = compute_team_strength(home)
    a_str = compute_team_strength(away)
    summary = simulate_soccer_match(
        h_str,
        a_str,
        minute=minute,
        home_score=home_score,
        away_score=away_score,
        iterations=iterations,
        margin=get_settings().house_margin,
    )
    return h_str, a_str, summary
