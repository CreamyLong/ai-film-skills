# Film Editing Director — Montage Craft & NLE Turnover

| Status | New source package; structural checks and deterministic exporter tests only. Real-film validation pending. |
|---|---|
| Can deliver alone | A selects and cut plan, pacing diagnostics, and frame-accurate EDL/OTIO/FCPXML timeline exports for external NLEs. |
| Cannot claim alone | It does not generate new video footage, replace actual full-speed playback viewing, or certify host NLE conform without verification. |

[Runtime `SKILL.md`](../../../skills/film-editing-director/SKILL.md) · [Install current source](../../INSTALLATION.md) · [Install](../../INSTALLATION.md) · [Compatibility](../../COMPATIBILITY.md) · [Design system](../../SKILL_DESIGN_SYSTEM.md)

No release snapshot yet; install from the current source tree.

<!-- contract:purpose -->
## 1. Purpose

Own take selection by performance truth, montage pacing, psychological J/L-cut and match-cut architecture, picture lock, and deterministic CMX 3600 EDL, OTIO, and FCPXML NLE exports.

<!-- contract:principles -->
## 2. Design principles

- The final, watchable video is the outcome; prompts, clips, edit projects, and QC reports are intermediate artifacts.
- Preserve locked source facts and review the whole final render, not isolated attractive frames.
- Repair the earliest point where the audience loses trust and distinguish candidate from qualified delivery.

<!-- contract:standalone -->
## 3. Standalone scope

Use this module by itself when the requested result stays inside the following boundary:

A selects and cut plan, pacing diagnostics, and frame-accurate EDL/OTIO/FCPXML timeline exports for external NLEs.

**Cannot claim alone:** It does not generate new video footage, replace actual full-speed playback viewing, or certify host NLE conform without verification.

<!-- contract:inputs -->
## 4. Inputs

- Current approved script, assets, visual rules, decisions, checkpoints, delivery format, and qualification definition.
- Explicit authority for paid generation, external services, music, voices, publishing, or other consequential actions.
- A choice between autonomous production and user-directed execution when existing storyboards or structures are locked.

<!-- contract:workflow -->
## 5. Workflow

1. Enter only for actual video work. Preserve approved decisions; check spend, rights and change scope, editable coverage, performance-based take selection, picture lock, sound turnovers, real color management and target-specific mastering. Load only applicable contracts.
2. Preserve the selected shot design and use this package's own compiler; no companion Skill is required.
3. Choose a generation route, create genuine motion, edit, build sound, and render the real final file.
4. Watch the whole render at least twice: once for story/emotion, once for technical and continuity defects.
5. Repair blocking failures and deliver with the honest status `qualified`, `candidate`, or `unfinished/needs validation`.
6. Run scripts/export_nle_timeline.py to validate rational timebases, cut motives, and pacing spread, and emit CMX 3600 EDL, OpenTimelineIO JSON, and FCPXML v1.10.

<!-- contract:returns -->
## 6. Return, rework, and rollback

- Return to the earliest wrong layer: script/directing, shot design, prompt, source clip, edit, sound, or final render.
- A platform task success, valid duration, or good still frame cannot bypass full-playback review.
- User-locked storyboards remain locked unless revision authority is explicit.

<!-- contract:review -->
## 7. Review gates

- [ ] Check applicable story, shot, asset, edit, sound and delivery gates. Required detector failures or missing measurements block delivery; the 100-point pre-generation rubric has frozen regression/control thresholds. Structural checks never prove full playback, rights or user acceptance.
- [ ] The actual final file opens and has been watched from beginning to end; no hidden replacement file is reviewed instead.
- [ ] Rights, costs, permissions, and unresolved limitations are explicit.

<!-- contract:pass -->
## 8. Pass standard and states

- Only a fully watched render that passes every applicable hard gate may be called a qualified final video.
- Anything missing a key gate remains candidate or unfinished even when files and project artifacts exist.

> A pass below means this module's stated gates were met. Structural validity, real-task evidence, and user acceptance remain separate states.

<!-- contract:outputs -->
## 9. Outputs

- The actual playable film, single shot or video test requested, with its verified scope and status.
- Only the necessary supporting artifacts and a concise record of review, repairs, rights, and remaining limits.

<!-- contract:boundaries -->
## 10. Boundaries, dependencies, and permissions

- Do not write or run scripts to batch-generate prompts through template loops, substitution, concatenation or model calls. Author and review each complete prompt individually; scripts may only validate or preserve completed text unchanged. Compilation, later polishing and batch requests grant no exception.
- Installing this method does not grant video models, paid credits, music rights, voice rights, or publishing authority.
- Never describe a storyboard, prompt, generated clip, edit timeline, or unreviewed render as the finished film.
- Creative ideas, workflow tests and requests to see text-stage results do not authorize generation; a single-shot video test stays within its explicit scope.

<!-- contract:agents -->
## 11. Cross-Agent use

- The canonical package is the complete Skill folder, not a copied prompt fragment.
- `agents/openai.yaml` is optional Codex UI metadata and is not a runtime dependency for other hosts.
- Real production requires media-generation tools, editing and audio capabilities, file access, sufficient permissions or budget, and full-playback review. A text-only host can inspect the method but cannot claim a finished video.
- An Agent may read the instructions without native Skill discovery, but prompt-only reading must not be described as native integration.

<!-- contract:sources -->
## 12. Source files and references

**Runtime and metadata**

- [`agents/openai.yaml`](../../../skills/film-editing-director/agents/openai.yaml)
- [`SKILL.md`](../../../skills/film-editing-director/SKILL.md)

**References**

- [`references/montage-and-pacing-craft.md`](../../../skills/film-editing-director/references/montage-and-pacing-craft.md)
- [`references/nle-turnover-contract.md`](../../../skills/film-editing-director/references/nle-turnover-contract.md)

**Deterministic helpers**

- [`scripts/export_nle_timeline.py`](../../../skills/film-editing-director/scripts/export_nle_timeline.py)

**Distribution notices in new ZIP builds**

New builds attach these files inside the Skill folder without editing its runtime source. Historical release archives are unchanged.

- [`LICENSE`](../../../LICENSE)
