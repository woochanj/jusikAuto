# jusikAuto — backend

토스증권 Open API 중계 + 자동매매 엔진 + 데이터 수집/저장 (FastAPI).

## 1. 환경 준비

```powershell
cd backend

# (권장) 가상환경
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## 2. 환경변수 설정

`.env.example` 을 복사해 `.env` 를 만들고 값을 채운다. **`.env` 는 git 에 올라가지 않는다.**

```powershell
Copy-Item .env.example .env
notepad .env
```

채워야 할 값:
- `TOSS_CLIENT_ID`, `TOSS_CLIENT_SECRET` — 토스증권 WTS > 설정 > OpenAPI 에서 발급
- `DATABASE_URL` — PostgreSQL 접속 정보
- `TOSS_ACCOUNT_SEQ` — (나중에) `/api/v1/accounts` 조회로 확인 후 입력

## 3. PostgreSQL 준비

로컬에 PostgreSQL 이 없으면 Docker 로 띄우는 게 가장 간단하다:

```powershell
docker run -d --name jusik-pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=jusik -p 5432:5432 postgres:16
```

`DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/jusik`

## 4. 서버 실행

```powershell
uvicorn app.main:app --reload
```

## 5. 동작 확인 (브라우저 또는 curl)

| 목적 | URL |
|------|-----|
| 서버 살아있나 | http://localhost:8000/health |
| **토스 키 유효한가** | http://localhost:8000/health/toss |
| DB 연결되나 | http://localhost:8000/health/db |
| 현재가 조회 | http://localhost:8000/api/market/prices?symbols=005930 |
| API 문서(Swagger) | http://localhost:8000/docs |

`/health/toss` 가 `{"status":"ok"}` 면 키 발급/인증이 정상이다.

## 구조 메모

- `app/toss/auth.py` — OAuth 토큰 발급·캐싱·자동 갱신 (만료 30초 전 재발급)
- `app/toss/client.py` — 시세/계좌/주문 래퍼. 401 시 토큰 재발급 후 1회 재시도
- `app/db/models.py` — `price_snapshots`, `candles`, `order_records` 테이블
- 자동매매 엔진 / 데이터 수집 스케줄러는 다음 단계에서 추가
