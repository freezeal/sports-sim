def test_create_and_tick_soccer_match(client, seeded):
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    home_id, away_id = teams[0]["id"], teams[1]["id"]

    # 경기 생성
    r = client.post("/api/v1/matches", json={"home_team_id": home_id, "away_team_id": away_id, "seed": 777})
    assert r.status_code == 201, r.text
    match = r.json()
    assert match["status"] == "scheduled"
    assert match["minute"] == 0
    assert match["home_odds"] >= 1.05
    assert len(match["odds_snapshots"]) == 1

    # 30분 진행
    r = client.post(f"/api/v1/matches/{match['id']}/tick", json={"minutes": 30})
    assert r.status_code == 200, r.text
    m30 = r.json()
    assert m30["status"] == "live"
    assert m30["minute"] == 30
    assert any(ev["event_type"] == "kickoff" for ev in m30["events"])
    assert len(m30["odds_snapshots"]) == 2

    # 나머지 60분 진행 → 경기 종료
    r = client.post(f"/api/v1/matches/{match['id']}/tick", json={"minutes": 60})
    assert r.status_code == 200
    m90 = r.json()
    assert m90["status"] == "finished"
    assert m90["minute"] == 90
    assert any(ev["event_type"] == "fulltime" for ev in m90["events"])

    # 종료 후 추가 틱 불가
    assert client.post(f"/api/v1/matches/{match['id']}/tick", json={"minutes": 5}).status_code == 400


def test_match_reproducibility_with_same_seed(client, seeded):
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    m1 = client.post("/api/v1/matches", json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"], "seed": 999}).json()
    m2 = client.post("/api/v1/matches", json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"], "seed": 999}).json()

    r1 = client.post(f"/api/v1/matches/{m1['id']}/tick", json={"minutes": 90}).json()
    r2 = client.post(f"/api/v1/matches/{m2['id']}/tick", json={"minutes": 90}).json()
    assert (r1["home_score"], r1["away_score"]) == (r2["home_score"], r2["away_score"])
    assert [e["description"] for e in r1["events"]] == [e["description"] for e in r2["events"]]


def test_match_validation_rejects_same_team_and_non_soccer(client, seeded):
    epl_teams = client.get("/api/v1/leagues/EPL/teams").json()
    assert client.post("/api/v1/matches", json={"home_team_id": epl_teams[0]["id"], "away_team_id": epl_teams[0]["id"]}).status_code == 400

    kbo_teams = client.get("/api/v1/leagues/KBO/teams").json()
    assert client.post("/api/v1/matches", json={"home_team_id": kbo_teams[0]["id"], "away_team_id": kbo_teams[1]["id"]}).status_code == 400


def test_user_soccer_simulation(client, seeded):
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    r = client.post(
        "/api/v1/simulations/soccer",
        json={
            "home_team_id": teams[0]["id"],
            "away_team_id": teams[1]["id"],
            "minute": 60,
            "home_score": 1,
            "away_score": 0,
            "iterations": 1500,
        },
    )
    assert r.status_code == 200, r.text
    sim = r.json()
    total_prob = sim["home_win_prob"] + sim["draw_prob"] + sim["away_win_prob"]
    assert abs(total_prob - 1.0) < 0.02
    assert sim["home_odds"] >= 1.05
    assert len(sim["top_scores"]) == 5
    # 1:0 리드 상태이므로 홈 승 확률이 원정 승보다 높아야 함
    assert sim["home_win_prob"] > sim["away_win_prob"]
