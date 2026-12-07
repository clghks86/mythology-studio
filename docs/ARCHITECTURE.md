# 시스템 아키텍처

## 1. 구성

```text
사용자
  │
  ▼
CLI (MVP) ─────────────── 향후 FastAPI/Web Dashboard
  │
  ▼
Application Services
  ├── Episode Service
  ├── Workflow Service
  └── Approval Service
  │
  ▼
Workflow State Machine
  ├── Research / Script (후속)
  ├── Storyboard (후속)
  ├── Image Provider Adapter (후속)
  ├── TTS Provider Adapter (후속)
  └── Video Pipeline
          │
          ▼
     Asset Catalog + Asset Storage (로컬)
          │
          ▼
   Python Renderer + FFmpeg
          │
          ▼
   Quality Checker
          │
          ▼
   Human Approval
          │
          ▼
    Approved MP4
```

## 2. 기술 스택

- Python 3.12+
- uv 패키지/환경 관리
- FFmpeg 및 FFprobe 미디어 처리
- Pillow 이미지 검사/전처리
- Pydantic 데이터 검증
- SQLite 영속화
- pytest 테스트
- 향후 FastAPI 대시보드
- 외부 LLM/Image/TTS API는 Provider Adapter로 추상화

초기에는 단순한 Python 상태 머신을 사용한다. LangGraph는 실제 복잡한 분기/재시도/에이전트 협업이 필요해질 때 도입한다.

## 3. 권장 소스 구조

```text
mythology-studio/
├── README.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── src/mythology_studio/
│   ├── main.py
│   ├── config.py
│   ├── domain/
│   │   ├── episode.py
│   │   ├── scene.py
│   │   ├── character.py
│   │   └── workflow.py
│   ├── application/
│   │   ├── episode_service.py
│   │   ├── workflow_service.py
│   │   └── approval_service.py
│   ├── providers/
│   │   ├── llm/
│   │   ├── image/
│   │   └── tts/
│   ├── pipeline/
│   │   ├── script_pipeline.py
│   │   ├── storyboard_pipeline.py
│   │   ├── image_pipeline.py
│   │   ├── audio_pipeline.py
│   │   └── video_pipeline.py
│   ├── rendering/
│   │   ├── ffmpeg.py
│   │   ├── motion.py
│   │   ├── subtitles.py
│   │   └── transitions.py
│   ├── infrastructure/
│   │   ├── database/
│   │   ├── storage/
│   │   └── logging/
│   └── quality/
│       ├── script_checker.py
│       ├── media_checker.py
│       └── video_checker.py
├── assets/
│   ├── characters/
│   ├── backgrounds/
│   ├── music/
│   ├── sound-effects/
│   └── fonts/
├── data/  # 기본 로컬 자산 저장소; Git ignore\n│   ├── asset-library/\n│   └── episodes/\n├── episodes/.gitkeep
├── templates/
│   ├── script.schema.json
│   ├── storyboard.schema.json
│   └── character.schema.json
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── scripts/
│   ├── setup.sh
│   └── render_demo.sh
└── docs/
```

## 4. 에피소드 산출물

```text
episodes/season-01/episode-001/
├── script/
│   ├── script.json
│   └── script.md
├── storyboard/scenes.json
├── characters/
├── images/
├── audio/
├── subtitles/
├── render/
│   ├── preview.mp4
│   └── final.mp4
├── metadata/
│   ├── sources.json
│   └── costs.json
└── manifest.json
```

에피소드 산출물은 로컬에 보관하고 Git에는 올리지 않는다. 저장 경로는 설정으로 변경 가능해야 한다.

## 5. 자산 저장 정책

모든 미디어는 [통합 자산 관리 정책](ASSET_MANAGEMENT.md)에 따라 자산 카탈로그에 등록한다. 코드/스키마/프롬프트/비민감 메타데이터는 Git으로 관리하고 대용량 바이너리는 기본적으로 설정 가능한 로컬 저장소에 둔다. 승인된 공유 바이너리의 Git LFS 사용은 용량·백업 정책 확인 후 별도 결정한다.

## 6. 데이터 모델 초안

- episodes: id, title, synopsis, status, created_at, updated_at
- characters: id, episode_id, name, visual_description, reference_asset_id
- scenes: id, episode_id, scene_number, narration, visual_prompt, duration, status
- assets: asset_id, asset_type, logical_name, version, status, storage_uri, checksum_sha256, media_metadata, provenance, license, provider, model, prompt, cost
- asset_relations: source_asset_id, derived_asset_id, relation_type
- asset_usage: asset_id, asset_version, episode_id, scene_id, usage_role
- jobs: id, episode_id, scene_id, job_type, status, attempts, error
- approvals: id, episode_id, stage, decision, note, created_at
- api_usage: id, provider, model, operation, input_units, output_units, estimated_cost, actual_cost
- sources: id, episode_id, title, url, source_type, notes

## 7. 상태 머신

```text
DRAFT
  → RESEARCHING
  → SCRIPT_REVIEW
  → SCRIPT_APPROVED
  → STORYBOARD_READY
  → ASSET_GENERATING
  → ASSET_REVIEW
  → ASSET_APPROVED
  → RENDERING
  → FINAL_REVIEW
  → APPROVED
  → PUBLISHED
```

실패 시 FAILED 상태와 오류 정보를 기록하고 복구 가능한 단계부터 재개한다. PUBLISHED는 향후 게시 연동 단계 전까지 수동 상태로만 둔다.

## 8. 렌더링 설계

- FFmpeg 호출은 subprocess 인자 배열을 사용하고 shell=True를 금지한다.
- 장면별 클립을 생성한 뒤 concat하여 메모리 사용량을 제어한다.
- 이미지에 Ken Burns 스타일의 줌/패닝을 적용한다.
- 오디오 길이에 맞춰 장면 길이를 조정하거나 무음/간격 정책을 적용한다.
- 자막은 SRT 또는 ASS를 사용하고 폰트 경로를 설정으로 관리한다.
- 최종 결과는 FFprobe로 코덱, 해상도, 프레임레이트, 길이, 오디오 스트림을 검사한다.

## 9. 보안 및 운영

- API 키는 환경변수 또는 로컬 비밀 저장소에서 읽는다.
- .env 및 미디어 산출물은 Git에서 제외한다.
- 로그에 API 키/개인정보를 기록하지 않는다.
- 공급자별 Timeout, 제한된 Retry, 오류 분류를 적용한다.
- 중복 요청 방지용 작업 키/캐시를 둔다.
