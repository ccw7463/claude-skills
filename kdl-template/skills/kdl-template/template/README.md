# KDL 명세서 문서 템플릿

KDL 명세서 PDF 디자인(남색 그라데이션 표지와 대칭 원, 장 머리말 eyebrow, 파란 표 머리, 짙은 코드 블록,
나눔스퀘어)을 여러 프로젝트 문서에 쓰기 위한 공용 템플릿이다.
원고(Markdown)와 front matter만 바꾸고 `build.sh`를 한 번 실행하면 같은 디자인의 A4 PDF와, 명령 상자마다
[복사] 버튼을 단 HTML판이 함께 나온다.

| 파일 | 역할 |
|---|---|
| `template.md` | 새 원고의 출발점. front matter, 변경 이력·문서 안내(목차) 쪽, 장 2개, 클래스 사용 예 |
| `manual.html5` | pandoc HTML 템플릿. front matter로 표지·PDF 제목·꼬리말을 만든다 |
| `manual.css` | 디자인 전부(색 변수, A4·꼬리말, 표지, 장 머리말, 표, 코드, 안내 상자, 구성도) |
| `build.sh` | 원고 → pandoc HTML → Playwright 컨테이너 Chromium 인쇄 → PDF, 그리고 HTML판 |
| `codeblocks.py` | build.sh가 부른다. 명령 줄 길이 경고, 구문 강조 잔여 검사, HTML판 만들기, commands.txt 뽑기 |
| `screen.html` | HTML판에 넣는 조각: [복사] 버튼 스크립트, 화면용 A4 폭 배치, 인쇄 때 버튼 숨김 |
| `check_html.mjs` | HTML판 검사(헤드리스 Chromium): 버튼 수, 클릭 후 클립보드, 대체 복사, 인쇄 때 숨김 |

## 빠른 시작

```bash
cp <템플릿 폴더>/template.md /path/to/project/docs/내_설명서_v1.0.0.md
```

```bash
sh <템플릿 폴더>/build.sh /path/to/project/docs/내_설명서_v1.0.0.md
```

출력은 원고 옆 `<원고 이름>.pdf`와 `<원고 이름>.html`(HTML판)이다. 두 번째 인자로 PDF 경로를 주면 HTML판도 그 옆에
같은 이름으로 생긴다. 템플릿 폴더 밖 어디서 실행해도 된다.

| 환경변수 | 효과 |
|---|---|
| `NO_HTML=1` | HTML판을 만들지 않는다 |
| `COMMANDS=1` / `COMMANDS=<경로>` | 명령 상자만 모은 `commands.txt`를 PDF 옆(또는 그 경로)에 만든다 |
| `CMD_MAX_COLS=88` | 명령 줄 길이 경고 기준(칸. 한글 등 전각 글자는 2칸) |
| `KEEP_HTML=1` | 인쇄용 중간 HTML을 `<출력>.print.html`로 남긴다(디자인 조정용) |
| `PLAYWRIGHT_IMAGE` | Chromium 이미지 변경 |

## 필요 도구

| 도구 | 용도 | 확인 |
|---|---|---|
| pandoc | Markdown → HTML. 2.9.2에서 확인 | `pandoc --version` |
| python3 | `codeblocks.py`(표준 라이브러리만). 3.8 이상 | `python3 --version` |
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
- 코드 블록은 단색이다. build.sh가 pandoc 구문 강조를 끈다(`--no-highlight`, 아래 「명령 상자와 출력 상자」).
- 표 열 너비는 build.sh가 pandoc의 고정 너비를 지워 브라우저가 내용에 맞게 정한다.

## 명령 상자와 출력 상자

PDF에서 명령을 복사하면 뷰어가 줄바꿈을 제각각 넣어 명령이 깨진다. 실제로 겪은 두 원인과 대응은 아래다.

- **긴 줄의 자동 줄바꿈**: 코드 상자 폭을 넘는 줄은 화면에서 접히고, 복사하면 접힌 자리에 줄바꿈이 들어간다.
  실측(7.9pt NanumGothicCoding)으로 반각 124자·한글 60자에서 접히고, 글꼴이 DejaVu Sans Mono로 대체되면 약 97자다.
  build.sh는 명령 상자 줄이 88칸(`CMD_MAX_COLS`)을 넘으면 원고 줄 번호와 함께 경고한다. 줄 끝 `\`로 나눠 쓴다.
- **구문 강조 조각**: ```` ```bash ```` 블록은 pandoc이 단어마다 `<span>`을 만들고, 일부 PDF 뷰어는 복사할 때 조각마다
  줄바꿈을 넣었다. build.sh는 `--no-highlight`로 강조를 끄고, `<pre>` 안에 `<span>`이 남으면 빌드를 실패시킨다.

그래서 PDF와 함께 HTML판(명령 상자마다 [복사] 버튼)을 전달하고, 필요하면 `COMMANDS=1`로 `commands.txt`도 붙인다.
원고는 아래 규칙으로 쓴다.

````markdown
::: keep
```text
docker compose up -d
docker compose ps
```

출력 예

```text
NAME           STATUS
sample-api     Up 10 seconds
```
:::
````

- 명령 상자에는 프롬프트(`$`) 없이 명령만 쓴다. 한 상자에 여러 명령을 써도 되고, 설명은 `#` 셸 주석으로 단다.
- 결과를 보여 줄 때는 바로 아래에 `출력 예` 문단과 출력 상자를 둔다. **바로 앞 문단이 `출력 예`인 코드 블록이 출력
  상자다.** 출력 상자에는 [복사] 버튼이 없고 줄 길이 검사·commands.txt에서도 빠진다. 나머지 코드 블록은 모두 명령 상자다.
- 명령과 출력 쌍은 `::: keep`으로 묶어 쪽 사이에서 나뉘지 않게 한다. 출력이 한 쪽 가까이 길면 묶지 않는다
  (묶음 전체가 다음 쪽으로 밀려 큰 빈칸이 생긴다). 한 쪽보다 긴 출력은 `::: split`.
- 긴 명령은 줄 끝 `\`로 나눈다. 코드 상자에서 접히는 줄은 복사하면 끊긴다.
- 언어는 ```` ```text ````를 기본으로 쓴다(강조는 어차피 꺼진다). commands.txt에는 `text`·`bash`·`sh`·`shell`·`console`·
  언어 없음 블록만 들어간다(`json`·`yaml` 같은 예시 파일은 빠진다). HTML판 버튼은 언어와 상관없이 출력 상자만 뺀다.
- 문서 안내 쪽에 `<div class="note"><strong>명령 상자 읽는 법</strong>…</div>`를 둔다(`template.md` 참고). HTML판은 이
  안내에 "[복사] 버튼으로 복사할 수 있다"는 문장을 자동으로 덧붙인다.
- `commands.txt`는 장(`# 제목 {.chapter-title}`)·절(`###`·`####`) 제목을 `# === 장 ===`, `# --- 절 ---` 셸 주석 머리말로
  달아 원고 순서대로 명령 상자만 모은다. 원고가 정본이므로 손으로 고치지 않고 다시 뽑는다.

HTML판은 인쇄용 HTML에 `screen.html`을 넣은 한 파일이다. 외부 자원이 없어 폐쇄망에서 파일로 열어도 동작하고,
클립보드 API가 없거나 막힌 브라우저는 `textarea`+`execCommand('copy')`로 복사한다. 화면에서는 A4 폭(210mm)으로 가운데
두고, 인쇄하면 버튼이 숨는다.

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

## 검증

- PDF: `pdfinfo`(Title·쪽수), `pdffonts`(`NanumSquareR`·`NanumSquareB`·`NanumGothicCoding`만. `DejaVuSansMono` 등이
  보이면 코드에 나눔고딕코딩에 없는 글자(✔ 등)가 있다), `pdftoppm -r 50 -png`로 렌더링해 눈으로 본다.
- 복사 결과: `pdftotext -layout <PDF> -`에서 명령 상자 줄이 원고와 같은 줄로 나오는지(접힌 줄이 없는지) 본다.
- HTML판: 빌드와 같은 이미지로 `check_html.mjs`를 돌린다. `"pass": true`이고 버튼 수가 출력 상자가 아닌 코드 블록 수와
  같으면 정상이다(commands.txt는 json·yaml 예시 블록을 빼므로 그만큼 적을 수 있다).

```bash
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v <HTML 폴더>:/work -v <템플릿 폴더>:/tpl:ro mcr.microsoft.com/playwright:v1.61.1-noble \
  node /tpl/check_html.mjs /work/<문서>.html
```

## 검증 기록

2026-10-23, 명령 상자 기능 추가(v1.1.0): 기존 `template.md`를 새 build.sh로 빌드한 PDF가 이전 빌드와 1–4쪽(표지·변경 이력·
문서 안내·장) 픽셀 차이 없음, 5–6쪽은 코드 상자 높이만 1px 안팎 차이(구문 강조 `<span>`의 줄 높이가 사라짐). 구문 강조가
없던 26쪽 설치 가이드(```` ```text ````)는 전 쪽 픽셀 차이 없음, HTML판 버튼 37개 클릭·대체 복사·인쇄 숨김 확인,
commands.txt는 프로젝트 쪽 추출 스크립트 결과와 본문 동일.


2026-10-20, 기존 고객 사용설명서(33쪽) 원고의 표지 HTML 블록을 front matter로 바꿔 이 템플릿으로 빌드한 PDF가
pandoc 기본 템플릿 빌드 PDF와 전 쪽 렌더링(pdftoppm 40dpi) 픽셀 차이 없음, PDF 제목·글꼴 동일.
