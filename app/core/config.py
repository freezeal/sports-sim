from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET = "dev-only-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SPORTSSIM_", extra="ignore")

    app_name: str = "Sports Sim"
    api_prefix: str = "/api/v1"
    debug: bool = False

    database_url: str = "sqlite:///./sports_sim.db"
    sql_echo: bool = False

    secret_key: str = DEFAULT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # 일일 리셋(파산 구제 등) 기준 타임존
    timezone: str = "Asia/Seoul"

    # 게임 경제
    signup_bonus: int = 10_000
    relief_amount: int = 1_000  # 파산 구제금
    relief_threshold: int = 100  # 잔액이 이 값 미만일 때 구제 신청 가능
    house_margin: float = 0.05  # 배당 마진 (5%)

    # 외부 무료 API 키 (선택)
    football_data_api_key: str | None = None

    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
