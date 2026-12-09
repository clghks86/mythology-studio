# Mythology Studio

AI 기반 그리스·로마 신화 모션 코믹(Motion Comic) 제작 자동화 프로젝트입니다.

## 제품 방향

| 항목 | 결정 |
|---|---|
| 영상 형식 | Comic — AI 삽화 기반 모션 코믹 |
| 자동화 정책 | Approval — 단계별 자동 제작 후 사람 승인 |
| 비용 정책 | Balanced — 품질과 비용의 균형 |
| 목표 길이 | 약 10분 (8~12분) |
| 출력 | 1920×1080, 16:9 MP4 |
| 장면 수 | 에피소드당 약 40~60장면 |
| 1차 콘텐츠 | 그리스·로마 신화 |
| 주요 시청자 | 초등학생부터 성인까지 |
| 실행 환경 | Mac mini 로컬 렌더링 + 외부 AI API |
| 핵심 기술 | Python 3.12+, FFmpeg, SQLite |

## 제작 원칙

- 어린이도 이해할 수 있는 쉬운 문장과 명확한 사건 전개를 사용합니다.
- 신화 원전에서 확인되는 내용과 영상적 각색을 구분합니다.
- 잔혹하거나 성인에게만 적합한 표현은 대상 연령에 맞게 순화합니다.
- 대본 승인 전에는 이미지 생성 단계로 넘어가지 않습니다.
- 이미지/에셋 승인 전에는 최종 렌더링하지 않습니다.
- 최종 영상 승인 전에는 외부 게시를 수행하지 않습니다.
- API 공급자는 Adapter로 분리해 교체 가능하게 설계합니다.
- 이미지·음성·영상 등 대용량 산출물은 Git에 커밋하지 않습니다.

## 빠른 시작

MVP 1단계에서는 유료 API 없이 로컬 샘플 이미지와 음성 파일로 렌더링 파이프라인을 검증합니다.

예정 환경:
- Python 3.12+
- uv
- FFmpeg
- pytest

## macOS 설치 및 실행

macOS에서 Python 3.12 이상과 [uv](https://docs.astral.sh/uv/)를 설치한 뒤 프로젝트 루트에서 실행합니다.

```bash
uv sync --dev
uv run mythology-studio --help
uv run mythology-studio check
uv run pytest
```

`check` 명령은 FFmpeg와 FFprobe를 각각 확인합니다. 없는 도구는 `NOT FOUND`와 Homebrew 설치 명령을 함께 출력하며, 둘 다 설치되어야 성공 코드(0)를 반환합니다.
설정은 `.env`에서 읽으며, 시작할 때 `.env.example`을 복사해 사용할 수 있습니다.

```bash
cp .env.example .env
brew install ffmpeg
```

## 문서

- [제품 요구사항(PRD)](docs/PRD.md)
- [시스템 아키텍처](docs/ARCHITECTURE.md)
- [Codex 작업 규칙](docs/CODEX_GUIDE.md)
- [개발 로드맵](docs/ROADMAP.md)
- [콘텐츠/저작권 가이드](docs/CONTENT_POLICY.md)

## 프로젝트 상태

현재는 설계 및 MVP 렌더링 엔진 착수 단계입니다. 첫 번째 목표는 AI API 연동이 아니라, 로컬 미디어만으로 1080p 영상 한 편을 안정적으로 합성하는 것입니다.

에피소드 산출물은 설정된 `EPISODES_DIR`(기본값 `episodes/`) 아래에 저장됩니다. 표준 하위 폴더와 `manifest.json`은 자동 생성되며, 미디어 파일과 manifest는 `.gitignore`로 Git에 포함되지 않습니다.
