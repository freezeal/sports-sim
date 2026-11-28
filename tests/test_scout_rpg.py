import random

from sqlalchemy import select

from app.models import ShopItem, TransactionType, User
from app.services import lifestyle as lifestyle_service
from app.services import scout as scout_service
from app.services import wallet as wallet_service
from tests.conftest import register_and_login


def test_scout_profile_item_bonus_and_stat_allocation(client, db, seeded):
    headers = register_and_login(client, username="scout_master")
    prof = client.get("/api/v1/scout/profile", headers=headers).json()
    assert prof["level"] == 1
    assert prof["base"]["intel"] == 30
    assert prof["item_bonuses"]["intel"] == 0

    # 상점 차량(GT 스포츠 쿠페: current_eye +8, intel +8) 구매 및 장착
    user = db.scalar(select(User).where(User.username == "scout_master"))
    wallet_service.apply_transaction(db, user.wallet.id, 200_000, TransactionType.MINIGAME_REWARD)
    gt = db.scalar(select(ShopItem).where(ShopItem.code == "car_gt"))
    asset, _ = lifestyle_service.buy_shop_item(db, user, gt.id)
    lifestyle_service.equip_user_asset(db, user.id, asset.id)
    db.commit()

    prof2 = client.get("/api/v1/scout/profile", headers=headers).json()
    assert prof2["item_bonuses"]["current_eye"] == 8
    assert prof2["item_bonuses"]["intel"] == 8
    assert prof2["total"]["intel"] == 38

    # 경험치 누적 후 레벨업 & 스탯 포인트 투자
    eff = scout_service.get_effective_stats(db, user.id)
    eff.profile.stat_points += 2
    db.commit()

    alloc = client.post(
        "/api/v1/scout/profile/allocate",
        json={"stat_key": "tactical_iq", "points": 2},
        headers=headers,
    )
    assert alloc.status_code == 200
    assert alloc.json()["base"]["tactical_iq"] == 32
    assert alloc.json()["stat_points"] == 0


def test_fog_of_war_follow_and_scouting_reveal(client, db, seeded):
    headers = register_and_login(client, username="fog_user")
    teams = client.get("/api/v1/leagues/EPL/teams").json()
    team_id = teams[0]["id"]

    # 스카우팅 전: 모두 hidden (??? 상태)
    fog = client.get(f"/api/v1/scout/teams/{team_id}", headers=headers).json()
    assert fog["knowledge_coverage"] == 0
    assert fog["scout_cost"] == 500
    assert fog["manager"]["scout_status"] == "hidden"
    assert fog["manager"]["attributes"] is None
    assert all(p["current_rating"]["scout_status"] == "hidden" for p in fog["players"])

    # 팀 팔로우 → 스카우팅 비용 20% 할인 (400 P)
    f_res = client.post(f"/api/v1/scout/teams/{team_id}/follow", headers=headers).json()
    assert f_res["is_followed"] is True
    fog2 = client.get(f"/api/v1/scout/teams/{team_id}", headers=headers).json()
    assert fog2["is_followed"] is True
    assert fog2["scout_cost"] == 400

    # 결정적 난수로 스카우팅 성공 테스트 (Random(1).random() == 0.134...)
    user = db.scalar(select(User).where(User.username == "fog_user"))
    res = scout_service.run_scouting(db, user, team_id, rng=random.Random(1))
    db.commit()
    assert res["outcome"] == "success"
    assert res["revealed_players"] >= 2

    fog3 = client.get(f"/api/v1/scout/teams/{team_id}", headers=headers).json()
    assert fog3["knowledge_coverage"] > 0
    revealed = [p for p in fog3["players"] if p["current_rating"]["scout_status"] != "hidden"]
    assert len(revealed) >= 2
    assert revealed[0]["current_rating"]["overall"] is not None
