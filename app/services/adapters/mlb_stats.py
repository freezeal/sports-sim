"""MLB Stats API (statsapi.mlb.com) 무료 어댑터. API 키 불필요."""

from typing import Any

import httpx

from app.services.adapters.base import AdapterError, PlayerPayload, TeamPayload

BASE_URL = "https://statsapi.mlb.com/api/v1"


def _map_mlb_position(abbr: str | None) -> tuple[str, str]:
    p = (abbr or "IF").upper()
    if p in {"P", "SP", "RP"}:
        return p, "P"
    if p == "C":
        return "C", "C"
    if p in {"LF", "CF", "RF", "OF", "DH"}:
        return p if p != "DH" else "OF", "OF"
    return p[:10], "IF"


class MlbStatsAdapter:
    source_name = "mlb_stats"

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client

    def fetch_league_rosters(self, league_external_ids: dict[str, Any], season: str) -> list[TeamPayload]:
        sport_id = league_external_ids.get("mlb_stats_sport_id", 1)
        close_client = self._client is None
        client = self._client or httpx.Client(base_url=BASE_URL, timeout=15.0)
        try:
            resp = client.get("/teams", params={"sportId": sport_id, "season": season})
            if resp.status_code != 200:
                raise AdapterError(f"MLB Stats API 응답 오류 ({resp.status_code})")
            raw_teams = resp.json().get("teams", [])

            teams: list[TeamPayload] = []
            for t in raw_teams[:10]:  # 무료 동기화 속도 보호
                team_id = t["id"]
                r_resp = client.get(f"/teams/{team_id}/roster", params={"rosterType": "active"})
                roster_rows = r_resp.json().get("roster", []) if r_resp.status_code == 200 else []
                players: list[PlayerPayload] = []
                for row in roster_rows:
                    person = row.get("person", {})
                    pos_abbr = row.get("position", {}).get("abbreviation")
                    pos, grp = _map_mlb_position(pos_abbr)
                    jersey = row.get("jerseyNumber")
                    players.append(
                        PlayerPayload(
                            external_id=str(person.get("id", "")),
                            name=person.get("fullName", "Unknown"),
                            position=pos,
                            position_group=grp,
                            shirt_number=int(jersey) if jersey and str(jersey).isdigit() else None,
                            raw_stats={},  # 기본 평균치로 산출
                        )
                    )
                teams.append(
                    TeamPayload(
                        external_id=str(team_id),
                        name=t["name"],
                        short_name=(t.get("abbreviation") or t["name"][:3])[:20],
                        city=t.get("locationName"),
                        players=players,
                    )
                )
            return teams
        except httpx.HTTPError as exc:
            raise AdapterError(f"MLB Stats API 요청 실패: {exc}") from exc
        finally:
            if close_client:
                client.close()
