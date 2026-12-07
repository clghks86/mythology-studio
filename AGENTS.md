# AGENTS.md — Codex Repository Instructions

Before making changes, read:
1. `README.md`
2. `docs/PRD.md`
3. `docs/ARCHITECTURE.md`
4. `docs/CODEX_GUIDE.md`
5. The exact GitHub Issue assigned for the current task

## Mandatory workflow
- Work only on the explicitly assigned issue. Do not start later issues.
- Inspect repository status and existing code before editing.
- Use a dedicated branch named `feature/issue-{number}-{short-name}`.
- Never commit directly to `main`.
- Implement the smallest complete change that satisfies the issue.
- Add or update tests and run them before finishing.
- Commit with an issue reference, e.g. `feat: #1 initialize Python project`.
- Push the branch and open a pull request referencing `Closes #1` only when the issue is fully complete.
- Do not merge the PR. Wait for explicit user approval.

## Product constraints
- Video format: illustrated motion comic, not full frame animation.
- Automation mode: approval. Human approval gates are mandatory.
- Cost policy: balanced. Do not make paid API calls in M1.
- Target output: 1920x1080, 16:9 MP4; Korean narration and subtitles.
- Runtime target: Mac mini macOS; Python 3.12+ and FFmpeg.
- Initial content: Greek and Roman mythology for elementary-age viewers through adults.

## Safety and cost
- Never invent API keys or commit secrets.
- Do not add Docker in the initial MVP.
- Do not invoke paid LLM/image/TTS APIs unless the assigned issue explicitly requires it and the user has approved the provider and budget.
- Do not upload or publish any video.
- Do not generate images before script approval.
- Do not render a final video before storyboard/image approval.
- Do not publish before final-video approval.
- Store generated media under local `episodes/`; do not commit large media files.
- Avoid `shell=True` for subprocess calls. Use argument arrays.
- Use timeouts and bounded retries for external processes/network calls.

## Completion report
In the PR description, report: summary, changed files, tests and results, unresolved issues, dependencies added, and manual verification needed.
