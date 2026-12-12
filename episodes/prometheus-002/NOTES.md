# prometheus-002 — 서사극장 1화 개선판 (10분 · 34장면)

2026-12-13 제작. 기존 1화(`prometheus-001`, 4분 27초 · 16장면)를 사용자 피드백에 맞춰 다시 만든 버전이다.

## 사용자 피드백과 반영

| 피드백 | 반영 |
|---|---|
| "영상 길이와 그림이 좀 더 많이, 20초에 한 장 정도는 바뀌어야" | 34장면 · 평균 약 17초당 1장면 · 총 8~10분 |
| "그림 톤 불일치(금색 액자 vs 무채색 석관)" | 액자 없는 원화만 선별 + 전 장면 공통 색보정(따뜻한 바니시 톤 · 비네트) |
| "이미지 화질·비율이 애매" | 가로 1920px 이상 원본 우선, `lanczos` 업/다운스케일 + 약한 `unsharp`, 전 장면 2400×1350(16:9) cover crop |
| 어린이 부적합 잔혹 묘사 회피 | 독수리 장면은 결박된 모습까지만, 간·피 묘사 배제 |

## 무료 제작 원칙

- 내레이션: Edge TTS `ko-KR-InJoonNeural`, `-4%` (유료 API 0회)
- 삽화: Wikimedia Commons 퍼블릭 도메인 34점 (전부 `sources.json`에 라이선스·출처 기록)
- 음악: Erik Satie 《Gymnopédie No.1》 퍼블릭 도메인 음원
- 렌더: `FFmpegRenderer` (Ken Burns + 자막 burn-in + 음악 ducking)

## 파일

- `scenes.json` — 34장면 대본·이미지·모션·전환·자막 줄
- `sources.json` — 장면 이미지의 Commons 파일명·작가·라이선스, 크롭 기준(`anchor`/`inset`/`zoom`/`gamma`)
- `tools/fetch_art.py` — Commons 원본 내려받기(원본보다 크게 확대하지 않음)
- `tools/grade_images.py` — 16:9 cover crop + 색보정(2400×1350)
- `tools/build_episode.py` — TTS·자막·타임라인·렌더·설명문 생성
- `tools/make_sources.py` — 삽화 후보의 라이선스 검증 후 `sources.json` 생성

## 실행 (Mac mini)

```bash
cd ~/mythology-samples/prometheus-v2
ln -sfn ../fonts fonts && ln -sfn ../music music
~/mythology-studio/.venv/bin/python tools/fetch_art.py   --spec episodes/prometheus-002 --work .
~/mythology-studio/.venv/bin/python tools/grade_images.py --spec episodes/prometheus-002 --work .
~/mythology-studio/.venv/bin/python tools/build_episode.py --spec episodes/prometheus-002 --work .
```

생성물은 `episodes/prometheus-002/`(script · storyboard · audio · subtitles · render · metadata)에 남고, 큰 미디어는 저장소에 커밋하지 않는다.

## 결과 (2026-12-13)

- 총 길이 599.1초(9분 59초) · 34장면 · 평균 17.6초(최소 14.6 · 최대 22.1)
- 1920×1080 · 30fps · H.264/AAC · 296.9MB · 음량 정규화(loudnorm I=-16, peak -1.5dB) 적용
- 자막: 장면별 실제 오디오 길이에서 타임라인을 계산해 누적 드리프트 없음(0.3s 인/아웃 여백)
- 검증: 블랙 프레임 0구간(blackdetect), 장면 중간 프레임 34장 육안 확인, 자막 3개 지점 실측 일치
- 업로드: `https://youtu.be/yOOuk1un4RA` — 비공개(private) · 서사극장(@seosa_theater)
- 기존 1화 `nWYxlufL-cs`는 비교용으로 그대로 둔다.
