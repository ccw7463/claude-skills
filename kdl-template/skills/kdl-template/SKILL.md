---
name: kdl-template
description: >-
  KDL(Korea Deep Learning) 명세서 디자인으로 고객 전달용 문서 PDF를 만든다 — 남색 그라데이션 표지,
  장 머리말(eyebrow), 파란 표 머리, 짙은 코드 블록, 나눔스퀘어 A4. "운영 사용설명서 만들어줘",
  "API 가이드 PDF로 뽑아줘", "KDL 양식으로 문서 만들어줘", "명세서 디자인으로 PDF" 같은 요청이나
  이 양식으로 만든 기존 원고(::: chapter, {.eyebrow})를 고치고 다시 빌드할 때 사용.
  원고는 Markdown + front matter, 빌드는 pandoc → headless Chromium(Docker). PDF와 함께 명령 상자마다
  [복사] 버튼을 단 HTML판(선택: commands.txt)을 만들어 설치·운영 가이드의 명령 복사 깨짐을 막는다.
---

# KDL 명세서 문서 템플릿

이 스킬 폴더의 `template/`에 템플릿 묶음이 있다(스킬을 불러올 때 알려주는 base directory 기준).
**`template/README.md`가 정본이다** — front matter 키, 클래스 목록, 디자인 메모는 거기를 읽는다.

| 파일 | 역할 |
|---|---|
| `template/template.md` | 새 원고의 출발점(표지 front matter, 변경 이력, 문서 안내·목차, 장 예시) |
| `template/build.sh` | `sh build.sh <원고.md> [출력.pdf]` — 원고 옆에 PDF와 HTML판(`.html`) |
| `template/manual.css`, `template/manual.html5` | 디자인·표지 템플릿. build.sh가 같은 폴더에서 읽는다 |
| `template/codeblocks.py`, `template/screen.html` | build.sh가 쓴다. 명령 줄 검사·HTML판 [복사] 버튼·commands.txt |
| `template/check_html.mjs` | HTML판 버튼 검사(헤드리스 Chromium) |

## 원칙

- **템플릿 폴더의 파일은 고치지 않는다.** 플러그인 캐시라 업데이트 때 덮어써지고, 다른 문서에도 영향을 준다.
  원고(`template.md` 사본)만 대상 프로젝트에 두고 고친다. 디자인 자체를 바꾸자는 요청이면 사용자에게
  claude-skills 저장소에서 고칠지 먼저 묻는다.
- 문서별 값은 front matter로만 넣는다(title·cover-title·subtitle·customer·version·issued). CSS나 표지
  HTML을 원고에 복사해 넣지 않는다.
- 고객 문서에는 현재 기준 내용만 쓴다. 내부 메모는 `<!-- -->` 주석에 둔다(PDF에 안 나온다).

## 절차

1. **사전 확인**: `pandoc --version`, `docker images | grep playwright`(없으면 첫 빌드 때 받는다),
   `fc-list | grep -i nanum`(NanumSquare·NanumGothicCoding). 글꼴이 없으면 사용자에게 알리고 진행 여부를 묻는다.
2. **원고 위치·파일명 확인**: 대상 프로젝트의 어디에 둘지 사용자에게 묻거나 프로젝트 관례(docs/ 등)를 따른다.
   `template/template.md`를 그 위치로 복사한다. 이미 원고가 있으면 그것을 고친다.
3. **front matter 채우기**: title(필수, 꼬리말·PDF 제목), cover-title, subtitle, customer, version, issued.
   `title`·`footer`에 큰따옴표(`"`)를 쓰지 않는다(꼬리말 CSS 문자열이 깨진다).
4. **본문 작성**: 변경 이력·문서 정보·문의처·목차 HTML 블록을 문서에 맞게 고치고, 장은 아래 형식으로 쓴다.
   목차 행(`<ol class="toc">`)은 실제 장과 번호·제목을 맞춘다. 템플릿의 예시 장·예시 문구는 남기지 않는다.

   ```markdown
   ::: chapter
   [01 · SYSTEM OVERVIEW]{.eyebrow}

   # 시스템 구성 {.chapter-title}

   ### 절
   :::
   ```

   표가 쪽 사이에서 잘리면 `::: keep`, 첫 열 줄바꿈은 `::: nowrap1`, 필드·형식·필수 열은 `::: nowrap3`,
   한 쪽보다 긴 코드는 `::: split`, 안내는 `::: note`, 주의는 `::: {.note .note-warm}`.

   **명령이 들어가는 문서**(설치·운영 가이드)는 README 「명령 상자와 출력 상자」 규칙을 따른다.
   - 명령 상자(```` ```text ````)에는 `$` 없이 명령만. 결과는 바로 아래 `출력 예` 문단 + 출력 상자.
     바로 앞 문단이 `출력 예`인 코드 블록만 출력 상자로 본다(버튼·검사·commands.txt에서 빠짐).
   - 명령+출력 쌍은 `::: keep`으로 묶는다. 출력이 한 쪽 가까이 길면 묶지 않는다.
   - 한 줄이 88칸(한글 2칸)을 넘으면 줄 끝 `\`로 나눈다. PDF 코드 상자에서 접힌 줄은 복사하면 끊긴다.
   - 문서 안내 쪽에 `명령 상자 읽는 법` note를 둔다(`template.md` 그대로). 전달물에 HTML판(·commands.txt)을 넣는다.
5. **빌드**: `sh <base>/template/build.sh <원고.md> [출력.pdf]`. 출력 폴더는 Docker 데몬이 볼 수 있는 경로여야
   한다(셸 전용 `/tmp` 금지). PDF 옆에 같은 이름의 HTML판이 함께 생긴다(`NO_HTML=1`로 끔). 명령 모음이 필요하면
   `COMMANDS=1`(PDF 옆 `commands.txt`) 또는 `COMMANDS=<경로>`. 인쇄용 중간 HTML은 `KEEP_HTML=1`(`.print.html`).
   빌드 출력의 `경고: <원고>:<줄>: 명령 줄 …칸` 은 그 줄을 `\`로 나눠 고친다. `<pre> 안 <span>` 오류는 빌드 실패다.
6. **검증(완료 판정 전에 반드시)**:
   - `pdfinfo`로 Title(`<title> v<version>`)·쪽수, `pdffonts`로 `NanumSquareR`·`NanumSquareB`·`NanumGothicCoding` 확인
     (`DejaVuSansMono` 등 대체 글꼴이 보이면 코드에 나눔고딕코딩에 없는 글자가 있다).
   - `pdftoppm -r 50 -png`로 렌더링해 **눈으로 본다**: 표지 문구, 장마다 새 쪽, 2쪽부터 꼬리말, 표가 쪽 사이에서
     어색하게 잘리지 않는지, 코드 블록이 넘치지 않는지, 빈 쪽이 없는지. 문제가 있으면 keep/split/nowrap으로 고치고
     다시 빌드한다.
   - 명령 상자가 있으면: `pdftotext -layout <PDF> -`로 명령 줄이 원고와 같은 줄로 나오는지(접힌 줄 없음) 보고,
     HTML판을 `check_html.mjs`로 검사한다(README 「검증」의 docker 명령). `"pass": true`, 버튼 수 = 출력 상자가 아닌 코드 블록 수여야
     한다(`commands: N개`는 json·yaml 예시 블록을 빼고 세므로 그만큼 적을 수 있다).
7. **보고**: PDF·HTML판(·commands.txt) 경로와 확인한 내용을 알리고, 가능하면 PDF를 사용자에게 보여 준다.
