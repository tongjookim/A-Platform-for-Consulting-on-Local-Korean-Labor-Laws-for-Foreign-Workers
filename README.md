# visa-labor-app

외국인 체류·취업·노무 상담 앱의 **개발 환경 모노레포**입니다.
`code_artifact.md` 자료집의 아키텍처를 기준으로, 다음 3개 핵심 모듈을 실제로 실행 가능한 형태로 구현했습니다.

1. **체류자격별 취업 가능 업종 규칙 엔진** (버전 관리되는 JSON 규칙 팩)
2. **체류기간 연장·취업정보 변경신고 일정 계산** (D-Day / 신고 기한)
3. **다국어 노무 상담 접수** (AES-256-GCM 암호화 저장 + 공식 창구 연결)

| 영역 | 선택 기술 |
| --- | --- |
| 웹 | Rust 1.85+, Axum 0.8, Askama 0.14 (서버 렌더링, 점진적 향상) |
| 다국어 | 자체 메시지 카탈로그 (ko, en, zh, vi, th, tl, id, uz, km, ne) |
| 폼 상호작용 | 풀페이지 POST + 서버 재렌더링, 제출 중복 방지용 소량 JS |
| API | FastAPI, Pydantic v2, SQLModel, SQLite |
| 보안 | 앱 레벨 AES-256-GCM 필드 암호화, 관리자 키, CORS 제한 |
| 인프라(선택) | PostgreSQL, Redis (`docker-compose.yml` 프로파일) |

---

## 1. 폴더 구조

```
visa-labor-app/
├─ apps/
│  ├─ web/                     # Rust 웹 앱 (Axum + Askama SSR)
│  │  ├─ Cargo.toml
│  │  ├─ messages/             # 로케일별 UI 메시지 (ko/en 전체, 나머지 부분 번역)
│  │  ├─ src/
│  │  │  ├─ main.rs            # 라우터 · 정적 자산 서빙 · 기동
│  │  │  ├─ handlers.rs        # 페이지 핸들러 · 폼 검증 · 재렌더링
│  │  │  ├─ views.rs           # Askama 템플릿 구조체 · 표시용 뷰 모델
│  │  │  ├─ api.rs             # FastAPI 클라이언트
│  │  │  ├─ models.rs          # API 응답 모델 (camelCase)
│  │  │  ├─ i18n.rs            # 메시지 임베드 · 병합 · 폴백
│  │  │  └─ format.rs          # 날짜 계산 · 로케일별 표기
│  │  ├─ templates/            # layout · home · visa · check · deadlines · consult · error
│  │  └─ static/               # style.css · app.js
│  └─ api/                     # FastAPI 백엔드
│     ├─ app/
│     │  ├─ domain/            # 규칙 엔진, 일정 계산 (순수 로직)
│     │  ├─ api/routes/        # /rules, /deadlines, /consultations, /meta
│     │  ├─ core/              # 설정, 로케일, 암호화
│     │  ├─ db/                # SQLModel 모델/세션
│     │  └─ schemas/           # 요청/응답 스키마 + 매퍼
│     ├─ data/
│     │  ├─ rules/visas/       # 체류자격별 규칙 팩 (9종)
│     │  ├─ rules/catalog/     # 업종 카탈로그 (20종)
│     │  ├─ rules/policy.json  # 연장·신고 기한 정책
│     │  └─ sources.json       # 공식 기관·자료 목록
│     └─ tests/
├─ docs/                       # 아키텍처·컴플라이언스·원자료
└─ scripts/                    # Windows용 설정/실행/테스트 스크립트
```

> 메시지 JSON과 CSS/JS는 빌드 시 바이너리에 포함(`include_str!`)되므로,
> 실행 파일만 있으면 별도 정적 파일 없이 구동됩니다.

---

## 2. 설치 및 실행 (Windows)

### 2.1 필수 도구

| 도구 | 버전 | 설치 |
| --- | --- | --- |
| Rust | 1.85 이상 (`x86_64-pc-windows-gnu`) | `scripts/install-rust.ps1` (관리자 권한 불필요) |
| MinGW-w64 | `as.exe`·`dlltool.exe` 포함 | 위 스크립트가 winlibs를 함께 설치 |
| Python | 3.11 이상 | <https://www.python.org/downloads/> (설치 시 **Add python.exe to PATH** 체크) |
| Node.js | 20.11 이상 (선택) | npm 스크립트를 쓸 때만 필요. 없으면 `scripts/*.ps1` 직접 실행 |

> Microsoft Store의 `python` 별칭만 있는 경우 실제 Python을 설치해야 합니다.
> 설치 후 새 터미널에서 `cargo --version`, `python --version`으로 확인하세요.

Rust/MinGW가 없다면:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-rust.ps1
```

### 2.2 자동 설정

```powershell
cd "C:\Users\tongj\OneDrive\문서\기본 프로젝트\visa-labor-app"
npm run setup
# 또는 툴체인까지 자동 설치
npm run setup -- -InstallToolchain
```

`setup`이 수행하는 작업:

- Rust/MinGW 툴체인 확인 (`cargo check`로 컴파일 점검)
- `apps/api/.venv` 생성 + `pip install -e "apps/api[dev]"`
- `apps/api/.env` 생성

### 2.3 실행

```powershell
npm run dev        # API(8000) + 웹(3000) 동시 실행
npm run dev:api    # FastAPI만
npm run dev:web    # Rust 웹만
```

| 주소 | 설명 |
| --- | --- |
| <http://127.0.0.1:3000> | 웹 앱 (`/` → `/ko` 리다이렉트) |
| <http://127.0.0.1:8000/docs> | Swagger API 문서 |
| <http://127.0.0.1:8000/api/v1/health> | 헬스체크 (규칙 팩 버전 포함) |

웹 서버는 다음 환경 변수를 읽습니다.

| 변수 | 기본값 | 설명 |
| --- | --- | --- |
| `API_BASE_URL` | `http://127.0.0.1:8000` | FastAPI 주소 |
| `WEB_PORT` | `3000` | 웹 포트 |
| `WEB_BIND` | `127.0.0.1` | 바인드 주소 |
| `RUST_LOG` | `info` | 로그 레벨 |

### 2.4 테스트 / 품질 검사

```powershell
npm run test:api      # pytest (규칙 엔진·일정 계산·API·암호화)
npm run typecheck     # cargo check
npm run build         # cargo build --release
```

빌드 산출물은 기본적으로 `%LOCALAPPDATA%\visa-labor-app\cargo-target\release\visa-labor-web.exe`
에 생성됩니다(OneDrive 동기화 회피). `CARGO_TARGET_DIR`을 지정하면 그 경로를 사용합니다.

---

## 3. 핵심 API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/v1/rules/visas` | 체류자격 목록 + 업종별 허용/조건부/제한 개수 |
| GET | `/api/v1/rules/visas/{code}` | 업종별 판단, 조건, 출처, 규칙 버전 |
| GET | `/api/v1/rules/catalog/industries` | 업종 카탈로그 |
| POST | `/api/v1/rules/check` | 체류자격+업종+고용형태 판단 |
| POST | `/api/v1/deadlines/assess` | 연장 신청 기간 + 15일 신고 기한 계산 |
| POST | `/api/v1/consultations` | 상담 접수 (암호화 저장) |
| GET | `/api/v1/consultations` | 상담 목록 (관리자, `X-Admin-Key`) |
| GET | `/api/v1/consultations/{id}` | 상담 상세·복호화 (관리자) |
| GET | `/api/v1/meta/sources` | 공식 기관·자료 목록 |

예시:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/rules/check \
  -H "Content-Type: application/json" \
  -d '{"visaCode":"E-9","industryCode":"A01","employmentType":"full_time"}'

curl -X POST http://127.0.0.1:8000/api/v1/deadlines/assess \
  -H "Content-Type: application/json" \
  -d '{"visaExpiryDate":"2027-06-30","employmentChangeDate":"2026-12-01"}'
```

---

## 4. 규칙 데이터 운영 원칙

- 규칙 팩은 `apps/api/data/rules/visas/*.json` 한 곳에서 관리합니다.
- 각 팩은 `packVersion`, `effectiveFrom`, `lastVerifiedAt`, `reviewDueAt`을 가집니다.
- 모든 API 응답에는 `dataVersion`(규칙 버전·최종 확인일·면책 문구)이 포함되어 화면에 표시됩니다.
- 고시 개정 시 **JSON만 수정**하고 버전·확인일을 갱신하면 서버 재시작으로 반영됩니다.
- `defaultStatus` + 예외 규칙 구조라 업종 20개 전체를 나열하지 않아도 됩니다.

> ⚠️ **현재 규칙 데이터는 개발용 예시입니다.** 실제 서비스 전에는 반드시
> 하이코리아·1345·1350·국가법령정보센터의 최신 고시를 확인하고 법무/노무 검수를 거쳐야 합니다.

---

## 5. 보안·개인정보

- 상담 본문과 연락처는 **AES-256-GCM**으로 암호화해 SQLite에 저장합니다 (`app/core/crypto.py`).
- 관리자 조회는 `X-Admin-Key` 헤더가 필요합니다 (`APP_ADMIN_API_KEY`).
- CORS는 `APP_CORS_ORIGINS`에 등록된 오리진만 허용합니다.
- 운영(`APP_ENVIRONMENT=production`)에서는 기본 암호화 키/관리자 키 사용 시 **기동을 거부**합니다.
- 수집 항목은 상담 내용·연락처(선택)로 최소화했고, 동의 없이는 접수되지 않습니다.

운영 전 추가 권장 사항은 `docs/compliance.md`를 참고하세요.

---

## 6. 다국어 전략

- 라우팅 로케일: `ko, en, zh, vi, th, tl, id, uz, km, ne` (`/ko/visa`, `/en/check` …)
- `ko`/`en` 메시지는 전체 키를 제공하고, 나머지 언어는 **핵심 UI만 번역 + 영어 폴백**으로 시작합니다.
- 백엔드 안내 문구·규칙 설명은 `{ ko, en }` 구조이며, 화면은 로케일 → 영어 → 한국어 순으로 폴백합니다.
- 번역 검수 후 `apps/web/messages/*.json`을 수정하면 다음 빌드에 반영됩니다(바이너리 임베드).

---

## 7. 다음 단계(로드맵)

| 우선순위 | 항목 | 참고 |
| --- | --- | --- |
| P1 | 푸시/로컬 알림 (연장 D-120, 신고 D-15) | `APScheduler`/`Celery`, 모바일 앱 연동 |
| P1 | 상담 관리자 콘솔 + 답변 상태 관리 | `apps/web`에 관리자 라우트, 관리자 인증 |
| P2 | RAG 기반 상담 도우미 (출처 표기 필수) | `langchain`/`llama-index`, `pgvector` |
| P2 | PostgreSQL + Redis 전환 | `docker-compose --profile infra up -d` |
| P3 | 모바일 앱 (Expo) 연동 | 동일 API 재사용 |

`docker-compose.yml`은 PostgreSQL/Redis를 선택적으로 띄울 수 있게 준비되어 있습니다.
(`APP_DATABASE_URL`만 PostgreSQL로 바꾸면 코드 변경 없이 전환 가능)

---

## 8. 법적 고지

이 저장소의 결과물은 **정보 제공·절차 안내·사전 점검** 도구입니다.
출입국 허가 여부, 노동사건의 법적 판단은 관할 출입국·외국인관서, 고용노동부,
노동위원회, 법원 등의 권한이며, 앱은 이를 대신하지 않습니다.
