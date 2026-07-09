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

## 사전 조건 · 연결 확인

- Notion은 **계정 커넥터(OAuth)로 연결**돼 있어 별도 토큰이 필요 없다. claude.ai 계정에
  한 번 Notion을 연결해두면 Claude Code 세션에도 자동으로 딸려온다.
- 시작 시 `mcp__claude_ai_Notion__notion-get-users`에 `user_id:"self"`로 연결 계정을
  확인한다. 이 계정이 목표 워크스페이스가 맞는지 사용자에게 짚어준다(로그인 이메일과
  노션 커넥터 계정이 다를 수 있음). Notion 툴이 아예 없으면 커넥터 미연결이므로
  claude.ai → Settings → Connectors에서 Notion 연결을 안내한다.
- Notion MCP 툴은 대부분 deferred다. 쓰기 전 `ToolSearch`로 스키마를 로드한다:
  `select:mcp__claude_ai_Notion__notion-fetch,mcp__claude_ai_Notion__notion-create-pages,mcp__claude_ai_Notion__notion-get-users`

## 1. 대상 노션 위치 확정 (프로젝트별)

- 먼저 이 프로젝트에 저장된 위치가 있는지 **메모리**를 본다(index에 `notion-docs-target`
  류 항목). 있으면 그 부모 페이지 URL/ID를 재사용하고 사용자에게 확인만 받는다.
- 없으면 사용자에게 대상 노션 페이지 **URL**을 물어본다. 받은 URL/ID를
  `notion-fetch`로 조회해 `<ancestor-path>`(예: 워크스페이스 › project › 개발)와 기존
  하위 페이지 목록을 확인하고 사용자에게 "여기 맞죠?"로 확정한다.
- 확정 후, 다음 실행을 위해 부모 페이지 URL/ID를 **메모리에 저장**한다
  (type: reference, name 예: `notion-docs-target`). 위치가 바뀌면 갱신.

## 2. docs 스캔 · 범위 확정

- 대상 폴더(기본 `docs/`)의 날짜 폴더와 md를 나열한다. 흔한 구조는
  `docs/<YYMMDD>/*.md` (날짜 폴더당 여러 md). 프로젝트 구조가 다르면 사용자에게 맞춘다.
- 각 파일의 줄 수와 파이프-표 유무를 훑어 규모를 파악:
  `for f in docs/<date>/*.md; do echo "$f $(wc -l <"$f")"; done`
- **범위와 중복을 반드시 확인**한다:
  - 어느 날짜부터/어디까지 올릴지 (예: "260619부터 전부").
  - 대상 노션 페이지에 **이미 같은 날짜 페이지가 있는지** — 1단계 fetch 결과의 기존
    하위 페이지와 대조. 겹치면 "건너뛰기 / 새로 추가" 중 무엇을 원하는지 물어본다.
  - md 하위 페이지 **제목 형식** (기본: 파일명 언더스코어→공백).
  `AskUserQuestion`으로 범위·중복·제목을 한 번에 확정하면 깔끔하다.

## 3. 변환 규칙 (검증됨)

- **파이프 표는 그대로 둔다.** 표준 GitHub 파이프 표(`| a | b |`)는 create-pages가
  노션 `<table>` 블록으로 **자동 변환**한다. HTML `<table>`로 수동 변환하지 말 것.
- **제목**: 파일명에서 `.md` 제거 후 `_`→공백. 하이픈 `-`은 유지
  (예: `추출키-응답키_분리.md` → `추출키-응답키 분리`).
- **본문**: 원문 그대로(verbatim) 넣되 두 가지만 수정:
  1. 맨 첫 줄이 최상위 제목 `# ...`이면 제거(그 텍스트는 페이지 제목이 됨). 첫 줄이
     `##` 이하면 건드리지 않는다.
  2. 다른 md를 가리키는 상대 링크 `[텍스트](something.md)`는 텍스트만 남긴다(링크 제거).
     대상이 `.md`로 끝나는 경우만. 백틱 코드경로·`[[위키링크]]`·`../` 경로·외부 URL은
     그대로 둔다.
- **요약/재작성 금지.** 코드펜스·인용문·박스드로잉·탭 들여쓰기(중첩 불릿) 보존.
- 본문은 **line-number 없는 원문**으로 넣어야 한다 — `Read`의 번호 프리픽스가 섞이지
  않도록 `cat "<path>"`로 원문을 얻는다.
- 노션 flavored markdown 세부가 필요하면 리소스
  `notion://docs/enhanced-markdown-spec`(ReadMcpResourceTool)을 참고.

## 4. 생성 순서

1. **날짜 페이지 먼저** 일괄 생성. `notion-create-pages`에 parent=대상 부모 페이지,
   pages=날짜당 1개(제목 예 `260708 (수)`, 요일은 `date -d` 계산, icon `📅` 선택).
   반환되는 각 날짜 페이지 **id**를 확보한다.
2. **날짜별 하위 페이지**: 각 날짜 페이지 id를 parent로, 그 날짜의 md들을 **한 번의
   create-pages 호출**에 `pages` 배열(파일당 1개)로 생성. (create-pages는 호출당 최대
   100 페이지, 단일 parent.)

## 5. 규모가 크면 서브에이전트로 병렬화

- 날짜가 많거나 파일이 길면(수십 개), 날짜별로 독립적이므로 **날짜당 서브에이전트 1개**
  (`general-purpose`)를 병렬로 띄워 각자 자기 폴더를 업로드하게 한다. 한 메시지에 여러
  Agent 호출을 넣어 동시 실행.
- 서브에이전트 프롬프트에 반드시 포함: 정확한 parent page_id, 대상 파일 목록(또는 폴더),
  3절 변환 규칙 전부, "원문은 `cat`으로", "표는 파이프 그대로", "한 번의 create-pages
  호출로 배치 생성", "요약/재작성 금지", ToolSearch로 create-pages 스키마 로드 지시.
- 완료 후 대상 부모/날짜 페이지를 `notion-fetch`로 **스팟체크**해 하위 페이지 수가
  기대와 맞는지 확인하고 총계를 보고한다.

## 마무리 보고

- 날짜 페이지 수 · 총 하위 페이지 수 · 건너뛴 항목(중복 등)을 표로 정리.
- 이건 **복사본**이지 동기화가 아님을 알린다 — 이후 로컬 md를 고치면 노션은 수동 갱신.

## 주의

- `<page url=...>` 블록에 **기존 페이지 URL**을 넣으면 그 페이지가 이동/삭제될 수 있다.
  새 하위 페이지는 항상 create-pages로 만들고, 기존 페이지 참조는 `<mention-page>`를 쓴다.
- 실서비스/외부 게시 성격이므로 대량 생성 전 범위·위치를 사용자와 확정하고 진행한다.
