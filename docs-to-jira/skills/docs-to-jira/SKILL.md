---
name: docs-to-jira
description: >-
  로컬 작업내역 markdown(예: docs/<스페이스>/<날짜>/*.md)을 읽어 Jira 티켓을 만들고 Tempo/Jira
  워크로그를 기록한 뒤 완료 처리까지 한다. "오늘 한 일 Jira/Tempo 정리해", "이번주 작업내역
  지라에 올려줘", "워크로그 기록해줘", "record my work log in Jira and Tempo" 같은 요청에 사용.
  프로젝트 매핑·이슈유형·완료 transition·티켓 단위는 워크스페이스마다 다르므로 확인 후
  메모리에 저장해 재사용한다.
---

# 작업내역 → Jira 티켓 + Tempo 워크로그

로컬 작업내역 md를 읽어 **Jira 티켓 생성 → 워크로그(Tempo 공수) 기록 → 완료 전이**까지 한
흐름으로 처리한다. 같은 md를 노션에 원문 보관하는 건 `docs-to-notion`의 몫이고, 이 스킬은
**요약해서 티켓/공수로 남기는 쪽**이다. 둘은 겹치지 않으니 필요하면 순서대로 쓴다.

## Tempo는 어떻게 채워지나 (사용자가 가장 많이 혼동하는 지점 — 먼저 이해할 것)

**Tempo API를 따로 부르지 않는다.** Tempo는 Jira 워크로그를 소스로 읽어가므로
`addWorklogToJiraIssue` 한 번이 곧 Tempo 기입이다. 별도 경로가 없는 게 아니라 **이게 그 경로다.**

여기서 날짜가 두 개로 갈리고, 이 차이를 미리 설명하지 않으면 사용자는 "Tempo에 안 들어갔다"고
본다. **미리보기 단계와 마무리 보고에서 반드시 짚어준다:**

| | 값 | 백데이트 | Tempo 타임시트 |
|---|---|---|---|
| 이슈 `created` | 티켓 만든 **실제 시각(오늘)** | **불가능** — Jira API가 생성 시각 지정을 안 받는다 | 무관 |
| 워크로그 `started` | 실제 작업한 날 (`2026-07-20T08:00:00.000+0900`) | 가능 — 이 값이 백데이트된다 | **이 값으로 칸이 채워진다** |

따라서 과거 날짜를 정리하면 **티켓 목록에는 전부 오늘 만든 걸로 뜨지만** Tempo에는 작업한 날에
꽂힌다. 사용자가 Tempo에서 **이번 주를 보고 있으면 과거 주 분량은 안 보인다** — 어느 주를
봐야 하는지 알려주는 것까지가 이 스킬의 일이다.

## 핵심 원칙 (먼저 읽기)

- **외부 쓰기는 되돌리기 어렵다.** 티켓은 보통 사용자 권한으로 삭제가 안 되고, 잘못 만든
  티켓/워크로그 정리는 만드는 것보다 오래 걸린다. **반드시 전체 미리보기 표를 보이고 명시적
  확인을 받은 뒤** 첫 쓰기 콜을 한다. "정리해줘"는 확인이 아니다.
- **프로젝트별 상수는 절대 추측하지 않는다.** 이슈유형 이름, 완료 transition id는 프로젝트마다
  다르다(실제 사례: 한 프로젝트는 완료=`41`, 다른 프로젝트는 `31`). 반드시 API로 조회한 값을
  쓴다. 메모리에 저장된 값이라도 첫 티켓에서 한 번은 `getTransitionsForJiraIssue`로 검증한다.
- **멱등·재개 가능하게 한다.** 쓰기 시작 전 JQL로 **같은 범위의 기존 티켓**을 조회해 이미 있는
  건 제외한다. 실행 중에는 티켓 하나가 끝날 때마다 스크래치 파일에 `키/날짜/시간/상태`를
  append → 중간에 죽어도 남은 것만 이어서 실행한다.
- **티켓 단위로 완결한다.** 티켓 A를 create → worklog → transition까지 끝내고 B로 넘어간다.
  전체를 create 먼저 몰아치면 중간 실패 시 "워크로그 없는 빈 티켓"이 무더기로 남는다.
- **md 원문을 description에 통째로 넣지 않는다.** description은 3~6줄 요약 + 핵심 결과만.
  원문 보관은 노션/레포의 역할이고, 긴 본문은 티켓 가독성과 32000자 제한 양쪽에 걸린다.
- 워크로그 작성자는 **연결된 Atlassian 계정 본인**으로 기록된다. 남의 공수를 대신 넣을 수 없다.

## 사전 조건 · 연결 확인

- Atlassian은 **계정 커넥터(OAuth)로 연결**돼 있어 별도 토큰이 필요 없다. 툴이 안 보이면
  미연결이므로 claude.ai → Settings → Connectors에서 Atlassian 연결을 안내한다.
- Rovo 툴은 대부분 deferred다. 쓰기 전 `ToolSearch`로 **한 번에** 로드한다:
  `select:mcp__claude_ai_Atlassian_Rovo__atlassianUserInfo,mcp__claude_ai_Atlassian_Rovo__getAccessibleAtlassianResources,mcp__claude_ai_Atlassian_Rovo__getVisibleJiraProjects,mcp__claude_ai_Atlassian_Rovo__searchJiraIssuesUsingJql,mcp__claude_ai_Atlassian_Rovo__createJiraIssue,mcp__claude_ai_Atlassian_Rovo__addWorklogToJiraIssue,mcp__claude_ai_Atlassian_Rovo__getTransitionsForJiraIssue,mcp__claude_ai_Atlassian_Rovo__transitionJiraIssue`
- 시작 시 `atlassianUserInfo`로 **연결 계정(=워크로그 작성자, assignee 후보)** 을 확인하고
  accountId를 확보한다. `getAccessibleAtlassianResources`로 **cloudId**를 확정한다(사이트가
  여러 개면 사용자에게 확인).

## 1. 대상 md 스캔 · 범위 확정

- 기본 경로는 `docs/`. 흔한 구조는 `docs/<스페이스-슬러그>/<날짜>/*.md` 또는
  `docs/<스페이스-슬러그>/<작업명>/<YYYY-MM-DD>.md`. 날짜 폴더명은 `YYMMDD`/`YYYY-MM-DD`가 섞일
  수 있으니 정규화해서 다룬다.
- 파일 목록과 줄 수를 훑어 규모를 파악하고, **어느 날짜부터 어디까지** 처리할지 확정한다.
- 이미 기록된 날짜인지 2절 JQL로 대조해 사용자에게 "이 날짜는 이미 티켓이 있음 → 건너뛸지"
  물어본다.

## 2. 프로젝트 매핑 확정 (워크스페이스별)

- 먼저 **메모리**를 본다(index에 `*-worklog-*`, `docs-to-jira-*`, 프로젝트 매핑류). 있으면
  스페이스 슬러그 → Jira 프로젝트 키 매핑을 재사용하고 확인만 받는다.
- 없으면 `getVisibleJiraProjects`(`expandIssueTypes: true`)로 후보를 뽑아 `AskUserQuestion`으로
  확정한다. 폴더 최상위(스페이스)가 곧 프로젝트인 구조가 다루기 가장 쉽다.
- 확정 후 다음 실행을 위해 **메모리에 저장**한다(type: project): 슬러그↔projectKey, cloudId,
  assignee accountId, 이슈유형, 완료 transition id, summary 접두 관행.
- **기존 티켓 대조(멱등)**: 같은 범위가 이미 올라갔는지 JQL로 확인한다.
  ```
  project = <KEY> AND reporter = currentUser() AND created >= "<YYYY/MM/DD>" ORDER BY created DESC
  ```
  summary가 겹치는 건 업로드 목록에서 뺀다(summary = dedup 키).

## 3. 티켓 단위 · summary 규칙

- **단위는 사용자에게 확정받는다.** 기본 권장은 **`작업명(또는 repo)/일자` 조합마다 티켓 1건** —
  같은 작업이 여러 날이면 날짜별로 별도 티켓. md 파일 1개 = 티켓 1개는 보통 너무 잘게 쪼개진다
  (하루 15개 md → 티켓 15개). 하루치 md를 기능/repo 단위로 묶어 **하루 3~8건** 정도가 실용적.
- repo 구분이 있으면 summary에 접두를 붙인다: `(ppass-frontend) 인감대조 UI 정리`.
  프로젝트에 이미 접두 관행이 있으면 그걸 따른다(JQL로 최근 티켓 몇 개 보고 확인).
- summary는 **한 줄로 무슨 일을 했는지** — 파일명 나열 금지.
- 이슈유형은 프로젝트 메타에서 확인한 이름을 쓴다(대개 `작업`/`Task`). 스프린트 필드는
  프로젝트 관행을 따르되 모르면 비워 백로그에 둔다. parent/Epic은 **확인된 것만** 넣는다 —
  잘못된 Epic에 붙으면 남의 보드가 오염된다.

## 4. description 작성

md 본문에서 뽑아 아래 형태로 요약한다(markdown 그대로 전달, `contentFormat` 기본 markdown):

```
- 한 일: <2~4 bullet, 실제 변경/결과 중심>
- 결과: <수치·결론이 있으면 그것. 없으면 생략>
- 근거 문서: docs/<경로>.md
```

요약은 md에 있는 내용만 쓴다. 없는 성과를 만들어내지 않는다.

## 5. 시간 배분 (Tempo)

- md나 대화에 **명시된 시간이 있으면 그대로 쓴다.**
- 없으면 기본 배분: 그날 **08:00–17:00 Asia/Seoul, 점심 12:00–13:00 비움, 합계 8h**를 그날
  티켓들에 순서대로 분배한다. 겹치지 않게 연속 배치하고 점심 구간은 건너뛴다.
  (예: 4건 → 08:00·10:00·13:00·15:00에 각 2h)
- `started` 포맷은 `YYYY-MM-DDT08:00:00.000+0900`(오프셋 필수). `timeSpent`는 `2h`, `30m` 형식.
  **이 `started`가 Tempo 타임시트의 어느 칸에 꽂히는지를 결정한다** — 오늘 날짜로 새면
  과거 공수가 통째로 오늘에 몰린다. 날짜별로 값을 눈으로 대조하고 넘어간다.
- 하루 합계가 8h를 넘거나 모자라면 미리보기 단계에서 짚어준다. 반차·휴일이면 사용자에게 확인.
- 주말/공휴일 날짜가 섞여 있으면 **그대로 넣지 말고 물어본다.**

## 6. 미리보기 → 확인

쓰기 전 전체를 표로 보인다. 이게 사용자가 승인하는 정확한 페이로드다.

| 날짜 | 프로젝트 | summary | 시간 | started | 완료처리 |
|---|---|---|---|---|---|
| 2026-07-13 | AISS | (ppass-backend) 세션 만료 처리 수정 | 2h | 08:00 | 예 |

표 아래에 총 티켓 수 · 날짜별 합계 시간 · assignee · 완료 transition id를 한 줄로 요약하고,
**명시적 확인**을 받는다. 확인 전에는 단 한 건도 쓰지 않는다.

건수가 10건을 넘으면 **예상 소요 시간도 같이 알린다**(티켓당 3콜 순차 → 대략 20~25초/건).
"확인했는데 Tempo에 없다"의 상당수는 아직 실행 중인 것이다.

## 7. 실행

티켓 하나씩 완결한다.

1. `createJiraIssue` — `cloudId`, `projectKey`, `issueTypeName`, `summary`, `description`,
   `assignee_account_id`. 반환된 **키 확보**.
2. `addWorklogToJiraIssue` — `cloudId`, `issueIdOrKey`(1의 키), `timeSpent`, `started`,
   필요하면 `commentBody`.
3. 완료 처리: **첫 티켓에서** `getTransitionsForJiraIssue`로 완료/Done transition id를 확인하고,
   `transitionJiraIssue`로 전이. 이후 티켓은 같은 id를 재사용하되 실패하면 다시 조회한다.
4. 스크래치 파일에 `키 | 날짜 | 시간 | 상태` append (체크포인트).

- **동시 실행 금지.** 순차로 돈다. 병렬로 만들면 티켓 번호 순서가 뒤엉키고 부분 실패 추적이
  어려워진다. 건수가 많으면 시작할 때 "지금부터 N건 순차 실행, 약 X분"을 먼저 말하고 10건
  단위로 `n/N 완료`를 알린다 — 사용자가 실행 도중 Tempo를 열어보고 비어 있다고 할 수 있다.
- 중간에 실패하면 **거기서 멈추고** 어디까지 됐는지(마지막 성공 키) 보고한 뒤 어떻게 할지
  묻는다. 조용히 재시도해서 중복 티켓을 만들지 않는다.
- transition만 실패한 경우 티켓과 워크로그는 이미 남아 있다 — 실패 사실을 그대로 보고한다.

## 마무리 보고

- 생성된 티켓 키 목록(표) · 날짜별 합계 시간 · 건너뛴 항목(중복/주말) · 실패 항목.
- 티켓 URL은 `https://<site>.atlassian.net/browse/<KEY>`.
- 메모리에 저장할 새 사실(프로젝트 매핑, transition id, 접두 관행)이 있으면 저장한다.
- **검증**: 끝나고 JQL로 방금 만든 티켓을 `fields: ["summary","worklog","timespent","status"]`로
  다시 조회해, ① 워크로그가 전건 붙었는지 ② `started`가 의도한 과거 날짜인지 ③ 날짜별 합계가
  미리보기와 같은지를 대조해 보고한다. 여기서 어긋나면 사용자가 Tempo에서 발견하기 전에 잡힌다.
- **Tempo 확인 안내(필수)**: "Tempo 타임시트에서 **N월 N일 주 / N월 N일 주**를 보세요"처럼
  **어느 주를 열어야 하는지** 알려준다. 이슈 목록에는 전부 오늘 만든 걸로 뜬다는 점도 같이
  짚는다(위 표 참고). 이 한 줄이 "Tempo에 안 들어갔다"는 오해를 막는다.
- Tempo 전용 속성(Account/Work Attribute, 승인 주기)을 쓰는 조직이면 그 부분은 Tempo UI에서
  따로 채워야 한다고 알린다.

## 주의

- 남에게 할당된 이슈를 임의로 전이시키지 않는다. assignee가 본인이 아니면 완료 처리는 건너뛰고
  보고한다.
- "쓰지 말라"고 지정된 Epic/Parent가 메모리에 있으면 절대 그 아래에 만들지 않는다.
- 같은 md를 노션에도 올릴 거면 `docs-to-notion`을 따로 쓴다. 이 스킬은 노션을 건드리지 않는다.
