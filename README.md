# jusikAuto

토스증권 Open API 기반 **자동매매 · 시세 모니터링 · 데이터 수집/저장** 시스템.

## 아키텍처

```
jusikAuto/                (모노레포)
├── backend/              ← Python / FastAPI  (지금 구현됨)
│   ├── app/
│   │   ├── config.py        설정 로드 (.env)
│   │   ├── main.py          FastAPI 진입점
│   │   ├── toss/            토스 API 인증·클라이언트
│   │   ├── db/              PostgreSQL 연결·모델
│   │   └── routers/         REST 엔드포인트 (health, market)
│   ├── requirements.txt
│   └── .env.example
├── apps/mobile/         ← Expo (React Native) : iOS·Android·웹  (예정)
└── packages/shared/     ← 공유 TS 타입·API 클라이언트          (예정)
```

**보안 원칙**: 토스 `client_secret` 은 **backend 에만** 존재한다. 앱/웹은 절대 키를
갖지 않고 backend REST API 만 호출한다.

## 백엔드 실행

자세한 절차는 [backend/README.md](backend/README.md) 참고.

```powershell
cd backend
Copy-Item .env.example .env      # .env 를 열어 실제 키를 채운다
pip install -r requirements.txt
uvicorn app.main:app --reload
```

서버가 뜨면:
- API 문서:        http://localhost:8000/docs
- 토스 키 점검:    http://localhost:8000/health/toss
- DB 연결 점검:    http://localhost:8000/health/db
