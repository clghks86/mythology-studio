# Asset Management Policy

- Version: 1.0
- Status: Approved design baseline
- Applies to: shared reusable assets and episode-specific generated media

## 1. Core principle

Every image, audio file, font, music track, sound effect, reference file, and rendered video must be managed as an asset. No media file should exist only as an undocumented loose file.

Asset management is separate from episode workflow management:
- The asset catalog records identity, ownership, provenance, licensing, versions, checksums, usage, and storage location.
- Episodes and scenes reference assets by stable asset ID, never by an arbitrary copied filename.
- Reusable approved assets are promoted into the shared library; drafts and temporary generations remain in the working area.

## 2. Asset classes

| Class | Examples | Lifecycle |
|---|---|---|
| Character | Zeus, Athena, Prometheus reference sheets and approved poses | Shared, versioned |
| Background | Olympus, underworld, ancient city, landscape | Shared, versioned |
| Style reference | Color palette, lighting, composition, style guide images | Shared, versioned |
| Scene image | Episode-specific scene illustration | Episode-scoped, versioned |
| Audio | Narration, dialogue, music, sound effects | Shared or episode-scoped |
| Font | Subtitle and title fonts | Shared; license recorded |
| Render | Preview, final MP4, thumbnail | Episode-scoped, immutable output |
| Source/reference | Research image, source document, visual reference | Provenance and rights recorded |

## 3. Storage layout

The storage root must be configurable. The default local layout is:

```text
MYTHOLOGY_STUDIO_DATA/
├── asset-library/
│   ├── characters/<character-id>/<version>/
│   ├── backgrounds/<background-id>/<version>/
│   ├── style-guides/<style-id>/<version>/
│   ├── audio/
│   ├── fonts/
│   └── catalog/
│       ├── assets.jsonl
│       └── manifests/
├── episodes/<season-id>/<episode-id>/
│   ├── research/
│   ├── script/
│   ├── storyboard/
│   ├── generated/
│   ├── audio/
│   ├── subtitles/
│   ├── render/
│   └── manifest.json
├── cache/
└── temp/
```

The repository contains schemas, documentation, sample metadata, and empty directory placeholders only. Large binary media and generated episode outputs must not be committed as ordinary Git files.

## 4. Git and binary asset policy

- Source code, schemas, prompt templates, style specifications, and non-sensitive metadata are version-controlled in Git.
- Curated reusable binary assets may be versioned through Git LFS only after the repository's LFS quota and backup policy are understood.
- Generated working images, audio, video, temporary files, and caches stay outside the Git working tree by default.
- Do not silently add binary assets to normal Git history.
- If Git LFS is not configured, keep binaries in the configured local asset store and preserve their metadata/manifests in Git. A future object-storage adapter may be added without changing asset IDs.
- Never store API keys, signed URLs, credentials, or private user data in asset metadata.

## 5. Asset identity and metadata

Every asset must have a stable UUID/ULID-style ID and a metadata record with at least:

- asset_id, asset_type, logical_name, description
- status: draft, generated, reviewed, approved, archived, rejected
- version, parent_asset_id, derived_from_asset_ids
- storage_uri, media_type, file_size, width, height, duration_seconds
- checksum_sha256
- provider, model, generation_parameters, prompt, negative_prompt
- reference_asset_ids
- created_at, updated_at, created_by
- source_url, source_title, license, attribution, rights_notes
- cost_amount, cost_currency, usage_count
- tags and notes

Metadata fields that do not apply to an asset type may be null. Secrets and temporary provider URLs must never be persisted.

## 6. Versioning and derivation

- Approved assets are immutable. Changes create a new version.
- Image edits and variants record their parent and source asset IDs.
- Re-generation must create a new asset record rather than overwrite an approved file.
- A scene manifest records the exact asset version used for rendering.
- Replacing an asset in a future episode must not silently change previously rendered episodes.
- Checksums detect accidental changes and duplicate uploads.

## 7. Character and visual consistency

- Each recurring character has a canonical character profile and one or more approved reference assets.
- The profile records stable visual traits, clothing, colors, age presentation, accessories, and prohibited deviations.
- Scene prompts include the character profile and selected reference asset IDs.
- Backgrounds and style references are similarly reusable.
- The image pipeline should prefer approved references and report missing references before generating.
- A character redesign is a new approved version; old episodes retain their original references.

## 8. Episode-to-asset relationships

- A storyboard scene references asset IDs and expected versions.
- An episode manifest snapshots all referenced asset IDs, versions, checksums, prompts, and provider/model details.
- Assets can be shared by multiple episodes without duplicating their binary files.
- Episode-specific derivatives remain episode-scoped until explicitly promoted to the shared library.
- Deleting an episode must not delete shared assets still referenced elsewhere.

## 9. Review and promotion workflow

1. Generate asset into draft/working storage.
2. Register metadata and checksum automatically.
3. Run technical validation (format, dimensions, decode, file integrity).
4. Review visual quality, character consistency, and rights.
5. Approve or reject with reviewer and notes.
6. Promote approved reusable assets to the shared library.
7. Allow only approved assets into a final render unless an explicit exception is recorded.

## 10. Licensing and provenance

- Record source and license for every externally sourced image, font, music track, sound effect, and reference.
- Generated content must record provider/model and generation date.
- Do not assume that a generated asset is automatically free of all rights or usage restrictions.
- Assets with unknown or incompatible rights status cannot be approved for publication.
- Preserve required attribution text and license evidence.

## 11. Backup and integrity

- Asset storage root must be configurable and included in backup/restore documentation.
- Back up the catalog and binary files together.
- Verify checksums after restore.
- Do not treat Git as the only backup for large media.
- Asset cleanup must be reference-aware and must not remove assets used by approved episodes.

## 12. Implementation acceptance criteria

- Asset CRUD and metadata validation
- Stable asset IDs and immutable versions
- Shared library and episode-scoped storage
- SHA-256 checksum generation and duplicate detection
- Character/background/style/audio/font asset types
- Scene and episode manifest references by asset ID/version
- Approval, rejection, archive, and promotion lifecycle
- Provider/model/prompt/cost/provenance capture
- Reference-aware cleanup and integrity checks
- No large media committed to ordinary Git history
