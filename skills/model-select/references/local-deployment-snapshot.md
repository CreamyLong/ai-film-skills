# 单机部署快照：已部署模型清单与实测参数

> 本文件是**一台已部署机器**在 2026-11 的部署与实测快照，作为本 Skill 通用选型规则的具体示例。换机、换模型版本或插件升级后必须重新实测；快照中的型号可用性、耗时与显存数值不构成对其他环境的承诺。通用规则以 `SKILL.md` 为准，本快照只回答"一台真实机器上长什么样"。

## 0. 部署拓扑

- 单机 ComfyUI 服务，本机回环 `127.0.0.1:8188`，统一内存 121 GiB 档；所有生产走 ComfyUI 工作流，不用外部脚本直接跑推理。
- 模型根目录为部署相关的 ComfyUI `models/` 目录；下文只写相对类别与文件名（`diffusion_models/`、`loras/`、`text_encoders/`、`vae/`）。
- 同一时刻只跑一个生成任务：生产脚本的内存守卫压力高时会向服务发中断，会连带打断在跑的测试任务。提交前先看可用内存。

## 1. 按产物分流（本机实际部署）

| 产物 | 首选 | 备选 | 不要用 |
|---|---|---|---|
| 静帧、关键帧、定妆、场景主图 | Qwen-Image 2.1 + Lightning 4 步 | 云端图像服务（本地失败或风格不合） | 用编辑模型做纯文生图（会改构图/背景） |
| 同人改景别/表情/服装/角度 | Qwen-Image-Edit 2511 + Lightning 4 步（必须带参考图） | 云端图像编辑 | 纯文字硬编身份（容易换人） |
| 单镜头视频（≤15s，1 张首帧） | H3 fl2va + turbo 8 步 | H3 ref2va（要多参考图时） | — |
| 身份锁定 / 多参考图 / 多素材时间线 | H3 ref2va + turbo 4 步 | fl2va 配关键帧 | 直接堆参考图到 fl2va（只吃首/尾帧） |
| 单镜 >15s 或内存不足 | H3 Finite Segment Sampler（拆段续接） | 缩小画布后单次生成 | 生成两段再 RGB 拼接当连续镜头 |
| 角色配音（已有音色） | Qwen3-TTS VoiceClone 0.6B | 预设音色 | 视频模型原生出声跨镜复用（每段独立采样，必然漂） |
| 角色配音（无音色素材） | Qwen3-TTS 预设音色（CustomVoice 0.6B） | VoiceDesign 1.7B 造音色 | 借用别的角色的克隆音色 |
| 关键帧补拍 | 云端图像服务 | 本地重出 | — |

本机没有 H3 静帧模型；H3 是视频模型（fl2va/ref2va），不要拿 H3 出静帧。

## 2. 图片模型与参数

**文生图 / 定妆 / 场景主图**

- 模型：`diffusion_models/qwen_image_2.1_int8_convrot.safetensors`
- LoRA：`loras/qwen_image_2.1_lightning_4steps.safetensors`
- 文本编码：`text_encoders/qwen3vl_8b_int8_convrot.safetensors`
- VAE：`vae/qwen_image_2.1_vae_bf16.safetensors`
- 节点与参数：`TextEncodeQwenImage21`，4 步、cfg 1.0、`ModelSamplingAuraFlow` + `CFGNorm`

**参考图编辑**

- 模型：`diffusion_models/qwen_image_edit_2511_bf16.safetensors`
- LoRA：`loras/Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors`
- 文本编码：`text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors`
- VAE：`vae/qwen_image_vae.safetensors`
- 节点与参数：`TextEncodeQwenImageEditPlus`，4 步、cfg 1.0

**适用**：改景别（近景推特写）、改质感（广告图→实拍剧照）、换服装、同场景补角度、把灰底参考图重绘成实景。

**不用（这几类会坏）**：屏幕/字幕/车牌/手写名单等需逐字保真的画面（文字变乱码）；人脸特写（会换脸，参考图身份被文字指令覆盖）；车内驾驶位（舵位可能被改）。

**写法**：编辑模型的文字指令优先级高于参考图。要保身份就只写"面容严格复现参考图"，绝不复述五官、脸型、年龄——写了就会按文字重画。

**可选 LoRA（已下载，未接入生产）**：`qwen-edit-2511-multiple-angles`（同人换机位角度）、`flymy_realism`、`bluejaysierra-FilmPhotography`（写实/胶片）。接入前先在单张上做 A/B。

## 3. 视频模型与参数

**fl2va（图生视频，首帧锁定）**

`diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors` + `loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors`；节点 `MiniMaxH3ImageToVideo`，8 步，可加 `last_frame` 做首尾帧。

**ref2va（参考生视频，最多 9 张参考图）**

`diffusion_models/Minimax-h3_Singularity_ref2va_v2_pruned_int8.safetensors` + `loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors`；节点 `MiniMaxH3TimelineDirector`（`timeline_data` 管参考顺序与时间范围），**默认 8 步**（双人近景/身份敏感必须 8 步，4 步实测不稳；低风险空镜可 4 步）。

回退备选：`diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors`（官方原配，画质与内存特性不同）。

本机 TimelineDirector 插件为 commit `050226d`（2026-10）。插件升级后先重跑计划检查脚本并复核任务配方、音频路由与分段参数，未核实的新行为按 `unverified` 处理。

**fasth3-omni（ref2va 蒸馏整模，2026-11-20 实测）**

`diffusion_models/fasth3_omniref_qad_nvfp4_comfy.safetensors`，**不加 LoRA**，8 步、shift 12/3、scheduler simple，与 ref2va 同节点同提示词，零改造替换。

实测同一 192 帧、768×1344 镜头：采样 62.8 秒/步 vs ref2va+turbo 112 秒/步，整任务 596s vs 约 1100s，**约 1.9 倍提速**；模型常驻 13.0 GB vs 20.0 GB。画质：身份/服装/口型与 ref2va 相当（同镜对比通过），但更容易**凭空添加墙面海报/告示等陈设**——跨镜场景一致性敏感时优先 ref2va，速度敏感或背景不敏感镜可用 omni。要求 ComfyUI ≥ 0.45。

**sol-h3-spark（2026-11-23 实测：实验性，竖屏短剧不采用）**

结论：横屏固定 1344×768、单次 121 帧（约 5s）、无跨段续接、需独占整机——竖屏短剧完全不适用；仅横屏单镜素材/实验可用。

独立流水线（非 ComfyUI）：Qwen 编码 → H3 672×384 草稿（4 updates）→ latent 上采样 → LTX-2.5 精修 → 1344×768/121 帧/24fps 成片。实测 ref2va：**端到端 82.9 秒/5 秒片**（Qwen 9.0s + 草稿 30.3s + 精修 42.5s），自动审查 pass 0 issue，身份/服装可用。

限制：输出尺寸与帧数写死（无 width/height 参数），竖屏 768×1344 项目不能直接用；需整机独占（停 ComfyUI）；换参考需重开进程（warmup 约 6–7 分钟）。LTX-2.5 权重从国内镜像源拉取。

**共用**：VAE 用 `minimax_h3_video_vae_fp16` + `minimax_h3_audio_vae_fp32`（原生音频 32 kHz）；文本编码器 `qwen3vl_32b_minimax_h3_nvfp4_awq`（快、省内存）或 `..._int8_convrot`。

**画布与时长**：1280×544、24 fps；单段上限 15s，帧数必须落在 `5 + 17n`。内存预算 85 GiB 上限，13s 单段估算约 83 GiB。

**竖屏实测（768×1344、ref2va 兼容导演台）**：turbo 4 步 107 帧约 220s（含首载）、8 步约 316s；官方基座 8 步 124 帧约 400s、12 步约 600s；294 帧 12 步约 20 分钟。换模型（turbo↔基座）另有 1–2 分钟加载开销，批量排期要算进去。

**步数选择（多集实测）**：4 步快，但背对、后脑、手部、道具、衣料和低照度镜头会出现黑斑、发际碎裂、手指粘连和网格纹理。对白正脸可先用 4 步；上述高风险镜头直接 8 步，省掉重跑。8 步约比 4 步慢 1.5–2 倍，但比"4 步失败再重跑"便宜。

**参考图档位（`ref_image_size`）**：`match` 在"横版场景参考 + 竖屏交付"时会把空间重新想象（控制室被重建成金属穹顶大厅）；`max` 档明显贴参考，人物面部与服装细节也能保住。身份/场景敏感镜用 `max`，纯空镜可留 `match`。注意：档位与步数要分开验证，一起改无法归因。

**提示词硬约束**：证件、标签、登记簿、屏幕、车牌、照片正反面一律用静帧；镜头内手持照片必须写"面朝下/背对镜头"，否则模型会自创倾斜、换人的肖像；取景写 `head and shoulders fully inside frame`；不要靠 `does not smile` 这种负向句，改用"嘴部紧绷、下颌收紧、恐惧"等正向状态。

**接缝**：不要用 0 重叠把独立镜头拼进一次分段执行。同场切镜分别生成，剪辑阶段用 2–4 帧画面溶解（对白嘴型只淡音频）、2–3 帧音频交叉淡化和整片低电平房间声底；真正换场可 4–6 帧。

**什么时候换成 ref2va**：需要同时锁多人身份、要按素材时间线排参考、或要"上一段末帧当参考"续接；单首帧就能说清的镜头不要上 ref2va，它更慢也更吃参考精度。

**未实测**：两套 latent upscaler（`minimax_h3_latent_upscaler_3d_bf16`、`h3_clean_latent_upscaler_film_epoch200`）与对应节点已装好，但没进生产链路，接入前先小样验证。

## 4. 音色模型与参数

| 路线 | 模型 | 什么时候用 | 输出一致性 |
|---|---|---|---|
| 预设音色 | `Qwen3-TTS-12Hz-0.6B-CustomVoice` | 配角、旁白、临时试音、没有音色素材 | 跨片段完全一致（同名音色=同一张"声音身份证"） |
| 克隆音色 | `Qwen3-TTS-12Hz-0.6B-Base` + 参考音频 | 主角、需要演出层次 | 取决于参考音频，同一 wav 一致 |
| 造音色 | `Qwen3-TTS-12Hz-1.7B-VoiceDesign` | 只有文字描述、要一个不存在的声音 | 生成一次后固化成 wav 再走克隆 |

角色与音色的具体绑定属于项目声音资产合同，不进入本快照。

**红线**：一个角色只能有一个音色来源，换源等于换人；台词输出统一 32 kHz（视频模型原生也是 32 kHz，混采样率会让音频拼接节点直接失败）；变速对齐上限 1.12 倍，超了就拆句，不要压速硬塞。

**已知限制**：1.7B VoiceDesign 连续生成会把服务撑崩（常驻内存峰值），只做"一次一条、用完卸载"；1.7B-Base 已下载但没接入，质量更高也更吃内存，接入前先测 2 条台词的显存曲线。

## 5. 云端服务（救场路线）

云端清单会变，要用最新能力时现查。什么时候从本地切云端：

| 情况 | 云端用什么 |
|---|---|
| 画面内文字必须准确（屏幕、名单、车牌） | 文字保真强的图像模型（如 `flux-3-image`、`doubao-seedream-5-0-pro`、`qwen-image-3`） |
| 本地关键帧反复失败/风格不合 | `lib-image-2.5-s`、`doubao-seedream-5-0-pro` |
| 要 15–30s 长镜头或多镜头一次出 | `star-video2.5`、`scene-2-ultra` |
| 已有视频要改剧情/改环境（不是重生成） | `kling-v3-omni`、`wanx2.7-video` |
| 配乐、音效、群杂 | `mureka-9`、`seed-audio-1.0`、`speech-2.8-turbo` |

**三条不可越的线**：

- 同一场戏不混源：云端出片与本机 H3 的噪点/色偏不同，整场只用一边。
- 同一角色不混声：角色台词只走一条配音路线，云端 TTS 不做角色配音。
- 云端只救场不接管：单张图、单镜可以送云；整场迁移会毁掉全片一致性。

## 6. 本机运维坑（换机复训用）

- **transformers 5.x 与 Qwen-TTS 插件不兼容**：`MimiModel.upsample` / `decoder_transformer` 变成只读 property，插件旧代码赋值会报 `property ... has no setter`。已在本地插件代码中删除这两处赋值；插件升级后需复查。
- **CustomVoice / 1.7B-Base 的 `speech_tokenizer` 缺 `preprocessor_config.json`**（模型包不全），从 0.6B-Base 补齐；三处 tokenizer 权重字节一致。
- **片段时长读成 0、拼接静默失败**：外层 shell 注入的 `LD_LIBRARY_PATH` 带的 libstdc++ 太旧，工具脚本里要先 `os.environ.pop("LD_LIBRARY_PATH")`。
- **宿主机访问服务端口走代理会失败**：Shell 里带 `HTTP_PROXY`，curl 要加 `--noproxy '*'`；`http.client` 不受影响。
- **`qwen_tts` 整包导入失败 → 所有 TTS 节点不可用**：缺 python 包 `sox`（不是权重问题）。补装后必须重启服务；判定看启动日志有无 `Critical Import Error`。
- **0.6B 克隆会把参考句一起念出来，长句随即失控**：用带 `ref_text` 的固化产物克隆时，输出 = 参考句 + 目标句；长文本进一步退化成重复/呓语并打满 `max_new_tokens`（实测 163s）。修正：固化用 `x_vector_only=True` + `ref_text=""`（只存声纹），克隆输出即目标句；修好后 45 字长句可单条完成（11.7s），不必拆句。验收必须做 ASR 回读——这类错误从时长/波形/电平上都看不出来。
- **`SaveAudio` 落盘是 `.flac` 不是 `.wav`**：按实际扩展名取文件，否则 404 或取到空文件。
- **`/prompt` 提交体必须包一层**：`{"prompt": {节点图}}`，直接发节点图会报 `no_prompt`。
- **图与标签必须一一对应**：注入 3 张参考图却只写 2 个 `<Picture N>` 时，第 2 张（面部特写）会顶替场景图，真正的场景图不进入条件；画面仍然"看起来成立"，因为空间改用文字脑补。提交前逐条数"参考列表长度 = 标签数量"。
- **时段由参考图决定**：夜街参考本身就是夜景，正文写 morning 也压不过它，出片仍是夜景，与同场白天镜剪在一起会跳变；需要同时段时从已通过镜截帧当参考。
- **铺底增益按目标 dBFS 反推**：素材已归一（环境 −24 dBFS、音乐 −22 dBFS）时，再乘 −26 dB 线性增益会落到 −50 dBFS 等于没铺；用"总混 − 原生 stem"的差值轨量，差值落在对白下 5–8 dB 才算铺上。
- **屏内 UI 会被"补"出来**：拍显示器/手机/直播间时，H3 会把播放器进度条、时间码、任务栏画进画面；提示词里写"no player chrome"反而把这些词当素材。屏内 UI 只当占位：正文只描述应用自身内容（弹幕列、在线人数、推送横幅），后期裁切或贴图替换（实测裁掉底部 20% 再缩放回竖屏可去掉任务栏）。
- **重启服务后要盯启动依赖安装**：`uv pip install` 可能被自己的缓存锁卡死（CPU 时间 0、无输出），卡住就按 PID 杀掉让其继续，否则服务起不来。容器内默认 pip 源可能返回 403，需要把 pip/uv 配置指到可用镜像。
