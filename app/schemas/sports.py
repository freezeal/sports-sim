from datetime import date

from pydantic import BaseModel, ConfigDict


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SportRead(_ORM):
    id: int
    code: str
    name: str
    name_ko: str


class LeagueRead(_ORM):
    id: int
    code: str
    name: str
    name_ko: str
    country: str
    sport_code: str
    current_season: str


class TeamRead(_ORM):
    id: int
    league_id: int
    name: str
    short_name: str | None
    city: str | None
    is_demo: bool


class PlayerRatingRead(_ORM):
    season: str
    attribute_set: str
    attributes: dict[str, int]
    overall: int
    source: str


class PlayerRead(_ORM):
    id: int
    team_id: int | None
    name: str
    position: str
    position_group: str
    shirt_number: int | None
    nationality: str | None
    birth_date: date | None
    current_rating: PlayerRatingRead | None


class PlayerDetail(PlayerRead):
    ratings: list[PlayerRatingRead]


class ManagerRead(_ORM):
    id: int
    name: str
    nationality: str | None
    attributes: dict[str, int]
    overall: int
    source: str


class TeamDetail(TeamRead):
    league: LeagueRead
    manager: ManagerRead | None
    players: list[PlayerRead]


class AttributeDefRead(_ORM):
    key: str
    label_ko: str
    description: str


class AttributeSetRead(_ORM):
    key: str
    label_ko: str
    attributes: list[AttributeDefRead]
