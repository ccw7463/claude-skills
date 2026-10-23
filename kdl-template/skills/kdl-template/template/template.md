---
# 표지·PDF 제목·꼬리말은 아래 값으로 만든다(manual.html5). 필수: title. 나머지는 없으면 생략되거나 기본값.
title: 샘플 제품 운영 사용설명서        # PDF 제목, 꼬리말 기본값
cover-title: 샘플 제품                  # 표지 큰 제목(없으면 title)
subtitle: 운영 · API 연동 · 라이선스 관리
customer: 고객사 주식회사               # 표지 "고객사 × Korea Deep Learning" 줄(없으면 줄 생략)
version: 1.0.0                          # 표지 버전 배지, 꼬리말 "· v1.0.0"
issued: 2026-10-20 (KST)                # 표지 날짜(쓴 그대로 나온다)
# 선택(기본값): label OPERATIONS MANUAL, brand KOREA DEEP LEARNING, foot KDL DOCUMENT AI SOLUTION,
#              partner Korea Deep Learning, footer = title
---

<!--
원고 관리 메모(PDF에 나오지 않는다). 내부 메모는 이런 HTML 주석에 둔다.
-->

```{=html}
<section class="chapter history-page">
  <div class="eyebrow">REVISION HISTORY</div>
  <h1 class="chapter-title">변경 이력</h1>
  <table>
    <thead><tr><th>버전</th><th>일자</th><th>내용</th><th>작성</th></tr></thead>
    <tbody>
      <tr><td>1.0.0</td><td>2026-10-20</td><td>최초 작성</td><td>홍길동</td></tr>
    </tbody>
  </table>
  <h3>문서 정보</h3>
  <table>
    <tbody>
      <tr><td>문서명</td><td>샘플 제품 운영 사용설명서</td></tr>
      <tr><td>고객사</td><td>고객사 주식회사</td></tr>
      <tr><td>버전</td><td>1.0.0 (2026-10-20)</td></tr>
      <tr><td>작성</td><td>Korea Deep Learning</td></tr>
    </tbody>
  </table>
  <h3>문의처</h3>
  <table>
    <thead><tr><th>구분</th><th>담당</th><th>연락처</th></tr></thead>
    <tbody>
      <tr><td>기술 지원 · 장애 신고</td><td>담당자</td><td>support@example.com</td></tr>
    </tbody>
  </table>
</section>

<section class="chapter toc-page">
  <div class="eyebrow">DOCUMENT OVERVIEW</div>
  <h1 class="chapter-title">문서 안내</h1>
  <p>본 문서는 샘플 제품의 운영과 API 연동 방법을 설명합니다.</p>
  <div class="note"><strong>대상 독자</strong>서버 운영 담당자, 연동 개발 담당자</div>
  <h3>목차</h3>
  <ol class="toc">
    <li><span class="n">01</span><span class="t">시스템 구성</span><span class="d">구성 요소 · 포트</span></li>
    <li><span class="n">02</span><span class="t">API 연동</span><span class="d">요청 · 응답 · 오류 코드</span></li>
  </ol>
  <div class="note"><strong>명령 상자 읽는 법</strong>명령은 HTML판의 [복사] 버튼이나 <code>commands.txt</code>에서 복사합니다(PDF에서 복사하면 뷰어에 따라 줄바꿈이 섞입니다). <code>\</code>로 끝나는 줄은 다음 줄과 이어지는 한 명령이고, “출력 예”는 정상일 때의 결과입니다.</div>
  <div class="note note-warm"><strong>문서 기준</strong>경로와 포트는 기본 구성 값이며, 서버의 실제 값은 <code>.env</code>를 따릅니다.</div>
</section>
```

::: chapter
[01 · SYSTEM OVERVIEW]{.eyebrow}

# 시스템 구성 {.chapter-title}

장은 `::: chapter`로 감싸고, 첫 줄에 장 머리말(eyebrow), 다음 줄에 `{.chapter-title}` 제목을 둡니다. 장마다 새 쪽에서 시작합니다. 절은 `###`, 소절은 `####`를 씁니다.

### 구성도

```{=html}
<figure class="diagram">
<svg viewBox="0 0 800 220" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="요청 처리 순서">
<rect x="15" y="10" width="160" height="46" rx="5" class="sq-box"/><text x="95" y="31" class="sq-name">업무 시스템</text><text x="95" y="47" class="sq-sub">client</text><line x1="95" y1="56" x2="95" y2="212" class="sq-life"/>
<rect x="320" y="10" width="160" height="46" rx="5" class="sq-box"/><text x="400" y="31" class="sq-name">API 서버</text><text x="400" y="47" class="sq-sub">sample-api</text><line x1="400" y1="56" x2="400" y2="212" class="sq-life"/>
<rect x="625" y="10" width="160" height="46" rx="5" class="sq-box"/><text x="705" y="31" class="sq-name">모델 서비스</text><text x="705" y="47" class="sq-sub">sample-model</text><line x1="705" y1="56" x2="705" y2="212" class="sq-life"/>
<rect x="396" y="80" width="8" height="120" class="sq-act"/>
<line x1="99" y1="90" x2="390" y2="90" class="sq-msg"/><path d="M398 90 l-9 -4.5 v9 z" class="sq-head"/><text x="248" y="83" class="sq-label">POST /api/v1/run</text>
<line x1="404" y1="130" x2="695" y2="130" class="sq-msg"/><path d="M703 130 l-9 -4.5 v9 z" class="sq-head"/><text x="553" y="123" class="sq-label">추론 요청</text>
<line x1="701" y1="160" x2="410" y2="160" class="sq-ret"/><path d="M402 160 l9 -4.5 v9 z" class="sq-head-ret"/><text x="553" y="153" class="sq-label">결과</text>
<line x1="396" y1="190" x2="105" y2="190" class="sq-ret"/><path d="M97 190 l9 -4.5 v9 z" class="sq-head-ret"/><text x="248" y="183" class="sq-label">JSON 응답</text>
</svg>
<figcaption>요청 처리 순서. 구성도는 인라인 SVG와 sq-* 클래스로 그립니다.</figcaption>
</figure>
```

### 구성 요소

`::: nowrap1`로 감싼 표는 첫 열이 줄바꿈되지 않습니다.

::: nowrap1
| 구분 | 경로 | 역할 |
|---|---|---|
| API 서버 | `/opt/sample/app/docker-compose.yml` | 요청 접수, 결과 JSON 구성 |
| 모델 서비스 | `/opt/sample/model/docker-compose.yml` | 추론 |
| 모니터링 스택 | `/opt/sample/monitoring/docker-compose.yml` | Health Check, 메트릭 수집 |
:::

::: keep
### 포트

`::: keep`으로 감싼 제목과 표는 쪽 사이에서 나뉘지 않습니다.

| 포트 | 바인딩 | 용도 |
|---|---|---|
| 18080 | 0.0.0.0 | API |
| 9090 | 127.0.0.1 | Prometheus UI |
:::

::: note
**참고**
안내 상자는 `::: note`, 주의는 `::: {.note .note-warm}`을 씁니다. 첫 줄 굵은 글씨가 상자 제목이 됩니다.
:::

::: {.note .note-warm}
**주의**
운영 중인 컨테이너를 중지하기 전에 처리 중인 요청이 없는지 확인합니다.
:::

### 서비스 구동

명령 상자에는 `$` 없이 명령만 씁니다. 바로 아래에 `출력 예` 문단과 출력 상자를 두고, 명령과 출력을 `::: keep`으로
묶어 쪽 사이에서 나뉘지 않게 합니다. 한 줄이 길면 줄 끝 `\`로 나눕니다(PDF 코드 상자에서 자동 줄바꿈되면 복사한
명령이 끊깁니다). HTML판에서는 명령 상자에만 [복사] 버튼이 붙습니다.

::: keep
```text
cd /opt/sample/app
docker compose up -d
docker compose ps --format 'table {{.Name}}\t{{.Status}}'
```

출력 예

```text
NAME           STATUS
sample-api     Up 10 seconds
sample-model   Up 12 seconds
```
:::

::: keep
```text
curl -s -X POST http://localhost:18080/api/v1/run \
  -F file=@sample.png \
  -F target_schema='{"items": ["name", "value"]}'
```

출력 예

```text
{"status": "success", "result": {"documentTitle": "샘플 문서", "items": [...]}, "elapsed_ms": 1234}
```
:::
:::

::: chapter
[02 · API REFERENCE]{.eyebrow}

# API 연동 {.chapter-title}

### 문서 추출

```{=html}
<div class="endpoint"><span class="method">POST</span><code>/api/v1/run</code></div>
```

#### 요청 필드

`::: nowrap3`으로 감싼 표는 앞 세 열(필드·형식·필수)이 줄바꿈되지 않습니다.

::: nowrap3
| 필드 | 형식 | 필수 | 설명 |
|---|---|---|---|
| `file` | multipart file | 예 | 처리할 이미지 또는 PDF. 긴 설명은 마지막 열에서 줄바꿈됩니다. |
| `target_schema` | JSON string | 아니오 | 추출 항목 정의. 생략하면 기본 schema를 씁니다. |
:::

#### 응답 예시

`::: split`으로 감싼 코드 블록은 한 쪽보다 길면 다음 쪽으로 이어집니다(기본은 나누지 않음).

::: split
```json
{
  "status": "success",
  "result": {
    "documentTitle": "샘플 문서",
    "items": [
      { "name": "항목 1", "value": "값 1" },
      { "name": "항목 2", "value": "값 2" }
    ]
  },
  "elapsed_ms": 1234
}
```
:::

#### 오류 코드

| HTTP | 코드 | 의미 |
|---|---|---|
| 400 | `SCHEMA_INVALID` | target_schema 형식 오류 |
| 503 | `QUEUE_FULL` | 대기열 초과. 잠시 후 재시도 |
:::
