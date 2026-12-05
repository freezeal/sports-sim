"""축구 가상 경기 엔진 (몬테카를로 포아송 시뮬레이션 + 틱 기반 중계).

설계 원칙
1. 팀 전력은 선수단 능력치(GK/DF/MF/FW)와 감독 능력치(전술/선수관리/경기운영/공격성향/위기관리)에서 산출한다.
2. 사전 배당 및 라이브 배당은 현재 스코어와 남은 시간((90 - minute) / 90)을 반영해 N회 시뮬레이션으로 계산한다.
3. 실제 경기 결과는 미리 정하지 않고, 매 틱(분)마다 시드 기반 난수로 이벤트를 생성해 진행한다.
"""

import math
import random
from collections import Counter
from dataclasses import dataclass

from app.models import MatchEventType, Player, Team


@dataclass(frozen=True, slots=True)
class TeamStrength:
    team_id: int
    team_name: str
    attack: float       # 0~100
    defense: float      # 0~100
    midfield: float     # 0~100
    goalkeeping: float  # 0~100
    late_focus: float   # 0~100
    aggression: float   # 0~100 (감독 공격성향)


@dataclass(frozen=True, slots=True)
class ScorelineProb:
    home_score: int
    away_score: int
    probability: float


@dataclass(frozen=True, slots=True)
class SimulationSummary:
    iterations: int
    home_win_prob: float
    draw_prob: float
    away_win_prob: float
    home_odds: float
    draw_odds: float
    away_odds: float
    over_2_5_odds: float
    under_2_5_odds: float
    btts_yes_odds: float
    btts_no_odds: float
    expected_home_goals: float
    expected_away_goals: float
    top_scores: list[ScorelineProb]


@dataclass(frozen=True, slots=True)
class TickEvent:
    minute: int
    event_type: MatchEventType
    team_side: str  # home | away | neutral
    player_id: int | None
    description: str


def _avg(vals: list[float], default: float = 65.0) -> float:
    return sum(vals) / len(vals) if vals else default


def compute_team_strength(team: Team) -> TeamStrength:
    """팀의 선수단 + 감독 능력치로 경기 엔진용 전력 지표를 산출."""
    fw_scores: list[float] = []
    mf_scores: list[float] = []
    df_scores: list[float] = []
    gk_scores: list[float] = []
    focus_scores: list[float] = []

    for p in team.players:
        rating = p.current_rating
        if rating is None:
            continue
        a = rating.attributes
        if p.position_group == "GK":
            gk_scores.append(0.4 * a.get("reflexes", 65) + 0.35 * a.get("positioning", 65) + 0.25 * a.get("handling", 65))
            focus_scores.append(float(a.get("focus", 65)))
        else:
            focus_scores.append(float(a.get("focus", 65)))
            if p.position_group == "FW":
                fw_scores.append(0.4 * a.get("shooting", 65) + 0.35 * a.get("attack", 65) + 0.25 * a.get("speed", 65))
            elif p.position_group == "MF":
                mf_scores.append(0.35 * a.get("passing", 65) + 0.35 * a.get("tactical_iq", 65) + 0.3 * a.get("attack", 65))
            else:  # DF
                df_scores.append(0.5 * a.get("defense", 65) + 0.3 * a.get("tactical_iq", 65) + 0.2 * a.get("speed", 65))

    mgr = team.manager
    m_attrs = mgr.attributes if mgr else {}
    tactics = float(m_attrs.get("tactics", 65))
    man_mgmt = float(m_attrs.get("man_management", 65))
    game_mgmt = float(m_attrs.get("game_management", 65))
    crisis = float(m_attrs.get("crisis", 65))
    aggression = float(m_attrs.get("aggression", 55))

    attack = 0.65 * _avg(fw_scores) + 0.20 * _avg(mf_scores) + 0.15 * tactics
    midfield = 0.70 * _avg(mf_scores) + 0.15 * tactics + 0.15 * man_mgmt
    defense = 0.65 * _avg(df_scores) + 0.20 * _avg(gk_scores) + 0.15 * tactics
    goalkeeping = _avg(gk_scores)
    late_focus = 0.55 * _avg(focus_scores) + 0.25 * game_mgmt + 0.20 * crisis

    return TeamStrength(
        team_id=team.id,
        team_name=team.name,
        attack=attack,
        defense=defense,
        midfield=midfield,
        goalkeeping=goalkeeping,
        late_focus=late_focus,
        aggression=aggression,
    )


def expected_lambdas(home: TeamStrength, away: TeamStrength) -> tuple[float, float]:
    """90분 기준 양 팀 기대 득점(λ_home, λ_away) 산출."""
    base_goals = 1.32  # 팀당 평균 득점 (경기당 ~2.64골)
    home_adv = 1.09    # 홈 어드밴티지

    # 공격 vs 상대 수비/골키퍼, 중원 장악력 보정
    home_edge = (home.attack - away.defense) * 0.012 + (home.midfield - away.midfield) * 0.006
    away_edge = (away.attack - home.defense) * 0.012 + (away.midfield - home.midfield) * 0.006

    # 감독 공격성향은 팀의 득점/실점 템포를 동시에 소폭 올림
    tempo_h = 1.0 + (home.aggression - 55.0) * 0.002
    tempo_a = 1.0 + (away.aggression - 55.0) * 0.002

    lam_h = max(0.35, min(3.8, base_goals * home_adv * math.exp(home_edge) * tempo_h))
    lam_a = max(0.30, min(3.5, base_goals * math.exp(away_edge) * tempo_a))
    return lam_h, lam_a


def _poisson_sample(rng: random.Random, lam: float) -> int:
    """Knuth 알고리즘 기반 포아송 난수 샘플링 (lam <= 10 범위에서 매우 빠름)."""
    if lam <= 0:
        return 0
    limit = math.exp(-lam)
    k = 0
    p = 1.0
    while p > limit:
        k += 1
        p *= rng.random()
    return k - 1


def _prob_to_odds(prob: float, margin: float) -> float:
    fair = max(0.01, prob)
    odds = (1.0 / fair) * (1.0 - margin)
    return round(max(1.05, min(35.0, odds)), 2)


def perturb_strength_by_coverage(
    strength: TeamStrength, coverage_pct: int, rng: random.Random
) -> TeamStrength:
    """스카우팅 정보 파악률이 낮을수록 시뮬레이션 입력 전력에 불확실성(노이즈)을 반영한다."""
    if coverage_pct >= 100:
        return strength
    sigma = (100 - max(0, coverage_pct)) * 0.14
    return TeamStrength(
        team_id=strength.team_id,
        team_name=strength.team_name,
        attack=max(25.0, min(99.0, strength.attack + rng.gauss(0, sigma))),
        defense=max(25.0, min(99.0, strength.defense + rng.gauss(0, sigma))),
        midfield=max(25.0, min(99.0, strength.midfield + rng.gauss(0, sigma))),
        goalkeeping=strength.goalkeeping,
        late_focus=strength.late_focus,
        aggression=strength.aggression,
    )


def simulate_soccer_match(
    home: TeamStrength,
    away: TeamStrength,
    *,
    minute: int = 0,
    home_score: int = 0,
    away_score: int = 0,
    iterations: int = 3000,
    margin: float = 0.05,
    seed: int | None = None,
) -> SimulationSummary:
    """현재 스코어와 경과 시간을 반영한 몬테카를로 포아송 시뮬레이션."""
    remaining_ratio = max(0.0, (90 - minute) / 90.0)
    lam_h_full, lam_a_full = expected_lambdas(home, away)

    # 후반(70분 이후)에는 집중력/위기관리 보정 소폭 반영
    if minute >= 70:
        lam_h_full *= 1.0 + (home.late_focus - away.late_focus) * 0.002
        lam_a_full *= 1.0 + (away.late_focus - home.late_focus) * 0.002

    lam_h = lam_h_full * remaining_ratio
    lam_a = lam_a_full * remaining_ratio

    rng = random.Random(seed)
    home_wins = 0
    draws = 0
    away_wins = 0
    over_2_5 = 0
    btts_yes = 0
    total_h = 0
    total_a = 0
    score_counts: Counter[tuple[int, int]] = Counter()

    for _ in range(iterations):
        gh = home_score + _poisson_sample(rng, lam_h)
        ga = away_score + _poisson_sample(rng, lam_a)
        total_h += gh
        total_a += ga
        score_counts[(gh, ga)] += 1
        if gh > ga:
            home_wins += 1
        elif gh == ga:
            draws += 1
        else:
            away_wins += 1
        if gh + ga >= 3:
            over_2_5 += 1
        if gh >= 1 and ga >= 1:
            btts_yes += 1

    p_h = home_wins / iterations
    p_d = draws / iterations
    p_a = away_wins / iterations
    p_over = over_2_5 / iterations
    p_under = 1.0 - p_over
    p_btts_y = btts_yes / iterations
    p_btts_n = 1.0 - p_btts_y

    top_scores = [
        ScorelineProb(home_score=hs, away_score=as_, probability=round(cnt / iterations, 4))
        for (hs, as_), cnt in score_counts.most_common(5)
    ]

    return SimulationSummary(
        iterations=iterations,
        home_win_prob=round(p_h, 4),
        draw_prob=round(p_d, 4),
        away_win_prob=round(p_a, 4),
        home_odds=_prob_to_odds(p_h, margin),
        draw_odds=_prob_to_odds(p_d, margin),
        away_odds=_prob_to_odds(p_a, margin),
        over_2_5_odds=_prob_to_odds(p_over, margin),
        under_2_5_odds=_prob_to_odds(p_under, margin),
        btts_yes_odds=_prob_to_odds(p_btts_y, margin),
        btts_no_odds=_prob_to_odds(p_btts_n, margin),
        expected_home_goals=round(total_h / iterations, 2),
        expected_away_goals=round(total_a / iterations, 2),
        top_scores=top_scores,
    )


def _pick_scorer(rng: random.Random, players: list[Player]) -> Player | None:
    if not players:
        return None
    weights = []
    for p in players:
        if p.position_group == "FW":
            weights.append(5.0)
        elif p.position_group == "MF":
            weights.append(2.5)
        elif p.position_group == "DF":
            weights.append(0.8)
        else:
            weights.append(0.05)
    return rng.choices(players, weights=weights, k=1)[0]


def advance_soccer_ticks(
    home_team: Team,
    away_team: Team,
    home_strength: TeamStrength,
    away_strength: TeamStrength,
    *,
    current_minute: int,
    step_minutes: int,
    home_score: int,
    away_score: int,
    seed: int,
) -> tuple[int, int, int, list[TickEvent]]:
    """current_minute에서 step_minutes만큼 경기를 1분 단위로 진행하고 이벤트를 생성한다."""
    target_minute = min(90, current_minute + step_minutes)
    lam_h_full, lam_a_full = expected_lambdas(home_strength, away_strength)
    events: list[TickEvent] = []

    if current_minute == 0 and target_minute > 0:
        events.append(
            TickEvent(
                minute=1,
                event_type=MatchEventType.KICKOFF,
                team_side="neutral",
                player_id=None,
                description=f"킥오프! {home_team.name} vs {away_team.name}",
            )
        )

    for m in range(current_minute + 1, target_minute + 1):
        # 매 분마다 (경기 시드 + 분)으로 결정적(reproducible) 난수 생성
        rng = random.Random(seed * 1000 + m)

        # 분당 득점 확률
        p_goal_h = (lam_h_full / 90.0) * (1.08 if m >= 75 else 1.0)
        p_goal_a = (lam_a_full / 90.0) * (1.08 if m >= 75 else 1.0)

        for side, team, p_goal in (
            ("home", home_team, p_goal_h),
            ("away", away_team, p_goal_a),
        ):
            roll = rng.random()
            if roll < p_goal:
                scorer = _pick_scorer(rng, team.players)
                if side == "home":
                    home_score += 1
                else:
                    away_score += 1
                who = f"{scorer.name} " if scorer else ""
                events.append(
                    TickEvent(
                        minute=m,
                        event_type=MatchEventType.GOAL,
                        team_side=side,
                        player_id=scorer.id if scorer else None,
                        description=f"골! {who}({team.name}) 득점 ({home_score}:{away_score})",
                    )
                )
            elif roll < p_goal + 0.045:
                shooter = _pick_scorer(rng, team.players)
                who = f"{shooter.name}" if shooter else team.name
                events.append(
                    TickEvent(
                        minute=m,
                        event_type=MatchEventType.SHOT_ON_TARGET,
                        team_side=side,
                        player_id=shooter.id if shooter else None,
                        description=f"유효슈팅 — {who} ({team.name}), 골키퍼 선방",
                    )
                )
            elif roll < p_goal + 0.085:
                shooter = _pick_scorer(rng, team.players)
                who = f"{shooter.name}" if shooter else team.name
                events.append(
                    TickEvent(
                        minute=m,
                        event_type=MatchEventType.SHOT,
                        team_side=side,
                        player_id=shooter.id if shooter else None,
                        description=f"슈팅 — {who} ({team.name}), 골문 벗어남",
                    )
                )
            elif roll < p_goal + 0.102:
                player = rng.choice(team.players) if team.players else None
                who = f"{player.name}" if player else team.name
                events.append(
                    TickEvent(
                        minute=m,
                        event_type=MatchEventType.YELLOW_CARD,
                        team_side=side,
                        player_id=player.id if player else None,
                        description=f"옐로카드 — {who} ({team.name})",
                    )
                )

        # 70분경 감독 교체 이벤트
        if m in (68, 78) and rng.random() < 0.65:
            side = "home" if m == 68 else "away"
            team = home_team if side == "home" else away_team
            mgr_name = team.manager.name if team.manager else "감독"
            events.append(
                TickEvent(
                    minute=m,
                    event_type=MatchEventType.SUBSTITUTION,
                    team_side=side,
                    player_id=None,
                    description=f"전술 교체 — {team.name} {mgr_name} 감독, 승부수 투입",
                )
            )

    if target_minute >= 90 and current_minute < 90:
        events.append(
            TickEvent(
                minute=90,
                event_type=MatchEventType.FULLTIME,
                team_side="neutral",
                player_id=None,
                description=f"경기 종료! 최종 스코어 {home_team.name} {home_score} : {away_score} {away_team.name}",
            )
        )

    return target_minute, home_score, away_score, events
