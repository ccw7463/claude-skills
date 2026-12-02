# claude-skills

여러 프로젝트·환경에서 재사용하는 개인 [Claude Code](https://code.claude.com) 스킬 모음입니다.
한 곳에서 관리하고, 필요한 곳에서 불러다 씁니다.

## 스킬 목록

| 스킬 | 하는 일 |
|---|---|
| `docs-to-notion` | 로컬 `docs/`의 마크다운을 지정한 Notion 위치에 날짜별 페이지 → 문서별 하위 페이지로 정리해서 올려줍니다 |
| `docs-to-jira` | 같은 마크다운을 요약해 Jira 티켓을 만들고 Tempo 워크로그 기록 + 완료 처리까지 해줍니다 |
| `slide-deck` | 가로형 발표 자료를 고정 템플릿(남색 표지·목차·본문)과 TikZ 그림 스타일로 만들어 PPTX와 PDF를 함께 빌드합니다. PPTX의 그림은 편집 가능한 도형과 텍스트로 들어갑니다. 페이퍼로지 글꼴 동봉, Python 3.9+만 있으면 macOS·Windows·Linux에서 동작 |
| `kdl-template` | KDL 명세서 디자인(남색 표지·장 머리말·파란 표·짙은 코드 블록)으로 Markdown 원고를 A4 PDF로 만들어 줍니다. 명령 상자마다 [복사] 버튼을 단 HTML판도 함께 만듭니다. pandoc·Docker·python3·나눔 글꼴 필요 |

> 둘은 역할이 갈립니다. **노션 = 원문 보관**, **Jira = 요약 티켓 + 공수**. 같은 `docs/`를 두 스킬에
> 차례로 돌리면 됩니다.

## 설치

Claude Code에서 아래를 실행하면 끝입니다.

```
/plugin marketplace add ccw7463/claude-skills
/plugin install docs-to-notion@claude-skills
/plugin install docs-to-jira@claude-skills
/plugin install kdl-template@claude-skills
/plugin install slide-deck@claude-skills
```

이제 `/docs-to-notion`, `/docs-to-jira`, `/kdl-template`, `/slide-deck` 로 스킬을 쓸 수 있습니다.

> 새 환경(컨테이너 등)에서는 위 설치를 한 번씩 다시 해주면 됩니다.

## 프로젝트에서 자동으로 켜지게 하기 (선택)

매번 설치하기 번거롭다면, 프로젝트의 `.claude/settings.json`에 아래를 넣어 두세요.
그 프로젝트를 열 때마다 자동으로 활성화됩니다.

```json
{
  "extraKnownMarketplaces": {
    "claude-skills": {
      "source": { "source": "github", "repo": "ccw7463/claude-skills" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "docs-to-notion@claude-skills": true,
    "docs-to-jira@claude-skills": true,
    "kdl-template@claude-skills": true,
    "slide-deck@claude-skills": true
  }
}
```

`"autoUpdate": true` 를 넣어 두면 세션을 다시 시작할 때마다 최신 버전을 자동으로 받아옵니다.
현재 세션에 바로 반영하려면 `/reload-plugins`, 아니면 세션을 다시 시작하세요.

## 최신 버전으로 업데이트

이미 설치한 뒤 새 버전이 올라왔다면 (자동 업데이트를 안 켠 경우):

```
/plugin marketplace update claude-skills
```

그다음 세션을 다시 시작하면 최신 버전이 적용됩니다. (`/reload-plugins` 는 로컬 캐시만
다시 읽으므로, 새 버전을 받으려면 위 `marketplace update` 를 먼저 실행해야 합니다.)

## 구조

```
claude-skills/
├── .claude-plugin/marketplace.json          # 스킬 카탈로그
├── docs-to-notion/
│   ├── .claude-plugin/plugin.json           # 플러그인 정보
│   └── skills/docs-to-notion/SKILL.md       # 스킬 본문
└── docs-to-jira/
    ├── .claude-plugin/plugin.json
    └── skills/docs-to-jira/SKILL.md
└── kdl-template/
    ├── .claude-plugin/plugin.json
    └── skills/kdl-template/
        ├── SKILL.md
        └── template/                        # 원고 견본·CSS·pandoc 템플릿·build.sh·HTML판 도구·README
└── slide-deck/
    ├── .claude-plugin/plugin.json
    └── skills/slide-deck/
        ├── SKILL.md
        ├── scripts/                         # build.py(빌드)·레이아웃·PDF/PPTX 렌더러·폰트 설치
        ├── assets/                          # 템플릿 PPTX·배경 PDF·페이퍼로지·그림 스타일(deckfig.tex)
        ├── references/figure-style.md       # 그림 스타일 규칙
        ├── examples/sample/                 # 예시 원고와 그림
        └── tools/prepare_template.py        # 디자인 템플릿을 바꿀 때만
```

## 스킬을 고쳤다면

`SKILL.md`를 수정한 뒤 커밋·푸시하면, 다른 환경에서도 반영됩니다.

```
git add -A && git commit -m "update docs-to-notion" && git push
```
