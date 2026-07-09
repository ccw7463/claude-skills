# claude-skills

ccw7463의 개인 [Claude Code](https://code.claude.com) 스킬 마켓플레이스.
여러 레포·머신에서 같은 커스텀 스킬을 재사용하기 위한 단일 소스.

## 포함된 플러그인

| 플러그인 | 설명 |
|---|---|
| `docs-to-notion` | 로컬 `docs/` 마크다운을 지정한 노션 위치에 날짜별 페이지 → md당 하위 페이지로 업로드 |

## 설치 (머신마다 1회)

```
/plugin marketplace add ccw7463/claude-skills
/plugin install docs-to-notion@claude-skills
```

## 자동 로드 (권장, 프로젝트별) — 방식 B

각 프로젝트의 `.claude/settings.json`에 아래를 추가하면, 그 레포를 여는 어느 머신에서든
세션 시작 시 마켓플레이스를 받아 플러그인을 자동 활성화한다 (첫 실행 시 네트워크 필요).

```json
{
  "extraKnownMarketplaces": {
    "claude-skills": {
      "source": { "source": "github", "repo": "ccw7463/claude-skills" }
    }
  },
  "enabledPlugins": {
    "docs-to-notion@claude-skills": true
  }
}
```

설치 후 현재 세션에서 즉시 반영하려면 `/reload-plugins`, 아니면 세션 재시작.

## 구조

```
claude-skills/
├── .claude-plugin/marketplace.json          # 마켓플레이스 카탈로그
└── docs-to-notion/
    ├── .claude-plugin/plugin.json           # 플러그인 매니페스트
    └── skills/docs-to-notion/SKILL.md       # 스킬 본문
```
