from app.core.config import get_settings
from tests.conftest import register_and_login

settings = get_settings()


def test_place_bet_and_auto_settle_on_fulltime(client, seeded):
    headers = register_and_login(client, username="bettor")
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    match = client.post(
        "/api/v1/matches",
        json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"], "seed": 777},
    ).json()

    # 사전 베팅 3건 (홈/무/원정 모두 걸어서 최소 1건은 반드시 적중하도록 검증)
    for pick in ("home", "draw", "away"):
        r = client.post(
            "/api/v1/bets",
            json={"match_id": match["id"], "pick": pick, "stake": 1000},
            headers=headers,
        )
        assert r.status_code == 201, r.text
        assert r.json()["bet"]["status"] == "pending"

    assert client.get("/api/v1/wallet", headers=headers).json()["balance"] == settings.signup_bonus - 3000

    # 경기 90분 종료 → 자동 정산
    finished = client.post(f"/api/v1/matches/{match['id']}/tick", json={"minutes": 90}).json()
    assert finished["status"] == "finished"

    my_bets = client.get("/api/v1/bets", headers=headers).json()
    assert len(my_bets) == 3
    won = [b for b in my_bets if b["status"] == "won"]
    lost = [b for b in my_bets if b["status"] == "lost"]
    assert len(won) == 1 and len(lost) == 2
    assert won[0]["payout"] == won[0]["potential_payout"]

    expected_balance = settings.signup_bonus - 3000 + won[0]["payout"]
    assert client.get("/api/v1/wallet", headers=headers).json()["balance"] == expected_balance

    # 종료된 경기에는 추가 베팅 불가
    assert (
        client.post(
            "/api/v1/bets",
            json={"match_id": match["id"], "pick": "home", "stake": 500},
            headers=headers,
        ).status_code
        == 400
    )


def test_bet_insufficient_funds_and_pending_relief_block(client, seeded):
    headers = register_and_login(client, username="allin_user")
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    match = client.post(
        "/api/v1/matches",
        json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"], "seed": 123},
    ).json()

    # 잔액 초과 베팅 불가
    assert (
        client.post(
            "/api/v1/bets",
            json={"match_id": match["id"], "pick": "home", "stake": settings.signup_bonus + 100},
            headers=headers,
        ).status_code
        == 400
    )

    # 전액 올인
    r = client.post(
        "/api/v1/bets",
        json={"match_id": match["id"], "pick": "home", "stake": settings.signup_bonus},
        headers=headers,
    )
    assert r.status_code == 201
    assert r.json()["balance"] == 0

    # 미정산 베팅이 남아 있으면 잔액이 0이어도 파산 구제 불가 (어뷰징 방지)
    relief_blocked = client.post("/api/v1/wallet/relief", headers=headers)
    assert relief_blocked.status_code == 400
    assert "미정산" in relief_blocked.json()["detail"]
