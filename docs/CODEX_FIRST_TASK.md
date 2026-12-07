# 첫 번째 Codex 작업 — Issue #1

이 문서는 맥미니의 Codex에 첫 작업을 전달할 때 사용할 지시문이다.

## 실행 지시

```text
이 저장소의 AGENTS.md와 README.md, docs/PRD.md, docs/ARCHITECTURE.md, docs/CODEX_GUIDE.md를 먼저 읽어라.

GitHub Issue #1 ([M1] 프로젝트 초기 환경 구성)만 수행해라.
Issue #2 이후 작업은 시작하지 마라.

작업 전 현재 브랜치와 git status를 확인하고, main의 기존 파일을 보존해라.
feature/issue-1-project-bootstrap 브랜치를 만들고 다음을 구현해라.

- Python 3.12+ 및 uv 프로젝트 초기화
- src/mythology_studio 패키지와 CLI 진입점
- Pydantic 기반 설정 로딩
- .env.example 작성 (실제 비밀키 금지)
- FFmpeg/FFprobe 설치 여부를 확인하는 진단 명령
- pytest 기본 구성과 최소 테스트
- .gitignore에 .env, 가상환경, 캐시, episodes/ 미디어 산출물 제외
- README에 macOS 설치 및 실행 방법 기록

제약:
- 유료 API 호출 금지
- Docker 추가 금지
- 대용량 이미지/음성/영상 파일 추가 금지
- main에 직접 커밋 금지
- shell=True 사용 금지

완료 후 uv sync --dev와 pytest를 실행하고 결과를 확인해라.
이슈 완료 조건을 충족하면 이슈 번호를 참조하는 커밋을 만들고 원격 브랜치에 push한 뒤 PR을 생성해라.
PR은 병합하지 말고 사용자 검토를 기다려라.

완료 보고에는 구현 요약, 변경 파일, 실행한 명령과 테스트 결과, 미해결 사항, 다음 작업을 포함해라.
```

## 사용 방법

Codex에서 이 저장소를 열고 위 실행 지시를 그대로 전달한다. Codex가 저장소와 GitHub Issue를 읽을 수 있는지 먼저 확인하고, 접근 권한 오류가 있으면 작업을 진행하지 말고 오류를 보고하도록 한다.
