# Balanced Episode Production Budget and Pipeline

- Version: 1.0
- Status: Approved planning baseline
- Target: 10-minute Greek/Roman mythology motion comic

## 1. Production specification

| Item | Target |
|---|---|
| Duration | 8–12 minutes; target 10 minutes |
| Scenes | 40–60 |
| Output | MP4, H.264/AAC, 1920x1080, 16:9 |
| Visual format | Illustrated motion comic, not full-frame animation |
| New scene illustrations | Target 20–30; reuse approved assets for the rest |
| Narration | Korean, clear single-narrator baseline |
| Rendering | Local Python + FFmpeg on Mac mini |
| Workflow | Approval gates between major stages |

## 2. Budget assumptions

All figures below are planning estimates, not provider quotes or guaranteed prices. Recalculate from the selected provider's current price sheet before enabling paid generation.

Assumptions:
- USD/KRW planning rate: KRW 1,400 per USD; replace with the actual billing rate.
- 20–30 new scene images plus selective character/background/style assets.
- Approximately 30% image regeneration allowance.
- Google Cloud TTS free tier or local TTS is preferred for initial tests.
- Music and sound effects use properly licensed free or owned assets.
- Local rendering has no per-render API charge; electricity, storage, and labor are excluded.
- ChatGPT Plus subscription is a shared monthly cost, not a direct per-episode API cost. Allocate it separately by monthly completed episodes.
- ChatGPT subscription does not include OpenAI API credits.

## 3. Per-episode planning budget

| Cost item | First episode | Later episodes |
|---|---:|---:|
| Character/background/style library setup | KRW 3,000–7,000 | KRW 0–2,000 |
| Scene image generation | KRW 4,000–8,000 | KRW 4,000–8,000 |
| Regeneration reserve | KRW 2,000–4,000 | KRW 2,000–4,000 |
| Korean TTS | KRW 0–1,000 | KRW 0–1,000 |
| Licensed music/SFX | KRW 0 baseline | KRW 0 baseline |
| Local render | KRW 0 API charge | KRW 0 API charge |
| **Planning total** | **KRW 9,000–20,000** | **KRW 6,000–15,000** |

These estimates are budget targets for the balanced workflow, not a promise that a specific image model can generate 20–30 images at that exact price. Actual image API pricing depends on model, output dimensions, quality, token usage, edits, and retries. Provider pricing must be stored as configurable data and refreshed before production.

For monthly accounting, allocate the Plus subscription separately:
- Monthly Plus allocation per episode = monthly subscription charge / completed episodes in that month.
- Track API usage separately from subscription allocation.
- Never represent Plus subscription as API credit.

## 4. Cost controls

Initial per-episode policy:
- Target variable-cost budget: KRW 15,000.
- Hard stop: KRW 20,000 unless the user explicitly approves an increase.
- New scene image target: 20–30.
- Regeneration allowance: 30% baseline; maximum two automatic retries per scene.
- Warn at 70% of budget.
- Stop paid provider calls at 100% of the approved budget.
- Before each paid batch, show provider, model, quantity, estimated cost, and remaining budget.
- No automatic fallback to a more expensive model.
- Cache identical requests and prevent duplicate jobs.
- Record estimated and actual cost for every provider operation.

## 5. Balanced visual strategy

- Build canonical character profiles and approved reference assets first.
- Build a small reusable background and style-reference library.
- Generate new images for key narrative beats, emotional close-ups, and visually unique events.
- Reuse approved images with different crops, camera framing, zoom/pan, and layered parallax where suitable.
- Do not stretch or reuse an image when it materially harms continuity or story clarity.
- Record every derived crop, edit, and variation as an asset with parent asset references.
- Review character consistency before approving scene images.

## 6. End-to-end pipeline and approval gates

1. Topic and research: store source URLs, notes, and rights/provenance for reference materials.
2. Script generation: create Korean narration, dialogue, source-vs-adaptation notes, and estimated duration.
3. Script review: require user approval before storyboard/image generation.
4. Storyboard: produce 40–60 scenes with narration, characters, location, composition, motion, duration, prompts, and referenced asset IDs.
5. Storyboard review: approve scene order and asset plan.
6. Asset preparation: select approved character/background/style references; generate missing reusable assets.
7. Scene image generation: generate 20–30 key illustrations and register each result in the asset catalog.
8. Image review: technical checks, visual consistency review, approve/reject/revise; no final render before approval.
9. Narration and subtitles: generate TTS, validate pronunciation, duration, subtitle timing, and audio integrity.
10. Preview render: local FFmpeg render with motion, transitions, subtitles, narration, music, and SFX.
11. Final review: validate duration, 1080p dimensions, audio/video streams, clipping, missing scenes, and subtitle sync.
12. Final approval: only user-approved outputs may move to publishing preparation. No automatic publishing.

## 7. Episode state model

Suggested states:
PLANNED, RESEARCHING, SCRIPT_GENERATING, SCRIPT_REVIEW, SCRIPT_APPROVED, STORYBOARD_GENERATING, STORYBOARD_REVIEW, STORYBOARD_APPROVED, ASSET_PREPARATION, IMAGE_GENERATING, IMAGE_REVIEW, IMAGE_APPROVED, VOICE_GENERATING, RENDERING, FINAL_REVIEW, COMPLETED, FAILED.

Persist state transitions and approval records. Resume from the last successful stage after failure; do not regenerate or recharge completed stages unnecessarily.

## 8. Asset-first storage and manifest

All media must be registered in the asset catalog and referenced by stable asset ID and version. See [Asset Management Policy](ASSET_MANAGEMENT.md).

An episode manifest should include:
- episode ID and version
- script/storyboard versions and approval records
- scene-to-asset ID/version relationships
- asset checksums and storage URIs
- provider/model/prompt metadata
- TTS voice and generation settings
- estimated and actual cost by operation
- render settings, output checksum, and quality-check results

Large media binaries stay in the configured local asset store by default, not ordinary Git history. Git tracks schemas, prompts, code, and manifests. Curated shared binary assets may use Git LFS only after quota and backup policy are confirmed.

## 9. Technical architecture

- Python workflow/state machine owns production logic.
- SQLite stores episodes, scenes, jobs, approvals, assets, versions, and provider usage.
- Provider adapters isolate LLM, image, and TTS vendors.
- Local asset storage handles binary files and checksum validation.
- FFmpeg performs rendering; FFprobe validates outputs.
- n8n is an orchestration/trigger layer, not the source of truth for production state.
- Codex develops and maintains the system; it is not required to generate every episode.
- A local or cloud AI provider may be selected independently for each stage.

## 10. First pilot episode

Suggested pilot: Prometheus bringing fire to humanity.

Use the pilot to measure:
- actual image cost per accepted asset
- regeneration rate
- narration quality and duration
- percentage of scenes reusing shared assets
- total production time
- render failures and recovery
- final variable cost and Plus subscription allocation

After the pilot, replace planning estimates with measured costs before setting a recurring monthly production target.
