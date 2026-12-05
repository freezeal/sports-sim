import pytest

from app.domain.attributes import ATTRIBUTE_SETS, attribute_set_for, compute_overall, validate_attributes


def test_list_sports_and_leagues(client, seeded):
    sports = client.get("/api/v1/sports").json()
    assert {s["code"] for s in sports} == {"soccer", "baseball", "basketball"}

    leagues = client.get("/api/v1/leagues").json()
    assert {lg["code"] for lg in leagues} == {
        "EPL", "SERIE_A", "BUNDESLIGA", "LA_LIGA", "K_LEAGUE", "MLB", "KBO", "NPB", "NBA", "KBL"
    }
    soccer = client.get("/api/v1/leagues?sport=soccer").json()
    assert len(soccer) == 5 and all(lg["sport_code"] == "soccer" for lg in soccer)


def test_league_teams_and_team_detail(client, seeded):
    assert client.get("/api/v1/leagues/nope").status_code == 404

    teams = client.get("/api/v1/leagues/epl/teams").json()
    assert len(teams) == 4 and all(t["is_demo"] for t in teams)

    detail = client.get(f"/api/v1/teams/{teams[0]['id']}").json()
    assert detail["league"]["code"] == "EPL"
    assert detail["manager"] is not None
    assert len(detail["players"]) == 18
    gk = next(p for p in detail["players"] if p["position_group"] == "GK")
    assert gk["current_rating"]["attribute_set"] == "soccer_goalkeeper"


def test_player_detail(client, seeded):
    teams = client.get("/api/v1/leagues/KBO/teams").json()
    player_id = client.get(f"/api/v1/teams/{teams[0]['id']}").json()["players"][0]["id"]
    p = client.get(f"/api/v1/players/{player_id}").json()
    assert p["position_group"] == "P"
    assert set(p["ratings"][0]["attributes"]) == set(ATTRIBUTE_SETS["baseball_pitcher"].keys)


def test_seed_is_idempotent(session_factory, seeded):
    from sqlalchemy import func, select

    from app.models import League, Team
    from app.seed import seed_demo, seed_reference

    with session_factory() as s:
        seed_reference(s)
        assert seed_demo(s) == 0
        s.commit()
        assert s.scalar(select(func.count()).select_from(League)) == 10
        assert s.scalar(select(func.count()).select_from(Team)) == 40


def test_meta_attributes(client):
    sets = {s["key"]: s for s in client.get("/api/v1/meta/attributes").json()}
    labels = [a["label_ko"] for a in sets["soccer_outfield"]["attributes"]]
    assert labels == ["스피드", "패스", "슈팅", "전술이해도", "수비", "공격", "집중"]


def test_attribute_validation():
    s = attribute_set_for("basketball", "G")
    good = {k: 70 for k in s.keys}
    assert validate_attributes(s.key, good) == good
    assert compute_overall(s.key, good) == 70

    with pytest.raises(ValueError):
        validate_attributes(s.key, {**good, "speed": 50})
    with pytest.raises(ValueError):
        validate_attributes(s.key, {**good, "accuracy": 101})
    with pytest.raises(ValueError):
        attribute_set_for("soccer", "XX")


def test_manager_overall_excludes_aggression():
    attrs = {"tactics": 80, "man_management": 80, "game_management": 80, "aggression": 0, "crisis": 80}
    assert compute_overall("manager", attrs) == 80
