from dataclasses import dataclass, field
from typing import Any, Protocol


class AdapterError(Exception):
    pass


class ApiKeyMissing(AdapterError):
    pass


@dataclass(slots=True)
class PlayerPayload:
    external_id: str
    name: str
    position: str
    position_group: str
    shirt_number: int | None = None
    nationality: str | None = None
    raw_stats: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ManagerPayload:
    external_id: str | None
    name: str
    nationality: str | None = None
    raw_stats: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TeamPayload:
    external_id: str
    name: str
    short_name: str | None = None
    city: str | None = None
    manager: ManagerPayload | None = None
    players: list[PlayerPayload] = field(default_factory=list)


class LeagueRosterAdapter(Protocol):
    source_name: str

    def fetch_league_rosters(self, league_external_ids: dict[str, Any], season: str) -> list[TeamPayload]:
        ...
