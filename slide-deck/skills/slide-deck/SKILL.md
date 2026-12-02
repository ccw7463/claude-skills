---
name: slide-deck
description: >-
  가로형(16:9) 발표 자료를 정해진 디자인 템플릿과 그림 스타일로 만들어 PPTX와 PDF를 함께 낸다.
  "발표자료 만들어줘", "슬라이드로 정리해줘", "PPT 만들어줘", "이 내용 덱으로", "구조도 그려서 장표로"
  같은 요청이나, 이 스킬로 만든 기존 원고(deck.yaml, figures/*.tex)를 고치고 다시 빌드할 때 사용.
  원고는 YAML, 그림은 TikZ(TeX), 글꼴은 페이퍼로지. macOS·Windows·Linux 서버에서 같은 결과가 나온다.
---

# slide-deck

원고(`deck.yaml`)와 그림(`figures/*.tex`)을 쓰고 빌드하면 PDF와 PPTX가 같이 나온다.
디자인(표지·목차·본문 배치, 글자 크기, 색)은 스킬이 고정한다. 원고에는 내용만 쓴다.

| 경로(이 스킬 폴더 기준) | 역할 |
|---|---|
| `scripts/build.py` | 빌드. 첫 실행 때 전용 Python 환경과 TeX 엔진(tectonic)을 사용자 캐시에 자동 설치 |
| `references/figure-style.md` | **그림을 그리기 전에 반드시 읽는다.** 스타일 규칙과 TikZ 스타일 목록 |
| `examples/sample/` | 동작하는 예시 원고와 그림 3종(구조도·파이프라인·비교표) |
| `assets/` | 템플릿·배경·글꼴·그림 스타일. **고치지 않는다** |
| `scripts/figshapes.py` | 그림 PDF를 PowerPoint 도형·텍스트로 옮기는 변환기(빌드가 자동 호출) |
| `scripts/install_fonts.py` | PPTX를 PowerPoint로 열 기기에 페이퍼로지를 설치(빌드에는 불필요) |

사전 조건은 Python 3.9 이상뿐이다. 관리자 권한도, PowerPoint도, LibreOffice도 필요 없다.

## 원칙

- 스킬 폴더의 파일은 고치지 않는다. 플러그인 캐시라 업데이트 때 덮어써진다. 원고와 그림은 대상 프로젝트에
  두고, 디자인 자체를 바꾸자는 요청이면 claude-skills 저장소에서 고칠지 사용자에게 먼저 묻는다.
- 한 슬라이드는 주장 하나다. `heading`이 주장, `lead`가 근거 한 문장, 그림이 본체다. 글머리는 0~3개,
  각 한 줄. 글로 풀 내용이 많으면 슬라이드를 나눈다.
- 그림은 전부 같은 스타일로 그린다. 이 스킬의 핵심이므로 `references/figure-style.md`를 따른다.

## 원고 형식

```yaml
title: 사내 문서 RAG 챗봇        # 표지 제목. 한 줄. 약 10자를 넘으면 글자가 줄고 부제목도 같은 비율로 준다
subtitle: 설계 검토              # 선택
output: rag-design               # 선택. 출력 파일 이름(기본: yaml 파일 이름)
sections:
  - title: 시스템 구성            # 목차와 본문 큰 제목에 "1. 시스템 구성"으로 들어간다
    slides:
      - label: 전체 구조          # 좌상단 작은 글씨 + 목차 항목. 같은 label이 연속되면 목차에서 한 줄로 묶인다
        heading: 색인 · 응답 · 운영의 세 흐름으로 나눈다   # 파란 그라데이션 바. 필수, 짧게
        lead: 검색 품질은 색인에서, 응답 품질은 리랭크에서 결정된다   # 회색 상자의 파란 한 문장. 선택
        bullets:                  # 선택. **굵게** 표기 가능
          - 색인은 **오프라인 배치**로 돌린다
        figure: figures/architecture.tex   # 선택. .tex(권장, PPTX에서 편집 가능) .pdf .png .jpg
```

- 쪽 번호는 자동이다(1 표지, 2 목차, 3부터 본문). 목차도 자동으로 만든다.
- `lead`와 `bullets`를 모두 빼면 회색 상자가 사라지고 그림 영역이 커진다.
- 굵게는 `**...**`만 된다. 그 밖의 마크다운은 쓰지 않는다.

## 절차

1. **원고 위치**: 대상 프로젝트의 관례를 따르거나 사용자에게 묻는다. `<폴더>/deck.yaml`, `<폴더>/figures/`.
   처음이면 `examples/sample/`을 복사해 시작한다.
2. **구성 먼저**: 섹션과 슬라이드별 `heading`만 채운 뼈대를 사용자에게 보여 주고 합의한 뒤 살을 붙인다.
3. **그림 영역 확인**: `python <skill>/scripts/build.py deck.yaml --regions` — 슬라이드마다 그림이 쓸 수 있는
   크기(cm)를 알려 준다. 그림은 그 크기에 맞춰 1:1로 짠다(보통 25.2 × 9.1 cm).
4. **그림 작성**: `references/figure-style.md`를 읽고 `figures/<이름>.tex`를 쓴다. 한 장씩
   `python <skill>/scripts/build.py --figure figures/<이름>.tex`로 컴파일해 크기와 PNG를 확인한다.
5. **빌드**: `python <skill>/scripts/build.py deck.yaml --preview`
   → `deck.pdf`, `deck.pptx`, 그리고 `.deck-build/preview/page-NN.png`.
6. **검증(완료 판정 전에 반드시)**:
   - 빌드 출력의 `WARNING`을 모두 없앤다(긴 제목, 여러 줄 글머리, 축소된 그림 등).
   - `figure ... -> x0.92` 같은 배율을 본다. 0.8~1.15 밖이면 그림 크기를 영역에 맞게 다시 짠다.
   - preview PNG를 **전부 눈으로 본다**: 글자 넘침·겹침, 그림 속 선이 노드를 가로지르지 않는지,
     묶음 테두리의 폭이 서로 맞는지, 그림이 영역에 비해 지나치게 작지 않은지.
7. **전달**: PDF와 PPTX 경로를 알려 준다. PPTX를 열 기기에 페이퍼로지가 없으면
   `python <skill>/scripts/install_fonts.py`를 안내한다.

## 알아둘 점

- PDF는 TeX가 직접 조판하고 PPTX는 템플릿을 채워 만든다. 배치와 그림은 같다.
- PPTX에서는 글도 그림도 편집할 수 있다. `.tex` 그림은 PowerPoint 도형(사각형·둥근 사각형·타원·선·자유형)과
  페이퍼로지 텍스트 상자로 다시 그려 `deck.figure` 그룹 하나로 들어간다. 화살표는 상자에 붙어 있지 않으므로
  상자를 옮기면 화살표도 따로 옮긴다. **PowerPoint에서 고친 내용은 `.tex`에 반영되지 않고 다시 빌드하면
  사라진다.** 남겨야 할 수정은 `.tex`를 고친다.
- 그림을 이미지로 넣고 싶으면 슬라이드에 `figure_as: image`, 덱 전체는 맨 위에 `pptx_figures: image`를 쓴다.
  `.png` `.jpg` `.pdf` 그림, 회전된 글자나 이미지가 든 그림은 자동으로 이미지로 들어간다.
- 첫 빌드는 TeX 패키지를 내려받느라 1~2분 걸린다. 이후는 캐시를 쓴다. 인터넷이 막힌 서버에서는
  다른 기기의 캐시 폴더(`~/.cache/slide-deck`, Windows는 `%LOCALAPPDATA%\slide-deck`)를 옮기거나
  `SLIDE_DECK_TECTONIC`으로 tectonic 경로를 지정한다.
- `.deck-build/`는 중간 산출물이다. `.gitignore`에 넣는다.
- 디자인 템플릿을 바꿀 때만 `tools/prepare_template.py`를 쓴다(PowerPoint 필요, 파일 머리말 참고).
  디자인 원본은 `tools/template-source.pptx`다. 이 파일을 고친 뒤 도구에 넘긴다. 빌드는 이 파일을 읽지 않는다.
