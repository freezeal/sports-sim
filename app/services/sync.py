"""외부 무료 API 데이터를 DB(Team, Player, PlayerRating, Manager)에 동기화."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.attributes import attribute_set_for
from app.domain.rating_engine import compute_rating_from_raw
from app.models import League, Manager, Player, PlayerRating, Team
from app.services.adapters.base import AdapterError, LeagueRosterAdapter
from app.services.adapters.football_data import FootballDataAdapter
from app.services.adapters.mlb_stats import MlbStatsAdapter


@dataclass(slots=True)
class SyncResult:
    league_code: str
    source: str
    teams_synced: int
    players_synced: int


def get_adapter_for_league(league: League) -> LeagueRosterAdapter:
    if league.sport.code == "soccer":
        return FootballDataAdapter()
    if league.code == "MLB":
        return MlbStatsAdapter()
    raise AdapterError(f"{league.code} 리그는 아직 자동 무료 API 어댑터가 연결되지 않았습니다 (수동/데모 시드 사용).")


def sync_league(db: Session, league: League, adapter: LeagueRosterAdapter | None = None) -> SyncResult:
    adapter = adapter or get_adapter_for_league(league)
    payloads = adapter.fetch_league_rosters(league.external_ids or {}, league.current_season)
    source = adapter.source_name

    teams_synced = 0
    players_synced = 0

    for tp in payloads:
        team = db.scalar(select(Team).where(Team.league_id == league.id, Team.name == tp.name))
        if team is None:
            team = Team(league_id=league.id, name=tp.name)
            db.add(team)
        team.short_name = tp.short_name
        team.city = tp.city
        team.is_demo = False
        team.external_ids = {**(team.external_ids or {}), source: tp.external_id}
        db.flush()
        teams_synced += 1

        if tp.manager is not None:
            m_attrs, m_ovr = compute_rating_from_raw("manager", tp.manager.raw_stats)
            mgr = team.manager or Manager(team_id=team.id, name=tp.manager.name)
            mgr.name = tp.manager.name
            mgr.nationality = tp.manager.nationality
            mgr.attributes = m_attrs
            mgr.overall = m_ovr
            mgr.source = "api"
            if tp.manager.external_id:
                mgr.external_ids = {**(mgr.external_ids or {}), source: tp.manager.external_id}
            db.add(mgr)

        for pp in tp.players:
            player = db.scalar(select(Player).where(Player.team_id == team.id, Player.name == pp.name))
            if player is None:
                player = Player(team_id=team.id, name=pp.name, position=pp.position, position_group=pp.position_group)
                db.add(player)
            player.position = pp.position
            player.position_group = pp.position_group
            player.shirt_number = pp.shirt_number
            player.nationality = pp.nationality
            player.external_ids = {**(player.external_ids or {}), source: pp.external_id}
            db.flush()

            attr_set = attribute_set_for(league.sport.code, pp.position_group)
            attrs, ovr = compute_rating_from_raw(attr_set.key, pp.raw_stats)

            rating = db.scalar(
                select(PlayerRating).where(
                    PlayerRating.player_id == player.id, PlayerRating.season == league.current_season
                )
            )
            if rating is None:
                rating = PlayerRating(
                    player_id=player.id,
                    season=league.current_season,
                    attribute_set=attr_set.key,
                )
            rating.attributes = attrs
            rating.overall = ovr
            rating.source = "api"
            db.add(rating)
            players_synced += 1

    db.flush()
    return SyncResult(
        league_code=league.code,
        source=source,
        teams_synced=teams_synced,
        players_synced=players_synced,
    )
