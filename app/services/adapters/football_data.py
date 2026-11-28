"""football-data.org (무료 티어) 어댑터.

무료 API 키(SPORTSSIM_FOOTBALL_DATA_API_KEY)가 있으면 EPL/SA/BL1/PD 팀·스쿼드·감독을 가져온다.
무료 티어에는 선수별 상세 스탯이 없으므로 포지션과 팀 순위(승률) 기반 기본 스탯을 생성해
rating_engine으로 능력치를 산출한다.
"""

from typing import Any

import httpx

from app.core.config import get_settings
from app.services.adapters.base import (
    AdapterError,
    ApiKeyMissing,
    ManagerPayload,
    PlayerPayload,
    TeamPayload,
)

BASE_URL = "https://api.football-data.org/v4"


def _map_soccer_position(pos: str | None) -> tuple[str, str]:
    p = (pos or "").lower()
    if "goal" in p:
        return "GK", "GK"
    if "back" in p or "defen" in p:
        return "DF", "DF"
    if "mid" in p:
        return "MF", "MF"
    if "forward" in p or "wing" in p or "strik" in p or "offen" in p:
        return "FW", "FW"
    return "MF", "MF"


def _baseline_raw_for_position(group: str, team_strength_factor: float) -> dict[str, Any]:
    """상세 경기 스탯이 없는 무료 티어용 기본 원시 스탯 (팀 전력 계수 반영)."""
    f = team_strength_factor  # 0.85 ~ 1.20
    if group == "GK":
        return {"save_pct": 68.0 * f, "clean_sheet_pct": 26.0 * f, "pass_accuracy": 72.0 * f}
    if group == "DF":
        return {
            "per90_goals": 0.05 * f,
            "per90_assists": 0.06 * f,
            "pass_accuracy": 80.0 * f,
            "tackles_interceptions_per90": 3.4 * f,
            "aerial_won_pct": 58.0 * f,
            "dribbles_per90": 0.7 * f,
        }
    if group == "FW":
        return {
            "per90_goals": 0.42 * f,
            "per90_assists": 0.20 * f,
            "shots_on_target_per90": 1.3 * f,
            "xg_per90": 0.40 * f,
            "pass_accuracy": 74.0 * f,
            "dribbles_per90": 2.0 * f,
            "tackles_interceptions_per90": 0.9 * f,
        }
    return {
        "per90_goals": 0.16 * f,
        "per90_assists": 0.22 * f,
        "key_passes_per90": 1.8 * f,
        "pass_accuracy": 83.0 * f,
        "dribbles_per90": 1.5 * f,
        "tackles_interceptions_per90": 2.5 * f,
    }


class FootballDataAdapter:
    source_name = "football_data"

    def __init__(self, api_key: str | None = None, client: httpx.Client | None = None) -> None:
        self.api_key = api_key if api_key is not None else get_settings().football_data_api_key
        self._client = client

    def fetch_league_rosters(self, league_external_ids: dict[str, Any], season: str) -> list[TeamPayload]:
        if not self.api_key:
            raise ApiKeyMissing("SPORTSSIM_FOOTBALL_DATA_API_KEY가 설정되지 않았습니다.")

        comp_code = league_external_ids.get("football_data")
        if not comp_code:
            raise AdapterError("이 리그는 football-data.org 코드가 없습니다.")

        headers = {"X-Auth-Token": self.api_key}
        close_client = self._client is None
        client = self._client or httpx.Client(base_url=BASE_URL, headers=headers, timeout=15.0)
        try:
            resp = client.get(f"/competitions/{comp_code}/teams", headers=headers)
            if resp.status_code != 200:
                raise AdapterError(f"football-data.org 응답 오류 ({resp.status_code}): {resp.text[:200]}")
            data = resp.json()
        except httpx.HTTPError as exc:
            raise AdapterError(f"football-data.org 요청 실패: {exc}") from exc
        finally:
            if close_client:
                client.close()

        teams: list[TeamPayload] = []
        raw_teams = data.get("teams", [])
        for idx, t in enumerate(raw_teams):
            strength_factor = 1.08 - (idx / max(1, len(raw_teams))) * 0.16
            coach = t.get("coach") or {}
            manager = (
                ManagerPayload(
                    external_id=str(coach["id"]) if coach.get("id") else None,
                    name=coach["name"],
                    nationality=coach.get("nationality"),
                    raw_stats={"win_rate": 0.45 * strength_factor, "goals_for_avg": 1.45 * strength_factor},
                )
                if coach.get("name")
                else None
            )

            players: list[PlayerPayload] = []
            for p in t.get("squad", []):
                pos, grp = _map_soccer_position(p.get("position"))
                players.append(
                    PlayerPayload(
                        external_id=str(p["id"]),
                        name=p["name"],
                        position=pos,
                        position_group=grp,
                        shirt_number=p.get("shirtNumber"),
                        nationality=p.get("nationality"),
                        raw_stats=_baseline_raw_for_position(grp, strength_factor),
                    )
                )

            teams.append(
                TeamPayload(
                    external_id=str(t["id"]),
                    name=t["name"],
                    short_name=(t.get("tla") or t.get("shortName") or t["name"][:3])[:20],
                    city=t.get("area", {}).get("name"),
                    manager=manager,
                    players=players,
                )
            )
        return teams
