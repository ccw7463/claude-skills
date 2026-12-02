# claude-skills

개인 Claude Code 스킬을 플러그인 마켓플레이스 형태로 모아 둔 저장소다. 구조와 설치 방법은 README.md에 있다.

## 작업내역

스킬을 추가하거나 고친 날에는 `docs/worklogs/YYYY-MM-DD/<주제>.md`에 기록을 남긴다.

- 작업 주제 하나당 파일 하나. 같은 날 같은 주제를 이어서 하면 그 파일에 덧붙인다.
- 순서: 배경, 한 일, 확인한 것, 남은 일. 커밋 해시를 같이 적는다.
- 확인하지 못한 것은 "남은 일"에 그대로 적는다.
- `docs/worklogs/index.md`의 표 맨 위에 그날 줄을 추가한다.

## 스킬을 고칠 때

- 버전은 `<스킬>/.claude-plugin/plugin.json`과 `.claude-plugin/marketplace.json` 두 곳을 같이 올린다.
- 새 스킬은 README.md의 목록, 설치 명령, 구조에도 넣는다.
