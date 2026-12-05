from app.seed import seed_demo, seed_reference
from tests.conftest import register_and_login


def test_admin_requires_is_admin(client, seeded):
    headers = register_and_login(client, username="normaluser")
    assert client.get("/api/v1/admin/overview", headers=headers).status_code == 403


def test_admin_overview_and_balance_adjust(client, session_factory):
    with session_factory() as s:
        seed_reference(s)
        seed_demo(s, seed=1)
        s.commit()

    # admin / admin 로그인
    tok = client.post("/api/v1/auth/login", data={"username": "admin", "password": "admin"}).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {tok}"}

    ov = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert ov.status_code == 200, ov.text
    data = ov.json()
    assert data["leagues"] == 10
    assert data["teams"] == 40
    assert data["shop_items"] == 8

    users = client.get("/api/v1/admin/users", headers=admin_headers).json()
    admin_row = next(u for u in users if u["username"] == "admin")
    assert admin_row["balance"] == 100_000

    # 잔액 조정 (+50,000 P)
    adj = client.post(
        f"/api/v1/admin/users/{admin_row['id']}/adjust-balance",
        json={"amount": 50_000, "memo": "테스트 지급"},
        headers=admin_headers,
    )
    assert adj.status_code == 200
    assert adj.json()["balance"] == 150_000

    # 원장/리그 요약 조회
    assert len(client.get("/api/v1/admin/transactions", headers=admin_headers).json()) >= 2
    assert len(client.get("/api/v1/admin/leagues-summary", headers=admin_headers).json()) == 10


def test_admin_delete_match_refunds_pending_bets(client, session_factory):
    with session_factory() as s:
        seed_reference(s)
        seed_demo(s, seed=1)
        s.commit()

    tok = client.post("/api/v1/auth/login", data={"username": "admin", "password": "admin"}).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {tok}"}

    teams = client.get("/api/v1/leagues/EPL/teams").json()
    match = client.post(
        "/api/v1/matches",
        json={"home_team_id": teams[0]["id"], "away_team_id": teams[1]["id"]},
    ).json()

    # admin이 해당 경기에 2,000 P 베팅
    bet_res = client.post(
        "/api/v1/bets",
        json={"match_id": match["id"], "pick": "home", "stake": 2000},
        headers=admin_headers,
    )
    assert bet_res.status_code == 201
    assert bet_res.json()["balance"] == 98_000

    # 일반 유저는 삭제 불가
    user_headers = register_and_login(client, username="notadmin")
    assert client.delete(f"/api/v1/admin/matches/{match['id']}", headers=user_headers).status_code == 403

    # 어드민이 경기 삭제 → 미정산 베팅 환불 (100,000 P 복구)
    del_res = client.delete(f"/api/v1/admin/matches/{match['id']}", headers=admin_headers)
    assert del_res.status_code == 200, del_res.text
    assert del_res.json()["refunded_bets"] == 1
    assert client.get("/api/v1/wallet", headers=admin_headers).json()["balance"] == 100_000
    assert client.get(f"/api/v1/matches/{match['id']}").status_code == 404
