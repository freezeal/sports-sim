from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# 제약조건 이름 규칙: Alembic(특히 SQLite batch 모드)에서 마이그레이션을 안정적으로 하기 위함
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
