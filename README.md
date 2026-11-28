# Sports Sim ⚽⚾🏀

실제 팀·선수 데이터를 바탕으로 **가상 경기**를 시뮬레이션하고, 결과를 예측해 게임머니를 버는 웹 게임입니다.

> 게임머니는 **현금으로 사거나 현금으로 바꿀 수 없습니다.** 유저 간 거래도 지원하지 않습니다.

## 기술 스택
- **FastAPI**, Pydantic v2
- **SQLAlchemy 2.x**, Alembic
- **SQLite**(WAL 모드). 프로덕션에서는 PostgreSQL로 전환 예정
- JWT 인증(OAuth2 password flow), bcrypt

## 빠른 시작
```bash
make install      # .venv 생성 후 의존성 설치
cp .env.example .env   # SPORTSSIM_SECRET_KEY 변경
make migrate      # DB 스키마 생성 (alembic upgrade head)
make seed-demo    # 종목 3, 리그 9, 데모 팀 36개(가상 선수·감독 포함)
make run          # http://127.0.0.1:8000/docs
make test
```

## 프로젝트 구조
```
app/
├── main.py              # 앱 팩토리, 라우터 등록
├── core/                # 설정(config), 보안(JWT/bcrypt), 시간 유틸
├── db/                  # Declarative Base, 엔진/세션(SQLite PRAGMA)
├── models/              # ORM: users, wallets(원장), sports/leagues/teams/players/managers
├── domain/attributes.py # 종목/포지션별 능력치 정의, 검증, 종합치(OVR) 계산
├── schemas/             # Pydantic 요청/응답 모델
├── services/            # 비즈니스 로직 (회원, 지갑 원장)
├── api/                 # 의존성(deps), 라우터
└── seed.py              # 기준 데이터 + 데모 데이터 시드
alembic/                 # DB 마이그레이션
tests/                   # pytest
```

## API(v1)
| Method | Path | 설명 |
|---|---|---|
| POST | `/api/v1/auth/register` | 회원가입(지갑 생성, 가입 보너스 지급) |
| POST | `/api/v1/auth/login` | 로그인(form: username=아이디 또는 이메일, password) |
| GET | `/api/v1/users/me` | 내 정보 |
| GET | `/api/v1/wallet` | 잔액 |
| GET | `/api/v1/wallet/transactions` | 거래 내역(원장, 최신순) |
| POST | `/api/v1/wallet/relief` | 파산 구제금(잔액이 기준 미만일 때, 하루 1회) |
| GET | `/api/v1/sports` | 종목 목록 |
| GET | `/api/v1/leagues?sport=` | 리그 목록 |
| GET | `/api/v1/leagues/{code}/teams` | 리그별 팀 |
| GET | `/api/v1/teams/{id}` | 팀 상세(감독, 선수, 능력치) |
| GET | `/api/v1/players/{id}` | 선수 상세(시즌별 능력치) |
| GET | `/api/v1/meta/attributes` | 능력치 정의(한글 라벨) |

## 설계 원칙
- **게임머니 원장**: 잔액 변경은 `services/wallet.apply_transaction()`으로만 합니다. 조건부 UPDATE로 처리해서 동시에 요청이 들어와도 잔액이 음수가 되지 않고, `idempotency_key`로 중복 지급을 막습니다.
- **능력치**: 0~100 정수이며 종목·포지션별 세트(`soccer_outfield`, `soccer_goalkeeper`, `baseball_batter`, `baseball_pitcher`, `basketball`, `manager`)로 나뉩니다. 시즌별로 `player_ratings`에 저장합니다.
- **데모 데이터**: `is_demo=True`인 가상 구단과 가상 인물입니다. P1에서 무료 API 어댑터로 실제 데이터를 받아 대체합니다.

## 로드맵
- [x] **P0** FastAPI 골격, SQLite, 인증, 지갑·원장, 리그·팀·선수·감독 데이터 구조
- [x] **P1** 무료 API 어댑터(football-data.org 등), 실제 기록 → 능력치 산출 공식
- [x] **P2** 축구 가상 경기 엔진(틱 기반), 배당 산출, "내 시뮬레이션", FM 2D 피치 GUI
- [x] **P3** 게임머니 베팅 체결, 경기 종료 자동 정산
- [x] **P4** 미니게임, 상점(주택·차량), 2.5D 타이쿤 타운, 스카우트 RPG & 블라인드(Fog of War), `/admin`
- [ ] **P5 (축구 고도화 집중)**
  - 스카우팅 해금 정보 기반 "내 시뮬레이션" 정확도 차등 적용
  - 축구 4대 리그 순위표 · 라운드 자동 편성 · 오버/언더 등 베팅 마켓 확장
  - FM 2D 피치 선수명 연동 · 전술/컨디션 반영
- [ ] **P6** PostgreSQL, Redis, 배포
- [ ] **Backlog (후순위)** 야구 · 농구 가상 경기 엔진 확장
