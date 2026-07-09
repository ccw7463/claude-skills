---
name: docs-to-notion
description: >-
  Upload a repo's local markdown docs into Notion as an organized page tree at a
  user-specified Notion location. Use when the user wants to archive/sync/publish
  markdown files (e.g. dated work-logs under docs/) into Notion — "노션에 정리해서
  저장", "docs를 노션에 올려줘", "put these md files in Notion", "publish docs to Notion".
  The target Notion location differs per project and is asked/remembered per project.
---

# docs → Notion 정리 업로드

로컬 `docs/`(또는 지정 폴더)의 markdown 파일들을 노션의 **정해진 위치** 아래에
날짜(폴더)별 페이지 → md당 하위 페이지 구조로 올린다. 프로젝트마다 노션 위치가
다를 수 있으므로 위치는 매번 확인하고, 프로젝트별로 기억해 재사용한다.

## 핵심 원칙 (토큰·실패율을 좌우 — 먼저 읽기)

실측상 이 작업의 낭비는 대부분 **verbatim 원문의 다중 토큰 적재**와 **무거운 동시
실행이 세션 한도를 촉발해 죽은 작업을 재실행**하는 데서 온다. 아래를 지키면 크게 준다.

- **멱등·재개 가능하게 한다.** 생성 전 각 날짜(부모) 페이지의 **기존 하위 페이지 title을
  fetch**해서 `기대목록 − 기존목록`만 올린다(title = dedup 키). 그러면 크래시·세션한도로
  중간에 죽어도 그냥 다시 돌리면 중복 없이 이어간다. 이게 가장 큰 견고성 이득.
- **원문은 아래로만 흐른다 — 위로 올리지 마라.** 파일을 `cat` 하는 그 에이전트가 그
  자리에서 create-pages까지 **완결**한다. 상위 오케스트레이터가 본문을 되받아 재적재하거나
  tool input JSON을 손으로 조립하지 말 것 — 같은 원문이 컨텍스트+툴인풋으로 2~3번
  카운트되고, 큰 JSON 손조립은 이스케이프 파싱에러로 콜을 통째 날린다.
- **동시성 상한 3~4.** 원문 적재형 heavy 에이전트를 7개씩 동시에 띄우면 짧은 시간
  토큰 버스트로 세션 한도를 앞당겨 촉발 → 에이전트가 **부분완료 상태로 죽고** 그 토큰이
  통째 낭비된다. 동시 3~4개로 제한하거나 파이프라인으로 순차 처리.
- **작은 작업은 서브에이전트 없이 메인이 직접.** 파일 몇 개·짧은 문서면 에이전트
  스핀업 오버헤드가 이득보다 크다.
- **배치는 '개수'가 아니라 '총 본문 바이트'로 끊는다.** create-pages는 100페이지/콜을
  허용하지만 긴 본문이 많으면 단일 콜이 거대·취약해진다. 누적 콘텐츠 크기로 배치를 나눠라.

## 사전 조건 · 연결 확인

- Notion은 **계정 커넥터(OAuth)로 연결**돼 있어 별도 토큰이 필요 없다. claude.ai 계정에
  한 번 Notion을 연결해두면 Claude Code 세션에도 자동으로 딸려온다.
- 시작 시 `mcp__claude_ai_Notion__notion-get-users`에 `user_id:"self"`로 연결 계정을
  확인하고, 이 계정이 목표 워크스페이스가 맞는지 사용자에게 짚어준다(로그인 이메일과
  노션 커넥터 계정이 다를 수 있음). Notion 툴이 없으면 미연결이므로 claude.ai →
  Settings → Connectors에서 Notion 연결을 안내한다.
- Notion MCP 툴은 대부분 deferred다. 쓰기 전 `ToolSearch`로 스키마를 로드한다:
  `select:mcp__claude_ai_Notion__notion-fetch,mcp__claude_ai_Notion__notion-create-pages,mcp__claude_ai_Notion__notion-get-users,mcp__claude_ai_Notion__notion-update-page`

## 1. 대상 노션 위치 확정 (프로젝트별)

- 먼저 이 프로젝트에 저장된 위치가 있는지 **메모리**를 본다(index에 `notion-docs-target`
  류). 있으면 그 부모 페이지 URL/ID를 재사용하고 확인만 받는다.
- 없으면 사용자에게 대상 노션 페이지 **URL**을 물어 `notion-fetch`로 조회하고,
  `<ancestor-path>`와 기존 하위 페이지 목록을 확인해 "여기 맞죠?"로 확정한다.
- 확정 후 다음 실행을 위해 부모 페이지 URL/ID를 **메모리에 저장**한다(type: reference).

## 2. docs 스캔 · 범위 확정 · 사전 점검

- 대상 폴더(기본 `docs/`)의 날짜 폴더와 md를 나열한다. 흔한 구조는 `docs/<YYMMDD>/*.md`.
  각 파일의 줄 수·바이트를 훑어 규모를 파악한다(배치·동시성 계획에 사용).
- **범위·중복·제목**을 `AskUserQuestion`으로 한 번에 확정한다:
  - 어느 날짜부터/어디까지.
  - 대상 노션에 **이미 같은 날짜 페이지가 있는지**(1절 fetch 결과와 대조) → 겹치면
    "건너뛰기 / 새로 추가".
  - md 하위 페이지 **제목 형식**(아래 3절 규칙 확정).
- **멱등 준비**: 이미 존재하는 날짜 페이지는 그 하위 페이지 title을 fetch해 **업로드
  목록에서 제외**한다. 재실행 시 이 단계가 자동으로 "남은 것만" 만들어 준다.
- **WAF 유발 패턴 사전 스캔**(4절): 업로드 전 파일을 grep해 문제 파일을 미리 분기.

## 3. 변환 규칙 (검증됨)

- **파이프 표는 그대로 둔다.** 표준 GitHub 파이프 표(`| a | b |`)는 create-pages가
  노션 `<table>` 블록으로 **자동 변환**한다. HTML `<table>`로 수동 변환하지 말 것.
- **제목**: 파일명에서 `.md` 제거 후 사람이 읽기 좋게 `_`·`-`를 공백으로. **단 ASCII
  코드 식별자 내부의 `_`는 유지**(예: `layout_nano`, `deep_ocr`, `max_num_seqs`는 그대로).
  경계가 애매하면 시작 시(2절) 사용자에게 규칙을 확정받는다. 프로젝트마다 관례가 다를 수
  있음(어떤 프로젝트는 `_`만 공백·`-`유지를 선호).
- **본문**: 원문 그대로(verbatim), 단 두 가지만 수정:
  1. 첫 줄이 최상위 제목 `# ...`이면 제거(그 텍스트가 페이지 제목). `##` 이하면 유지.
  2. 다른 md를 가리키는 상대 링크 `[텍스트](something.md)`는 텍스트만 남긴다(`.md`
     대상만). 백틱 코드경로·`[[위키링크]]`·`../` 경로·외부 URL은 그대로.
- **요약·재작성 금지.** 코드펜스·인용문·박스드로잉·탭 들여쓰기(중첩 불릿) 보존.
- 본문은 **line-number 없는 원문**으로 — `Read`의 번호 프리픽스가 섞이지 않도록
  `cat "<path>"`로 얻는다.
- 노션 flavored markdown 세부는 리소스 `notion://docs/enhanced-markdown-spec`
  (ReadMcpResourceTool) 참고.

## 4. WAF(Cloudflare) 차단 — 업로드 전 스캔·선제 분기

- 노션 API 앞단 **Cloudflare WAF**가 요청 본문에 특정 문자열이 있으면 요청을 **통째로
  차단**한다(HTML 차단 페이지 반환 — 노션 API 에러가 아니라 원인 파악이 어렵다).
- **알려진 트리거**: `curl -X`, `-X POST`, `-X DELETE`, docker 템플릿 `{{`,
  인라인 JSON `-d '{...}'`. (인증/셸 명령이 든 기술 문서에서 자주 발생.)
- 업로드 전 각 파일을 grep해 매칭 파일을 **처음부터 우회 경로로 계획**한다(매번 차단당한
  뒤 우회하지 말 것):
  1. 문제 라인을 placeholder(예 `[[CURL_1]]`)로 치환한 본문으로 페이지 create.
  2. 이후 `notion-update-page`로 placeholder를 **실제 문제 라인으로만** 스왑.
  3. `notion-fetch`로 최종 본문 검증.

## 5. 생성 순서

1. **날짜 페이지 먼저** 일괄 생성. parent=대상 부모 페이지, pages=날짜당 1개
   (제목 예 `260708 (수)`, 요일은 `date -d` 계산, icon `📅` 선택). 반환 **id** 확보.
   (이미 있는 날짜는 재사용 — 2절 멱등.)
2. **날짜별 하위 페이지**: 각 날짜 페이지 id를 parent로, 그 날짜의 **남은** md들을
   create-pages `pages` 배열로 생성(4절 우회 필요 파일은 별도 경로). 배치는 4절·핵심원칙
   기준으로 총 바이트로 끊는다.

## 6. 규모가 크면 서브에이전트로 (동시 3~4)

- 날짜가 많거나 파일이 길면 날짜별로 독립적이므로 **날짜당 서브에이전트 1개**
  (`general-purpose`)를 쓰되 **동시 3~4개로 제한**한다(파이프라인 권장). 짧은 날짜는
  메인이 직접 처리.
- 서브에이전트 프롬프트 필수 포함: 정확한 parent page_id, 대상 파일 목록,
  **"기존 하위 페이지 title을 먼저 fetch해 이미 있는 건 skip"(멱등)**, 3절 변환 규칙,
  4절 WAF 우회, "원문은 `cat`으로 자기가 들고 create까지 완결 — 상위로 반환 금지",
  "표는 파이프 그대로", "요약·재작성 금지", ToolSearch로 create-pages/update-page 로드.
- **체크포인트**: 날짜 완료 시 생성된 page id·title을 스크래치 파일에 append → 재개 시
  재조회 없이 상태 파악. (죽어도 2절 멱등이 다시 안전하게 이어감.)
- 완료 후 대상 부모/날짜 페이지를 `notion-fetch`로 **스팟체크**해 하위 페이지 수를 확인.

## 마무리 보고

- 날짜 페이지 수 · 총 하위 페이지 수 · 건너뛴 항목(중복/미완) · WAF 우회한 페이지를 표로.
- **복사본이지 동기화가 아님**을 알린다 — 이후 로컬 md를 고치면 노션은 수동 갱신.

## 주의

- `<page url=...>` 블록에 **기존 페이지 URL**을 넣으면 그 페이지가 이동/삭제될 수 있다.
  새 하위 페이지는 항상 create-pages로 만들고, 기존 페이지 참조는 `<mention-page>`를 쓴다.
- 실서비스/외부 게시 성격이므로 대량 생성 전 범위·위치를 사용자와 확정하고 진행한다.
