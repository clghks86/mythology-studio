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

## 음성 비교판 — SunHi 기본 톤 (2026-12-13)

사용자가 1화 음성을 `SunHi` 기본 톤으로 다시 들어 보고 싶다고 해, **대본·삽화·자막·BGM은 그대로 두고 음성만** 바꾼 판을 추가 제작했다.

- 음성: `ko-KR-SunHiNeural`, rate `+0%`, pitch `+0Hz` (Edge TTS 무료)
- 작업 디렉터리: `~/mythology-samples/prometheus-v2-sunhi` (`graded`·`fonts`·`music`은 v2에서 심볼릭 링크, `--force-tts`로 34장면 전부 재합성 → InJoon 캐시 재사용 없음)
- 결과: **8분 45초(525.3초)** · 34장면 · 장면 평균 15.5초(12.7~18.8) · 1920×1080 · H.264/AAC · 268MB
- 음량: `loudnorm` 2-pass로 I=-16.0 LUFS, TP=-1.8dB (원본 -23.1 LUFS)
- 검증: `blackdetect` 0구간, 자막 34큐, 장면 프레임 4장 육안 확인
- 업로드: `https://youtu.be/OEzhISq8wns` — **비공개(private)**, 제목 `프로메테우스, 불을 훔친 티탄 | 그리스·로마 신화 1화 · 여성 내레이션`

같은 대본을 SunHi 기본 톤이 약 12% 빠르게 읽어 InJoon(-4%) 판(9분 59초)보다 1분 14초 짧다. 두 판 모두 비공개로 두고 사용자가 비교해 고른다. `scenes.json`의 기준 음성은 아직 `InJoon`이다(채널 음성 확정 전).
