# 진행 상황 (PROGRESS)

> 작업 맥락을 기기/세션 간에 이어가기 위한 메모. 새 작업 환경(예: 집)에서
> 이 파일을 먼저 읽고 시작하면 된다.

마지막 업데이트: 2026-06-26

## 프로젝트 개요

토스증권 Open API 기반 **자동매매 · 시세 모니터링 · 데이터 수집/저장** 시스템.

- **백엔드**: Python + FastAPI + PostgreSQL
- **프론트(예정)**: Expo (React Native) → iOS · Android · 웹 한 코드베이스
- **저장소**: GitHub `woochanj/jusikAuto` (private)
- **보안 원칙**: 토스 `client_secret` 은 backend `.env` 에만. 앱/웹은 키를 갖지 않고
  backend REST API 만 호출. `.env` 는 `.gitignore` 로 git 제외.

## 현재까지 완료

- [x] 백엔드 골격 (`backend/`)
  - OAuth 토큰 발급·자동갱신 — `app/toss/auth.py`
  - 시세/계좌/주문 API 래퍼, 401 자동 재시도 — `app/toss/client.py`
  - PostgreSQL 비동기 연결 + 모델(price_snapshots/candles/order_records) — `app/db/`
  - FastAPI 서버 + health/market 라우터 — `app/main.py`, `app/routers/`
- [x] 의존성 설치 확인 (Python 3.14, 버전 핀 완화)
- [x] import 검증 통과
- [x] GitHub push 완료

## 막힌 지점 / 중요 메모

- **토스 API 는 IP 화이트리스트 방식**이다.
  - 키 자체는 정상. `/health/toss` 호출 시 `403 access_denied, "IP address not allowed"`.
  - 토스 WTS > 설정 > OpenAPI 화면에서 **현재 공인 IP 를 허용 IP 로 등록**해야 한다.
  - 공인 IP 확인: https://api.ipify.org
- **회사 네트워크/PC 로는 실제 토스 연결 테스트를 하지 않기로 함** (보안/오해 방지).
  - 코드 개발은 회사에서 해도 무방(외부 토스 호출만 안 하면 흔적 없음).
  - **실제 연결 테스트는 집 개인 네트워크에서** 진행.

## 다음 할 일 (집에서)

1. `git clone` 후 `cd backend && pip install -r requirements.txt`
2. `Copy-Item .env.example .env` → 토스 **API 키(=client_id)** / **시크릿 키(=client_secret)** 입력
   - 토스 표기: "API 키" = `TOSS_CLIENT_ID`, "시크릿 키" = `TOSS_CLIENT_SECRET`
3. 집 공인 IP 확인 → 토스 허용 IP 에 등록
4. `uvicorn app.main:app --reload` → http://localhost:8000/health/toss 가 `ok` 인지 확인
5. ok 되면 → **실제 시세 응답 형식 확인** → 자동매매 엔진 + 데이터 수집 스케줄러 구현 착수
   - (참고) 클라이언트의 엔드포인트 경로/필드명은 토스 문서 기준 작성. 실호출로 스키마 검증 필요.

## 운영 메모 (나중에)

- 자동매매 24시간 운영 → 고정 IP VPS(클라우드 서버)에 backend 배포, 그 서버 IP 하나만
  토스 허용 IP 로 등록. 집 유동 IP 문제 영구 해결.
- PostgreSQL 은 로컬에 없으면 Docker 로:
  `docker run -d --name jusik-pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=jusik -p 5432:5432 postgres:16`
