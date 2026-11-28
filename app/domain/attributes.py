"""종목/포지션별 능력치 정의.

능력치는 모두 0~100 정수. 실제 기록 → 능력치 변환 공식은 P1(데이터 어댑터)에서 구현하며,
여기서는 '어떤 능력치가 존재하는가'와 검증/종합치(overall) 계산만 담당한다.
"""

from dataclasses import dataclass

RATING_MIN = 0
RATING_MAX = 100


@dataclass(frozen=True, slots=True)
class AttributeDef:
    key: str
    label_ko: str
    description: str


@dataclass(frozen=True, slots=True)
class AttributeSet:
    key: str
    label_ko: str
    attributes: tuple[AttributeDef, ...]
    # overall 계산 가중치 (없으면 1.0)
    weights: dict[str, float] | None = None

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(a.key for a in self.attributes)


def _a(key: str, label: str, desc: str) -> AttributeDef:
    return AttributeDef(key, label, desc)


ATTRIBUTE_SETS: dict[str, AttributeSet] = {
    s.key: s
    for s in (
        AttributeSet(
            "soccer_outfield",
            "축구 필드 플레이어",
            (
                _a("speed", "스피드", "가속/최고 속도, 드리블 돌파"),
                _a("passing", "패스", "패스 정확도와 키패스"),
                _a("shooting", "슈팅", "슈팅 정확도와 결정력"),
                _a("tactical_iq", "전술이해도", "포지셔닝, 전술 수행 능력"),
                _a("defense", "수비", "태클, 인터셉트, 대인 수비"),
                _a("attack", "공격", "공격 가담, 찬스 메이킹"),
                _a("focus", "집중", "경기 후반·위기 상황 집중력"),
            ),
        ),
        AttributeSet(
            "soccer_goalkeeper",
            "축구 골키퍼",
            (
                _a("reflexes", "반사신경", "근거리 슈팅 선방"),
                _a("positioning", "위치선정", "각도 좁히기, 크로스 처리"),
                _a("handling", "핸들링", "캐칭 안정성"),
                _a("distribution", "빌드업", "킥/스로 배급"),
                _a("focus", "집중", "경기 후반·위기 상황 집중력"),
            ),
        ),
        AttributeSet(
            "baseball_batter",
            "야구 타자",
            (
                _a("contact", "타격", "컨택 능력, 타율"),
                _a("power", "파워", "장타력, 홈런"),
                _a("eye", "선구안", "볼넷/삼진 비율"),
                _a("speed", "스피드", "주루, 도루"),
                _a("fielding", "수비", "수비 범위와 실책 억제"),
            ),
        ),
        AttributeSet(
            "baseball_pitcher",
            "야구 투수",
            (
                _a("stuff", "구위", "탈삼진 능력"),
                _a("control", "제구", "볼넷 억제"),
                _a("stamina", "체력", "이닝 소화력"),
                _a("composure", "위기관리", "득점권 피안타 억제"),
            ),
        ),
        AttributeSet(
            "basketball",
            "농구",
            (
                _a("accuracy", "정확도", "야투 효율(FG%, TS%)"),
                _a("shooting", "슈팅", "3점/중거리 슈팅"),
                _a("passing", "패스", "어시스트, 턴오버 억제"),
                _a("vision", "시야", "플레이메이킹, 코트 비전"),
                _a("defense", "수비", "스틸, 블록, 대인 수비"),
                _a("rebounding", "리바운드", "공격/수비 리바운드"),
            ),
        ),
        AttributeSet(
            "manager",
            "감독",
            (
                _a("tactics", "전술", "전술 완성도, 상대 맞춤 전략"),
                _a("man_management", "선수관리", "컨디션/로테이션 관리"),
                _a("game_management", "경기운영", "교체 타이밍, 경기 중 대응"),
                _a("aggression", "공격성향", "높을수록 공격적 운영(능력 아닌 성향)"),
                _a("crisis", "위기관리", "열세 상황에서의 반등 능력"),
            ),
            # 공격성향은 '성향'이므로 종합치에서 제외
            weights={"aggression": 0.0},
        ),
    )
}

# (종목, 포지션 그룹) → 능력치 세트
_POSITION_GROUPS: dict[str, dict[str, str]] = {
    "soccer": {"GK": "soccer_goalkeeper", "DF": "soccer_outfield", "MF": "soccer_outfield", "FW": "soccer_outfield"},
    "baseball": {"P": "baseball_pitcher", "C": "baseball_batter", "IF": "baseball_batter", "OF": "baseball_batter"},
    "basketball": {"G": "basketball", "F": "basketball", "C": "basketball"},
}


def position_groups(sport_code: str) -> tuple[str, ...]:
    return tuple(_POSITION_GROUPS.get(sport_code, {}))


def attribute_set_for(sport_code: str, position_group: str) -> AttributeSet:
    try:
        return ATTRIBUTE_SETS[_POSITION_GROUPS[sport_code][position_group]]
    except KeyError as exc:
        raise ValueError(f"알 수 없는 종목/포지션 그룹: {sport_code}/{position_group}") from exc


def validate_attributes(set_key: str, attributes: dict[str, int]) -> dict[str, int]:
    """세트의 모든 키가 있고, 추가 키가 없으며, 값이 0~100 정수인지 검증."""
    attr_set = ATTRIBUTE_SETS[set_key]
    expected, given = set(attr_set.keys), set(attributes)
    if missing := expected - given:
        raise ValueError(f"누락된 능력치: {sorted(missing)}")
    if extra := given - expected:
        raise ValueError(f"알 수 없는 능력치: {sorted(extra)}")
    for key, value in attributes.items():
        if not isinstance(value, int) or isinstance(value, bool) or not RATING_MIN <= value <= RATING_MAX:
            raise ValueError(f"능력치 '{key}'는 {RATING_MIN}~{RATING_MAX} 정수여야 합니다: {value!r}")
    return {k: attributes[k] for k in attr_set.keys}


def compute_overall(set_key: str, attributes: dict[str, int]) -> int:
    """가중 평균 종합치. 포지션별 세부 가중치는 P1에서 보정 예정."""
    attr_set = ATTRIBUTE_SETS[set_key]
    weights = attr_set.weights or {}
    total_w = sum(weights.get(k, 1.0) for k in attr_set.keys)
    if total_w == 0:
        return 0
    score = sum(attributes[k] * weights.get(k, 1.0) for k in attr_set.keys) / total_w
    return round(score)
