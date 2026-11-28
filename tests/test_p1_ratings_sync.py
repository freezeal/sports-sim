import httpx
import pytest
from sqlalchemy import select

from app.domain.rating_engine import compute_rating_from_raw
from app.models import League, Team
from app.services.adapters.football_data import FootballDataAdapter
from app.services.adapters.mlb_stats import MlbStatsAdapter
from app.services.sync import sync_league


def test_rating_engine_all_sets():
    for set_key in (
        "soccer_outfield",
        "soccer_goalkeeper",
        "baseball_batter",
        "baseball_pitcher",
        "basketball",
        "manager",
    ):
        attrs, ovr = compute_rating_from_raw(set_key, {})
        assert 25 <= ovr <= 99
        assert all(25 <= v <= 99 for v in attrs.values())

    # 높은 기록은 더 높은 능력치를 생성해야 함
    _, low_ovr = compute_rating_from_raw("soccer_outfield", {"per90_goals": 0.0, "pass_accuracy": 62.0})
    _, high_ovr = compute_rating_from_raw("soccer_outfield", {"per90_goals": 0.7, "pass_accuracy": 91.0})
    assert high_ovr > low_ovr


def test_recalculate_player_endpoint(client, seeded):
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    players = client.get(f"/api/v1/teams/{teams[0]['id']}").json()["players"]
    outfield = next(p for p in players if p["position_group"] == "FW")

    r = client.post(
        f"/api/v1/players/{outfield['id']}/recalculate",
        json={
            "per90_goals": 0.68,
            "per90_assists": 0.35,
            "shots_on_target_per90": 1.8,
            "xg_per90": 0.62,
            "pass_accuracy": 86.0,
            "key_passes_per90": 2.4,
            "dribbles_per90": 2.8,
            "minutes_played": 2700,
            "late_impact": 82,
        },
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["source"] == "manual"
    assert data["overall"] >= 70
    assert data["attributes"]["shooting"] >= 80


def test_sync_missing_api_key(client, seeded):
    r = client.post("/api/v1/leagues/EPL/sync")
    assert r.status_code == 400
    assert "SPORTSSIM_FOOTBALL_DATA_API_KEY" in r.json()["detail"]


def test_football_data_adapter_sync(db, seeded):
    mock_payload = {
        "teams": [
            {
                "id": 65,
                "name": "Manchester City FC",
                "shortName": "Man City",
                "tla": "MCI",
                "area": {"name": "England"},
                "coach": {"id": 1001, "name": "Pep Guardiola", "nationality": "Spain"},
                "squad": [
                    {"id": 10, "name": "Erling Haaland", "position": "Centre-Forward", "shirtNumber": 9, "nationality": "Norway"},
                    {"id": 11, "name": "Ederson", "position": "Goalkeeper", "shirtNumber": 31, "nationality": "Brazil"},
                ],
            }
        ]
    }
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=mock_payload))
    with httpx.Client(base_url="https://api.football-data.org/v4", transport=transport) as http_client:
        adapter = FootballDataAdapter(api_key="test-key", client=http_client)
        league = db.scalar(select(League).where(League.code == "EPL"))
        res = sync_league(db, league, adapter=adapter)
        db.commit()

    assert res.teams_synced == 1
    assert res.players_synced == 2
    team = db.scalar(select(Team).where(Team.league_id == league.id, Team.name == "Manchester City FC"))
    assert team is not None and not team.is_demo
    assert team.manager is not None and team.manager.name == "Pep Guardiola"
    assert len(team.players) == 2


def test_mlb_stats_adapter_sync(db, seeded):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/teams"):
            return httpx.Response(200, json={"teams": [{"id": 119, "name": "Los Angeles Dodgers", "abbreviation": "LAD", "locationName": "Los Angeles"}]})
        if request.url.path.endswith("/roster"):
            return httpx.Response(200, json={"roster": [
                {"person": {"id": 660271, "fullName": "Shohei Ohtani"}, "jerseyNumber": "17", "position": {"abbreviation": "DH"}},
                {"person": {"id": 621111, "fullName": "Walker Buehler"}, "jerseyNumber": "21", "position": {"abbreviation": "P"}},
            ]})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with httpx.Client(base_url="https://statsapi.mlb.com/api/v1", transport=transport) as http_client:
        adapter = MlbStatsAdapter(client=http_client)
        league = db.scalar(select(League).where(League.code == "MLB"))
        res = sync_league(db, league, adapter=adapter)
        db.commit()

    assert res.teams_synced == 1
    assert res.players_synced == 2
