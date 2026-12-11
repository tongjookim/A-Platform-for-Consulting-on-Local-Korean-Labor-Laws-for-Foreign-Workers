# 아키텍처 개요

## 1. 구성

```
[Rust 웹 (Axum + Askama SSR)]
   ├─ 라우트: /{locale} · /visa · /visa/{code} · /check · /deadlines · /consult
   ├─ 폼: 풀페이지 POST → 서버 검증 → 같은 페이지 재렌더링 (JS 없이 동작)
   ├─ 정적 자산: style.css / app.js 를 include_str! 로 바이너리에 임베드
   └─ 메시지: messages/*.json 를 include_str! 로 임베드 + 영어 기본값 재귀 병합
            │  JSON (camelCase)
            ▼
[FastAPI]
   ├─ /rules        ─ 체류자격 규칙 조회/판단 (순수 도메인 로직)
   ├─ /deadlines    ─ 연장 신청 기간 + 신고 기한 계산
   ├─ /consultations─ 상담 접수 (AES-256-GCM 암호화 저장)
   └─ /meta         ─ 공식 자료, 헬스체크
            │
            ▼
[SQLModel + SQLite]  ← 개발 기본값, PostgreSQL로 교체 가능
[data/rules/*.json]  ← 버전 관리되는 규칙 팩 (배포 단위)
```

## 2. 레이어 규칙

- `app/domain/` 은 FastAPI/Pydantic에 의존하지 않는 **순수 파이썬**입니다. 규칙 엔진과 일정 계산을 단위 테스트로 검증합니다.
- `app/schemas/mappers.py` 에서 도메인 객체를 API 응답(camelCase)으로 변환합니다.
- 웹 쪽 API 모델(`apps/web/src/models.rs`)은 API 응답과 1:1로 맞춰져 있습니다.
- 템플릿은 `apps/web/src/views.rs`의 뷰 모델만 참조하고, 원본 API 모델을 직접 노출하지 않습니다.
- 화면 로직(폼 검증·선택 상태·표시 문자열)은 `handlers.rs`에 모읍니다.

## 3. 웹 요청 흐름

1. `/{locale}/...` 경로에서 로케일을 해석하고, 지원하지 않으면 `ko`로 폴백합니다.
2. 필요한 데이터를 FastAPI에서 조회합니다. 목록 화면은 `tokio::join!`으로 병렬 호출합니다.
3. API 오류는 화면 배너로, 404는 404 페이지로 변환합니다.
4. 폼 POST는 서버에서 검증한 뒤 결과를 포함해 같은 템플릿을 다시 렌더링합니다.
5. 제출 중복 방지는 `static/app.js`가 버튼을 잠그는 방식(점진적 향상)으로만 처리합니다.

## 4. 규칙 엔진 판단 순서

1. 체류자격 코드 정규화(대문자) 및 존재 확인
2. 업종 카탈로그 확인
3. 업종 정책: `defaultStatus` → 명시 규칙(`allowed`/`conditional`/`restricted`) 덮어쓰기
4. 고용 형태 보정: 시간제 불가, 시간제 허가 필요, 주당 시간 초과
5. 판단 결과 + 근거 + 필요 조치 + 데이터 버전 반환

`allowed` 보다 `restricted` 가 우선하며, 조건부 사유는 모두 `reasons` 에 누적됩니다.

## 5. 일정 계산 규칙

- 연장 신청 창: `체류만료일 - N개월` ~ `체류만료일` (기본 N=4)
- 상태: `too_early` → `open` → `closing_soon(30일)` → `urgent(7일)` → `expired`
- 취업정보 변경신고: `변동일 + 15일`, 상태 `open`/`urgent(3일)`/`overdue`
- 모든 기준값은 `data/rules/policy.json` 에서 조정

## 6. 확장 지점

| 요구 | 확장 방법 |
| --- | --- |
| 알림 발송 | `Reminder` 테이블 + APScheduler/Celery 잡에서 `/deadlines` 로직 재사용 |
| 규칙 승인 워크플로 | 규칙 팩에 `status: draft/published` 추가, 관리자 API로 발행 |
| 규칙 이력 | `RuleVersion` 테이블에 packVersion 스냅샷 저장 |
| 검색/RAG | 상담 가이드 문서 청킹 → pgvector/Qdrant, 답변에 출처 URL 필수 표기 |
| 감사 로그 | 관리자 조회·규칙 변경을 append-only 로그로 기록 |
| 관리자 콘솔 | `apps/web`에 `/admin` 라우트 추가 + 관리자 인증 미들웨어 |

## 7. 배포 시 체크

- `APP_ENVIRONMENT=production` + 고유 `APP_ENCRYPTION_KEY`, `APP_ADMIN_API_KEY`
- TLS 종단(리버스 프록시), HSTS, 요청 크기 제한
- DB 백업·보관 기간 정책, 암호화 키 로테이션(KMS)
- 레이트 리밋(`slowapi`/게이트웨이), 봇 차단
- 규칙 팩 `reviewDueAt` 도래 시 알림
