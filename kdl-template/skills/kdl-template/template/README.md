# KDL 명세서 문서 템플릿

KDL 명세서 PDF 디자인(남색 그라데이션 표지와 대칭 원, 장 머리말 eyebrow, 파란 표 머리, 짙은 코드 블록,
나눔스퀘어)을 여러 프로젝트 문서에 쓰기 위한 공용 템플릿이다.
원고(Markdown)와 front matter만 바꾸고 `build.sh`를 한 번 실행하면 같은 디자인의 A4 PDF가 나온다.

| 파일 | 역할 |
|---|---|
| `template.md` | 새 원고의 출발점. front matter, 변경 이력·문서 안내(목차) 쪽, 장 2개, 클래스 사용 예 |
| `manual.html5` | pandoc HTML 템플릿. front matter로 표지·PDF 제목·꼬리말을 만든다 |
| `manual.css` | 디자인 전부(색 변수, A4·꼬리말, 표지, 장 머리말, 표, 코드, 안내 상자, 구성도) |
| `build.sh` | 원고 → pandoc HTML → Playwright 컨테이너 Chromium 인쇄 → PDF |

## 빠른 시작

```bash
cp <템플릿 폴더>/template.md /path/to/project/docs/내_설명서_v1.0.0.md
```

```bash
sh <템플릿 폴더>/build.sh /path/to/project/docs/내_설명서_v1.0.0.md
```

출력은 원고 옆 `<원고 이름>.pdf`다. 두 번째 인자로 출력 경로를 줄 수 있다. 템플릿 폴더 밖 어디서 실행해도 된다.
`KEEP_HTML=1`을 주면 중간 HTML도 PDF 옆에 남긴다(디자인 조정용).

## 필요 도구

| 도구 | 용도 | 확인 |
|---|---|---|
| pandoc | Markdown → HTML. 2.9.2에서 확인 | `pandoc --version` |
| docker | Chromium 인쇄. 이미지 `mcr.microsoft.com/playwright:v1.61.1-noble`(`PLAYWRIGHT_IMAGE`로 변경) | `docker images` |
| 한글 글꼴 | 호스트 `/usr/share/fonts`를 컨테이너에 읽기 전용으로 넘긴다 | `fc-list \| grep -i nanum` |

글꼴은 본문 **NanumSquare**(Regular·Bold), 코드 **NanumGothicCoding**이다. 호스트에 없으면 Noto Sans CJK KR·
DejaVu Sans Mono로 대체되어 모양이 달라진다. 빌드 후 `pdffonts 결과.pdf`에 `NanumSquareR`, `NanumSquareB`,
`NanumGothicCoding`이 보이면 정상이다.

작업 폴더는 출력 폴더 아래 `.build-<pid>`에 만들고 끝나면 지운다. Docker 데몬이 그 경로를 볼 수 있어야 하므로
출력 경로를 셸 전용 `/tmp`에 두지 않는다.

## front matter

```yaml
---
title: 샘플 제품 운영 사용설명서   # 필수. PDF 제목("title vVERSION"), 꼬리말 기본값
cover-title: 샘플 제품             # 표지 큰 제목. 없으면 title
subtitle: 운영 · API 연동 · 라이선스 관리
customer: 고객사 주식회사          # 표지 "고객사 × Korea Deep Learning". 없으면 줄 생략
version: 1.0.0                     # 표지 버전 배지, 꼬리말 "· v1.0.0"
issued: 2026-10-20 (KST)           # 표지 날짜. 쓴 그대로 나온다
---
```

| 선택 키 | 기본값 | 위치 |
|---|---|---|
| `label` | `OPERATIONS MANUAL` | 표지 알약 배지 |
| `brand` | `KOREA DEEP LEARNING` | 표지 왼쪽 위 |
| `foot` | `KDL DOCUMENT AI SOLUTION` | 표지 아래 |
| `partner` | `Korea Deep Learning` | `customer` 줄 오른쪽 |
| `footer` | `title` | 2쪽부터 왼쪽 아래 꼬리말(뒤에 `· v<version>`) |
| `lang` | `ko` | `<html lang>` |

값은 pandoc이 Markdown으로 해석한다. 꼬리말은 CSS 문자열에 들어가므로 `footer`·`title`에 큰따옴표(`"`)를 쓰지 않는다.
변경 이력·문서 정보·문의처·목차는 문서마다 형식이 달라 front matter가 아니라 원고의 HTML 블록에 직접 쓴다
(`template.md` 참고).

## 원고 구조

```markdown
::: chapter
[01 · SYSTEM OVERVIEW]{.eyebrow}

# 시스템 구성 {.chapter-title}

### 절 제목
#### 소절 제목
:::
```

- 장은 `::: chapter`로 감싼다. 장마다 새 쪽에서 시작한다.
- 원고 관리 메모는 `<!-- -->` 주석에 둔다(PDF에 나오지 않음).
- pandoc 구문 강조는 꺼진 것처럼 단색으로 보인다(명세서 코드 블록 모양).
- 표 열 너비는 build.sh가 pandoc의 고정 너비를 지워 브라우저가 내용에 맞게 정한다.

## 클래스

| 클래스 | 쓰는 법 | 효과 |
|---|---|---|
| `chapter` | `::: chapter` / `<section class="chapter">` | 새 쪽에서 시작하는 장 |
| `eyebrow` | `[01 · TITLE]{.eyebrow}` | 장 제목 위 작은 파란 대문자 머리말 |
| `chapter-title` | `# 제목 {.chapter-title}` | 장 제목(22pt, 파란 밑줄) |
| `history-page` | `<section class="chapter history-page">` | 변경 이력 표의 버전·일자·작성 열 줄바꿈 금지 |
| `toc` (`n`·`t`·`d`) | `<ol class="toc"><li><span class="n">01</span><span class="t">제목</span><span class="d">설명</span></li>` | 목차 행 |
| `note` | `::: note` + 첫 줄 `**제목**` | 파란 안내 상자 |
| `note-warm` | `::: {.note .note-warm}` | 주황 주의 상자 |
| `endpoint` (`method`) | `<div class="endpoint"><span class="method">POST</span><code>/path</code></div>` | API 엔드포인트 띠 |
| `keep` | `::: keep` | 제목+표를 쪽 사이에서 나누지 않음 |
| `nowrap1` | `::: nowrap1` | 표 첫 열 줄바꿈 금지 |
| `nowrap3` | `::: nowrap3` | 표 앞 세 열(필드·형식·필수) 줄바꿈 금지 |
| `split` | `::: split` | 한 쪽보다 긴 코드 블록을 다음 쪽으로 이어 씀(기본은 나누지 않음) |
| `diagram` | `<figure class="diagram"><svg>…</svg><figcaption>` | 인라인 SVG 구성도 |
| `sq-*` | `sq-box` `sq-name` `sq-sub` `sq-life` `sq-act` `sq-msg` `sq-ret` `sq-head` `sq-head-ret` `sq-label` `sq-note` | 시퀀스 다이어그램 상자·이름·생명선·활성 막대·요청/응답 화살표·라벨·메모 |

색은 `manual.css`의 `:root` 변수(`--navy`, `--ink`, `--muted`, `--blue`, `--blue-deep`, `--line`, `--zebra`,
`--code-bg`)로 바꾼다.

## 디자인 메모

- **표지 원은 인라인 SVG다.** 표지(210×297mm)와 같은 크기의 SVG에 단색+투명도 원 두 개(반지름 45mm, 대칭)를
  그린다. `.cover::before/::after`로 그린 원은 페이지 경계를 넘는 부분이 Chromium 인쇄에서 조각나 각진 모양이 됐고,
  `radial-gradient`는 PDF 뷰어마다 색·경계가 번져 다르게 보였다.
- 표지는 `@page :first`(여백 0, 꼬리말 없음)로 꽉 채운다. 표지를 원고 첫 쪽이 아닌 곳에 두지 않는다.
- 꼬리말은 Chromium의 `@page` margin box(`@bottom-left`, `@bottom-right`)로 그린다. `--no-pdf-header-footer`로
  브라우저 기본 머리말·꼬리말은 끈다.
- `manual.html5`는 pandoc 기본 스타일 조각(`styles.html`)을 함께 넣는다. 빌드 때 설치된 pandoc에서 꺼내므로
  pandoc 기본 템플릿으로 빌드하던 기존 문서와 코드 블록 줄 간격 등이 같다.

## 검증 기록

2026-10-20, 기존 고객 사용설명서(33쪽) 원고의 표지 HTML 블록을 front matter로 바꿔 이 템플릿으로 빌드한 PDF가
pandoc 기본 템플릿 빌드 PDF와 전 쪽 렌더링(pdftoppm 40dpi) 픽셀 차이 없음, PDF 제목·글꼴 동일.
