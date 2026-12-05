from tests.conftest import register_and_login


def test_simulation_reflects_scout_coverage_uncertainty(client, seeded):
    headers = register_and_login(client, username="sim_rookie")
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    res = client.post(
        "/api/v1/simulations/soccer",
        json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"], "iterations": 1000},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["home_coverage"] == 0
    assert data["away_coverage"] == 0
    assert data["uncertainty_pct"] == 18
    assert "불확실성" in data["confidence_label"]


def test_generate_round_and_standings(client, seeded):
    gen = client.post("/api/v1/leagues/EPL/rounds/generate")
    assert gen.status_code == 201, gen.text
    assert gen.json()["created_count"] == 2

    for mid in gen.json()["match_ids"]:
        r = client.post(f"/api/v1/matches/{mid}/tick", json={"minutes": 90})
        assert r.status_code == 200
        # 90분 동안 슈팅/골 이벤트에 선수명이 포함되는지 확인
        events_with_player = [ev for ev in r.json()["events"] if ev["player_id"] is not None]
        if events_with_player:
            assert events_with_player[0]["player_name"] is not None

    standings = client.get("/api/v1/leagues/EPL/standings").json()
    assert len(standings) == 4
    assert all(row["played"] == 1 for row in standings)
    assert sum(row["points"] for row in standings) in (4, 5, 6)  # 2경기 총 승점


def test_extended_markets_over_under_and_btts(client, seeded):
    headers = register_and_login(client, username="market_pro")
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    match = client.post(
        "/api/v1/matches",
        json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"], "seed": 555},
    ).json()
    assert match["over_2_5_odds"] >= 1.05
    assert match["btts_yes_odds"] >= 1.05

    # 오버/언더 양쪽 다 걸어서 정확히 1건 적중 확인
    for pick in ("over_2_5", "under_2_5", "btts_yes", "btts_no"):
        r = client.post(
            "/api/v1/bets",
            json={"match_id": match["id"], "pick": pick, "stake": 500},
            headers=headers,
        )
        assert r.status_code == 201, r.text

    finished = client.post(f"/api/v1/matches/{match['id']}/tick", json={"minutes": 90}).json()
    bets = client.get("/api/v1/bets", headers=headers).json()
    won = [b for b in bets if b["status"] == "won"]
    lost = [b for b in bets if b["status"] == "lost"]
    assert len(won) == 2 and len(lost) == 2

    total_goals = finished["home_score"] + finished["away_score"]
    both_scored = finished["home_score"] >= 1 and finished["away_score"] >= 1
    won_picks = {b["pick"] for b in won}
    assert ("over_2_5" if total_goals >= 3 else "under_2_5") in won_picks
    assert ("btts_yes" if both_scored else "btts_no") in won_picks
