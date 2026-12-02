# kdl-template 스킬 추가 (v1.0.0)

> 이 기록은 2026-12-02에 git 커밋 기록만으로 소급해 정리했다. 커밋 메시지에 없는 배경과 논의는 빠져 있다.

## 배경

KDL 명세서 디자인으로 고객 전달용 문서 PDF를 만드는 템플릿을, 설치한 어느 환경에서든 같은 디자인으로 쓰려고 스킬로 옮겼다.

## 한 일 (`1062cfe`)

- 디자인: 남색 그라데이션 표지, 장 머리말, 파란 표 머리, 짙은 코드 블록, 나눔스퀘어, A4
- 원고는 Markdown과 front matter로 쓰고, `build.sh`가 pandoc과 Playwright Chromium으로 PDF를 만든다.
- 템플릿 파일(`template.md`, `manual.css`, `manual.html5`, `build.sh`, README)을 스킬 폴더의 `template/`에 넣었다.
- marketplace와 README에 등록했다.

## 확인한 것

커밋 기록에 검증 내용은 없다.
