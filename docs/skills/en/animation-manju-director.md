# Animation & Dynamic Manju Director

| Status | New source package; structural checks only. Real-animation validation pending. |
|---|---|
| Can deliver alone | Medium-locked stylized animation or dynamic-manju directing plans, tiered shot lists, and individually authored prompts. |
| Cannot claim alone | It does not render animation frames or guarantee consistent lineart across unverified video engines without real review. |

[Runtime `SKILL.md`](../../../skills/animation-manju-director/SKILL.md) · [Install current source](../../INSTALLATION.md) · [Install](../../INSTALLATION.md) · [Compatibility](../../COMPATIBILITY.md) · [Design system](../../SKILL_DESIGN_SYSTEM.md)

No release snapshot yet; install from the current source tree.

<!-- contract:purpose -->
## 1. Purpose

Direct 2D cel, painterly, stylized 3D, stop-motion animation and dynamic manju with stepped timing (on-twos/on-threes), anticipation/smear/impact frames, and A/B/C motion tiers without live-action contamination.

<!-- contract:principles -->
## 2. Design principles

- Story causality, character purpose, blocking, and spatial action come before shot terminology.
- Blocking and camera are designed as one event; a complex move needs a visible start, trigger, phases, and endpoint.
- World state stays fixed while each camera position recomputes the frame projection.
- Design audience experience and the operation of the place; preserve selected activity without forcing motion, weather or atmospheric particles.

<!-- contract:standalone -->
## 3. Standalone scope

Use this module by itself when the requested result stays inside the following boundary:

Medium-locked stylized animation or dynamic-manju directing plans, tiered shot lists, and individually authored prompts.

**Cannot claim alone:** It does not render animation frames or guarantee consistent lineart across unverified video engines without real review.

<!-- contract:inputs -->
## 4. Inputs

- An approved script or passage with complete story facts, dialogue, and the user's locked shot decisions.
- Total duration, aspect ratio, platform when known, approved assets, and entering world state.
- Any unresolved director decision must be identified instead of hidden inside shot jargon.

<!-- contract:workflow -->
## 5. Workflow

1. Before character, scene or prop design, obtain explicit user approval for the project visual-style template and its full master prompt. Until then, deliver only the style proposal and authorized style trials; reuse existing valid approval.
2. Read causality, character goals, relationships, emotion, space, action, and continuity.
3. Fix the world state and design blocking before selecting camera projection.
4. In an explicitly identified project, read the actual design-memory context and required knowledge, save the selected intent/shots/states with revision and hash checks, and read back the result.
5. Build shot sentences, varied coverage, and phased camera events that visibly carry the beat.
6. When ideas are requested, show genuinely different viewing choices as separate candidates; keep unadopted ideas out of the shot sequence and prompt.
7. Deliver a readable storyboard for storyboard requests; compile one six-module master only for prompt requests or authorized video production.
8. Run the current package completion gates and reverse-check that prompt formatting preserved the selected camera design; return the requested creative artifact and actual limits.

<!-- contract:returns -->
## 6. Return, rework, and rollback

- A failed image is diagnostic-only. Inspect the actual prompt and references, rewrite the complete prompt, and regenerate from approved clean originals. Exclude the failed image and its derivatives from subsequent image/video inputs.
- Story or director failures return upstream; spatial, blocking, camera, timing, or prompt-encoding failures return to their responsible design stage.
- Package maintenance is distinct from creative rework; the shared ZIP contains only the current self-contained runtime and no historical runtime dependency.
- A continuity failure is repaired from fixed world coordinates, never by moving the room to preserve screen-left labels.

<!-- contract:review -->
## 7. Review gates

- [ ] Preserve script facts, playable performance, listening, action results, dialogue and user-locked order. Check editable coverage; working shot size is optional, with no mandatory wide opening, alternation ladder or transition quota.
- [ ] Camera, blocking, depth, focus, movement, and editing form shot sentences rather than rotate terminology.
- [ ] Duration closes exactly; dialogue timing, world projection, off-frame subjects, light direction, props, and end states remain continuous.
- [ ] Judge visible dominant color, light/shadow form, differentiated materials and coherent imaging. Purposeful IMAX, camera, film and lens references are allowed; their names and static checks do not prove media quality.

<!-- contract:pass -->
## 8. Pass standard and states

- The current package completion gates pass and the storyboard is readable without engineering-only fields.
- Applicable information survives compilation; structure and text checks do not prove real-video execution or aesthetic acceptance.

> A pass below means this module's stated gates were met. Structural validity, real-task evidence, and user acceptance remain separate states.

<!-- contract:outputs -->
## 9. Outputs

- Offer creative shot ideas as separate text choices with story purpose, visible process, handoff and tradeoffs. Adoption changes only the selected design and never authorizes generation by itself.
- A readable storyboard or the user's existing shot-table format; a six-module prompt only when requested. Both are supplied only when both are requested.
- Copy-ready prompts using the required six-module outer structure and Digital-10 information core.

<!-- contract:boundaries -->
## 10. Boundaries, dependencies, and permissions

- Do not write or run scripts to batch-generate prompts through template loops, substitution, concatenation or model calls. Author and review each complete prompt individually; scripts may only validate or preserve completed text unchanged. Compilation, later polishing and batch requests grant no exception.
- Do not rewrite locked story facts or dialogue and do not invent platform capability or generation success.
- Storyboard completion is not a finished video or user-approved visual result.
- The 5.6 helper checks recorded state, timing and explicit geometry; it does not judge aesthetics, prove image/video semantics, or force every chat entry to use it. A text-only question without a project does not invent persistence.
- Offer creative shot ideas as separate text choices with story purpose, visible process, handoff and tradeoffs. Adoption changes only the selected design and never authorizes generation by itself.

<!-- contract:agents -->
## 11. Cross-Agent use

- The canonical package is the complete Skill folder, not a copied prompt fragment.
- `agents/openai.yaml` is optional Codex UI metadata and is not a runtime dependency for other hosts.
- Text storyboard work needs the complete folder. Project save/recovery additionally requires authorized file access and the bundled Python standard-library helper. Media execution needs separate model/tool permissions.
- An Agent may read the instructions without native Skill discovery, but prompt-only reading must not be described as native integration.

<!-- contract:sources -->
## 12. Source files and references

**Runtime and metadata**

- [`agents/openai.yaml`](../../../skills/animation-manju-director/agents/openai.yaml)
- [`SKILL.md`](../../../skills/animation-manju-director/SKILL.md)

**References**

- [`references/animation-craft-and-timing.md`](../../../skills/animation-manju-director/references/animation-craft-and-timing.md)
- [`references/manju-dynamic-comic-craft.md`](../../../skills/animation-manju-director/references/manju-dynamic-comic-craft.md)

**Distribution notices in new ZIP builds**

New builds attach these files inside the Skill folder without editing its runtime source. Historical release archives are unchanged.

- [`LICENSE`](../../../LICENSE)
