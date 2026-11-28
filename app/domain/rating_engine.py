"""실제 경기 기록(원시 스탯) → 0~100 능력치 변환 엔진.

원칙
- 외부 API(football-data.org, MLB Stats API 등)에서 가져온 원시 기록을 기준 범위(min~max)에 대해
  선형 정규화(20~99 클램핑)한 뒤 가중합한다.
- 모든 결과는 app.domain.attributes.validate_attributes()로 검증하며 compute_overall()로 종합치를 계산한다.
"""

from typing import Any

from app.domain.attributes import compute_overall, validate_attributes


def _norm(value: float, low: float, high: float) -> float:
    """low..high 범위를 0..100으로 정규화 (범위 밖은 클램핑)."""
    if high <= low:
        return 50.0
    ratio = (value - low) / (high - low)
    return max(0.0, min(100.0, ratio * 100.0))


def _clamp_rating(score: float) -> int:
    return max(25, min(99, round(score)))


def _blend(parts: list[tuple[float, float]]) -> int:
    """(정규화 점수, 가중치) 목록의 가중 평균을 25~99 정수로 반환."""
    total_w = sum(w for _, w in parts)
    if total_w <= 0:
        return 50
    return _clamp_rating(sum(v * w for v, w in parts) / total_w)


def compute_soccer_outfield_rating(raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    """축구 필드 플레이어 원시 기록 → 능력치.

    지원 키(없으면 리그 평균 수준 기본값 사용):
    - per90_goals, per90_assists, shots_on_target_per90, xg_per90
    - pass_accuracy (0~100), key_passes_per90, dribbles_per90
    - tackles_interceptions_per90, aerial_won_pct (0~100)
    - minutes_played, late_impact (0~100)
    """
    goals = float(raw.get("per90_goals", 0.15))
    assists = float(raw.get("per90_assists", 0.12))
    sot = float(raw.get("shots_on_target_per90", 0.6))
    xg = float(raw.get("xg_per90", 0.16))
    pass_acc = float(raw.get("pass_accuracy", 78.0))
    key_passes = float(raw.get("key_passes_per90", 1.1))
    dribbles = float(raw.get("dribbles_per90", 1.2))
    tackles_int = float(raw.get("tackles_interceptions_per90", 2.4))
    aerial_pct = float(raw.get("aerial_won_pct", 50.0))
    minutes = float(raw.get("minutes_played", 1500.0))
    late = float(raw.get("late_impact", 60.0))

    attrs = {
        "speed": _blend([(_norm(dribbles, 0.2, 3.8), 0.7), (_norm(goals + assists, 0.0, 0.9), 0.3)]),
        "passing": _blend([(_norm(pass_acc, 62.0, 93.0), 0.6), (_norm(key_passes, 0.2, 3.0), 0.4)]),
        "shooting": _blend([(_norm(goals, 0.0, 0.75), 0.5), (_norm(sot, 0.1, 2.0), 0.3), (_norm(xg, 0.02, 0.7), 0.2)]),
        "tactical_iq": _blend([(_norm(pass_acc, 65.0, 92.0), 0.45), (_norm(tackles_int, 0.5, 5.0), 0.3), (_norm(minutes, 300, 3000), 0.25)]),
        "defense": _blend([(_norm(tackles_int, 0.4, 5.2), 0.7), (_norm(aerial_pct, 30.0, 75.0), 0.3)]),
        "attack": _blend([(_norm(xg + assists, 0.05, 1.0), 0.55), (_norm(key_passes, 0.2, 3.0), 0.45)]),
        "focus": _blend([(_norm(minutes, 300.0, 3100.0), 0.55), (_norm(late, 30.0, 90.0), 0.45)]),
    }
    validated = validate_attributes("soccer_outfield", attrs)
    return validated, compute_overall("soccer_outfield", validated)


def compute_soccer_gk_rating(raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    save_pct = float(raw.get("save_pct", 70.0))
    clean_sheet_pct = float(raw.get("clean_sheet_pct", 28.0))
    pass_acc = float(raw.get("pass_accuracy", 72.0))
    crosses_claimed = float(raw.get("crosses_claimed_per90", 0.8))
    minutes = float(raw.get("minutes_played", 1800.0))

    attrs = {
        "reflexes": _blend([(_norm(save_pct, 55.0, 84.0), 0.8), (_norm(clean_sheet_pct, 10.0, 50.0), 0.2)]),
        "positioning": _blend([(_norm(clean_sheet_pct, 10.0, 50.0), 0.6), (_norm(save_pct, 55.0, 82.0), 0.4)]),
        "handling": _blend([(_norm(crosses_claimed, 0.2, 1.8), 0.6), (_norm(save_pct, 58.0, 82.0), 0.4)]),
        "distribution": _blend([(_norm(pass_acc, 55.0, 88.0), 1.0)]),
        "focus": _blend([(_norm(minutes, 300.0, 3200.0), 0.5), (_norm(clean_sheet_pct, 10.0, 50.0), 0.5)]),
    }
    validated = validate_attributes("soccer_goalkeeper", attrs)
    return validated, compute_overall("soccer_goalkeeper", validated)


def compute_baseball_batter_rating(raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    avg = float(raw.get("avg", 0.255))
    slg = float(raw.get("slg", 0.410))
    obp = float(raw.get("obp", 0.325))
    hr_per_600 = float(raw.get("hr_per_600pa", 16.0))
    sb_per_600 = float(raw.get("sb_per_600pa", 8.0))
    bb_pct = float(raw.get("bb_pct", 8.5))
    k_pct = float(raw.get("k_pct", 22.0))
    fielding_pct = float(raw.get("fielding_pct", 0.980))

    attrs = {
        "contact": _blend([(_norm(avg, 0.190, 0.330), 0.7), (_norm(35.0 - k_pct, 5.0, 26.0), 0.3)]),
        "power": _blend([(_norm(slg - avg, 0.080, 0.300), 0.6), (_norm(hr_per_600, 2.0, 42.0), 0.4)]),
        "eye": _blend([(_norm(bb_pct, 3.0, 16.0), 0.6), (_norm(obp - avg, 0.030, 0.120), 0.4)]),
        "speed": _blend([(_norm(sb_per_600, 0.0, 36.0), 1.0)]),
        "fielding": _blend([(_norm(fielding_pct, 0.955, 0.996), 1.0)]),
    }
    validated = validate_attributes("baseball_batter", attrs)
    return validated, compute_overall("baseball_batter", validated)


def compute_baseball_pitcher_rating(raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    k_per_9 = float(raw.get("k_per_9", 8.2))
    bb_per_9 = float(raw.get("bb_per_9", 3.1))
    era = float(raw.get("era", 3.90))
    ip = float(raw.get("innings_pitched", 110.0))

    attrs = {
        "stuff": _blend([(_norm(k_per_9, 4.5, 12.5), 0.75), (_norm(6.0 - era, 0.5, 4.2), 0.25)]),
        "control": _blend([(_norm(6.0 - bb_per_9, 0.5, 4.8), 1.0)]),
        "stamina": _blend([(_norm(ip, 25.0, 200.0), 1.0)]),
        "composure": _blend([(_norm(6.0 - era, 0.5, 4.2), 0.7), (_norm(k_per_9 - bb_per_9, 1.0, 9.5), 0.3)]),
    }
    validated = validate_attributes("baseball_pitcher", attrs)
    return validated, compute_overall("baseball_pitcher", validated)


def compute_basketball_rating(raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    fg_pct = float(raw.get("fg_pct", 46.0))
    three_pct = float(raw.get("three_pct", 35.0))
    ast = float(raw.get("ast_per_game", 3.5))
    tov = float(raw.get("tov_per_game", 1.8))
    stl_blk = float(raw.get("stl_plus_blk", 1.5))
    reb = float(raw.get("reb_per_game", 5.0))

    ast_to = ast / max(0.5, tov)
    attrs = {
        "accuracy": _blend([(_norm(fg_pct, 38.0, 62.0), 1.0)]),
        "shooting": _blend([(_norm(three_pct, 24.0, 44.0), 0.7), (_norm(fg_pct, 38.0, 58.0), 0.3)]),
        "passing": _blend([(_norm(ast, 0.8, 9.5), 0.65), (_norm(ast_to, 0.8, 3.8), 0.35)]),
        "vision": _blend([(_norm(ast_to, 0.8, 3.8), 0.6), (_norm(ast, 0.8, 9.5), 0.4)]),
        "defense": _blend([(_norm(stl_blk, 0.4, 3.4), 1.0)]),
        "rebounding": _blend([(_norm(reb, 1.5, 13.0), 1.0)]),
    }
    validated = validate_attributes("basketball", attrs)
    return validated, compute_overall("basketball", validated)


def compute_manager_rating(raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    win_rate = float(raw.get("win_rate", 0.48))
    comeback_rate = float(raw.get("comeback_rate", 0.18))
    sub_impact = float(raw.get("sub_impact", 60.0))
    goals_for_avg = float(raw.get("goals_for_avg", 1.45))

    attrs = {
        "tactics": _blend([(_norm(win_rate, 0.25, 0.75), 0.7), (_norm(goals_for_avg, 0.8, 2.4), 0.3)]),
        "man_management": _blend([(_norm(win_rate, 0.25, 0.75), 0.6), (_norm(sub_impact, 30.0, 90.0), 0.4)]),
        "game_management": _blend([(_norm(sub_impact, 30.0, 90.0), 0.6), (_norm(comeback_rate, 0.05, 0.38), 0.4)]),
        "aggression": _clamp_rating(_norm(goals_for_avg, 0.8, 2.5)),
        "crisis": _blend([(_norm(comeback_rate, 0.05, 0.38), 0.7), (_norm(win_rate, 0.25, 0.75), 0.3)]),
    }
    validated = validate_attributes("manager", attrs)
    return validated, compute_overall("manager", validated)


def compute_rating_from_raw(attribute_set: str, raw: dict[str, Any]) -> tuple[dict[str, int], int]:
    dispatch = {
        "soccer_outfield": compute_soccer_outfield_rating,
        "soccer_goalkeeper": compute_soccer_gk_rating,
        "baseball_batter": compute_baseball_batter_rating,
        "baseball_pitcher": compute_baseball_pitcher_rating,
        "basketball": compute_basketball_rating,
        "manager": compute_manager_rating,
    }
    fn = dispatch.get(attribute_set)
    if fn is None:
        raise ValueError(f"지원하지 않는 능력치 세트: {attribute_set}")
    return fn(raw)
