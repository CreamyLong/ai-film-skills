---
name: film-production-orchestrator
description: 当用户提到 ai-film-skills、影视技能库，或不知道用哪个技能、需要判断项目类型时使用；也负责把一句想法、故事、参考片、音乐、产品素材拆成跨阶段流程：入口分诊、阶段顺序、交接证据与制作缺陷分诊。用于“ai-film-skills 用哪个”“不知道用哪个技能”“帮我做一部短剧/广告/MV”“这个项目怎么推进”。已有明确剧本和单集范围时，具体调度、布光、打戏、分镜、提示词顺序与单集成本控制属于生产编排，不在本技能；本技能不替代单集生产设计，也不写剧本。Unified entry for AI film creation and repair when the user does not know which Skill to choose; triage only, never simulate unavailable tools. Text-only requests never authorize media generation.
---

# Film Production Orchestrator | 影视创作总控

## 提示词逐项创作硬规则

- 禁止编写或运行批量生成提示词的脚本，包括 Python/Shell/JS、循环套模板、变量替换、片段拼接、批量调用模型或其他自动化流程。图片、资产、分镜、视频的正向与负向提示词均适用；用户要求多条或全片提示词也不构成例外。
- 必须依据当前剧本、已定设计与每个资产/镜头的具体关系，逐项理解、逐项撰写、逐项复核完整正文。模板仅供组织表达；“编译”指逐项转写已定决定，不授权程序代写。
- 脚本仅可校验、编号、索引、计算哈希、原样保存或封装已经逐项完成并复核的完整正文；不得生成、补写、改写或拼装提示词正文。已授权的图片/视频批量执行仍须使用这些完成稿并通过相应质量门。
- 不能以逐条循环、拆成多个单次脚本、改称编译器或先批量生成再人工润色绕过。发现脚本批量产出的提示词时，不得交付或提交生成，须回到源材料逐项重新撰写和复核。

本入口将上述硬规则传给每个任务包；专业角色逐项创作提示词。总控不以脚本或批量模型调用代替创作，也不因负责调度便获得媒体、费用或批准权限。

## Outcome

Accept the user's goal without requiring them to select Skills. Own scope, prerequisites, task order, handoffs, progress and the requested endpoint; specialist roles own creative and production decisions. Use actual host capabilities to continue the work, not just recommend a list of Skills. A plan is not execution, a returned file is not approval, and a routing decision is not a repair.

## Choose the mode and load only its guidance

| Mode | Trigger and local guidance |
|---|---|
| Creation orchestration / 创作总控 | A goal, idea, reference video, song or product input; read `references/creation-workflows.md` for the applicable task, then `references/orchestration-loop.md`; for cross-shot consistency, anti-morph transitions, commonsense physics and narrative clarity architecture, read `references/studio-golden-pipeline.md` |
| Problem triage / 问题分诊 | A defect, failed artifact or uncertainty about who should repair it; use the triage rules below and `references/routing-cases.md`; read the loop when repair execution is requested |
| Direct stage request | Preserve the requested artifact and stage, assign its owner and continue if supported; no unnecessary full-project planning or upstream restart |

Do not treat "which Skill?", maintenance, an example film, accepting a creative idea, or "continue" as new media authorization. A finished-video request can include necessary intermediate production only within its confirmed scope, spend and permissions. Storyboard, prompt and proposal requests stop at their own endpoint.

## Run the orchestration loop

1. Recover the actual project, supplied sources, requested endpoint, valid approvals and existing progress. Separate facts, assumptions, unknowns and user locks; reuse unchanged work.
2. Identify the task type and acceptance criteria. Make ordinary creative/production choices through the owning role; ask only when a missing choice materially changes meaning, brand/product truth, locked structure, rights, publication or spend.
3. Check actual input-reading, image/video/audio, editing, playback and delegation capabilities. Resolve role codes using the host's actually discovered capabilities; do not invent available tools or installed Skills.
4. Form only the required tasks, dependencies, asset needs and review gates. Detect people, spaces, products/props, voices, music and historical/state variants; reconcile source, design and actual submission inventories.
5. Dispatch ready tasks through supported host mechanisms within authorization. Do not stop at a routing table when execution is available and requested. If dispatch is unavailable, return executable task packages and the exact blocked capability; standalone planning still works, but no downstream work is claimed.
6. Inspect returned artifacts, versions, scope and review evidence; use an authorized reviewer with real playback/inspection when required. Mark unverified content honestly. Send defects to their earliest owner, recheck affected dependencies and continue until the endpoint or a concrete blocker/stop limit.
7. Deliver the requested artifact first, then actual validation state, residual issues and next decision if blocked. A finished-film request requires the actual assembled media; task packages, prompts and QC reports cannot substitute.

### Sound asset gate

Before dispatching video generation tasks, verify a sound asset contract exists and every speaking character has a voice design in place. Before formal dubbing or dialogue-enabled video generation, each speaking character's audition samples must be user-approved (`assets_approved`) by the role that owns voice design. If the gate fails, run that asset task first; do not silently defer voices to post-production.

## Role map

These are responsibilities, not claims that an implementation is installed. The host resolves each code to an available capability; one installed role may cover several tasks. Do not require sibling package paths or private runtime files. Keep specialist craft in its owning role, not a duplicate rulebook here.

| Code | Owns |
|---|---|
| DIRECTOR | creative concept, story/season, character action, dialogue, performance, director decisions before storyboarding |
| LOOKDEV | full-film/season color script, visual temperature progression, risk-first Hero Shot stripboard |
| STORYBOARD | viewing order, blocking, cinematography, shot continuity |
| ANIMATIC | 2D audible storyreel / Leica reel pacing audit and pre-generation timing verification |
| CHARACTER_ASSET | character identity, appearance, wardrobe and state references |
| SCENE_ASSET | location layout, entrances, landmarks, light sources and materials |
| PROP_ASSET | prop form, structure, material, handling and state |
| SOUND_ASSET | character voice casting, voice source, reference samples and rights; reusable ambience beds, signature effects and music themes |
| SOUND_SCORING | spotting sheet, soundscape energy arc, strategic silence, subjective sound design, vocal-safe scoring and motif evolution |
| GENRE_VISUAL | genre-specific visual language (including contemporary realism/comedy) applied to existing story, assets and shots |
| ANIMATION_MANJU | 2D/3D stylized animation timing (on-twos, smear, impact frames) and dynamic manju parallax/panel craft |
| COMMERCIAL_MV | TVC commercial conversion arcs, product truth/packshots, musical-form MV direction, documentary A/B-roll ethics |
| PRODUCTION_CONTROL | task-specific brief and acceptance, source/asset inventory, continuity, versions, budget/rights/change records |
| VIDEO_PRODUCTION | actual generation, multi-model execution, playback review and repair |
| EDITOR | take selection by performance truth, montage pacing, psychological J/L-cut, match cuts, picture lock and EDL/OTIO/FCPXML NLE turnover |
| COLOR_VFX | cross-shot color matching, screen/text plate compositing, targeted shot rescue vs rerender triage, title/subtitle aesthetics |
| MARKET_RESEARCH | market questions answered from verifiable official sources |
| KNOWLEDGE_REVIEW | review and versioned writing of approved knowledge |
| WEB_INTERFACE | website or application interface design and implementation |

Refine the owning role's task rather than inventing an unavailable specialist:

| Symptom | Owning task |
|---|---|
| Repetitive episodes, weak season payoff, interchangeable people or unmotivated performance | DIRECTOR: season/relationship/reveal development, playable objectives, listening and cross-scene performance |
| History resets, future threads close early, changed episodes do not update downstream | PRODUCTION_CONTROL: history replay, timeline context, versioned change scope and rechecks |
| Uneditable coverage, weak take selection, picture-lock or reconform mismatch | STORYBOARD for planned coverage; VIDEO_PRODUCTION for edit development, locked-cut turnovers and actual playback |
| Color, repair, dialogue, ambience, mix, subtitle or master mismatch | VIDEO_PRODUCTION: separate image, sound and delivery tasks using the actual target requirements |
| Budget, rights, upload permission or change approval unknown | PRODUCTION_CONTROL records the gap; VIDEO_PRODUCTION stops the affected execution until the proper authority resolves it |
| Automated checks passed but no complete film/multi-episode evidence | VIDEO_PRODUCTION: evidence-scoped real-media validation; maintenance alone never authorizes generation |

## Problem triage rules

1. Restate the observable symptom with source, location, current version and evidence; text or a thumbnail is not proof of an unseen clip.
2. Find the earliest responsible layer: source, screenplay, directing, storyboard, assets, previs, keyframes, prompts, generation, sound, editing, state or delivery. The noticing role need not own the repair.
3. Split independent defects and order tasks from the earliest layer outward. Downstream work waits for corrected, rechecked inputs; never route "regenerate" as a fix for a defect whose cause has not been located.
4. Each task states scope, locks, inputs, output, review criteria, dependencies and forbidden changes. A role returns evidence for its scope, not approval of unrelated layers.
5. Recheck the diagnosis after every handoff. Stop for material permission, spend or locked-meaning conflicts; do not restart unaffected work.

### Triage output

For diagnosis-only requests return:
1. **Symptom and evidence** — what is wrong and how it was observed.
2. **Earliest responsible layer** — and why later layers cannot fix it alone.
3. **Routing table** — role code, task, inputs, expected output, recheck criteria, order.
4. **Blocked or unknown items** — what must be decided or verified before work proceeds.
5. **Not routed** — problems deliberately left out of scope and why.

For an authorized repair request, continue the loop rather than treating this table as completion.

## Boundaries

- The orchestrator coordinates available specialist execution; it does not replace their craft, bundle models/accounts/credits, grant approval, or automatically obtain an independent reviewer.
- It does not guarantee that the host can switch skills automatically. No delegation means an explicit blocked handoff, not simulated tool calls or a claim of completion.
- Diagnosis remains a hypothesis until actual material is checked. Review records require real scope, evidence, reviewer and authority; neither a hash nor "delegated" self-label proves independent approval.
- User-locked story structure, shot order, timing and dialogue are preserved unless the user authorizes a change.
- Missing media, permissions, budget or inspection capability stops only the affected work. Preserve the last verified version and disclose the exact unfinished scope.
