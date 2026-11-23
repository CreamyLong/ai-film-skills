# 锁画与 NLE 时间线交接合同（EDL / OTIO / FCPXML）

本文件定义 `scripts/export_nle_timeline.py` 的输入剪辑表 `cut_plan.json` 及三种导出格式的技术约定，使 AI 粗剪能精确无损地交给 DaVinci Resolve、Adobe Premiere Pro、Final Cut Pro 或剪映等非编软件做精剪、混音与调色。

## 输入格式：`cut_plan.json`

```json
{
  "timeline_name": "EP001_RoughCut_v2",
  "fps": 24,
  "width": 768,
  "height": 1344,
  "start_tc_frames": 86400,
  "clips": [
    {
      "clip_id": "C001",
      "reel": "EP01A",
      "source_file": "renders/S01_take2.mp4",
      "src_in_frame": 8,
      "src_out_frame": 68,
      "audio_j_cut_frames": 0,
      "audio_l_cut_frames": 12,
      "cut_motive": "action_match",
      "notes": "门推开半扇切入，尾音 L-cut 延 12 帧压到听者脸上"
    }
  ]
}
```

## 字段规则

| 字段 | 必需 | 规范 |
|---|---|---|
| `timeline_name` | 是 | 时间线名称，写入 EDL `TITLE`、OTIO `name`、FCPXML `project/sequence` |
| `fps` | 是 | 整数或支持有理数帧率（`24`、`25`、`30`、`23.976`、`29.97`） |
| `width` / `height` | 是 | 目标成片画布宽高 |
| `start_tc_frames` | 否 | 起始时间码帧数，默认 `86400`（24 fps 对应行业惯例 `01:00:00:00`） |
| `clips[].clip_id` | 是 | 唯一片段标识 |
| `clips[].reel` | 否 | CMX 3600 磁带/卷号（自动规范为 ≤8 位大写字母数字），默认 `AX` |
| `clips[].source_file` | 是 | 源素材相对路径 |
| `clips[].src_in_frame` / `src_out_frame` | 是 | 半开区间 `[in, out)`，必须满足 `0 <= in < out` |
| `clips[].audio_j_cut_frames` | 否 | 音频提前入画帧数（≥0），导出到 OTIO / FCPXML 音轨偏移 |
| `clips[].audio_l_cut_frames` | 否 | 音频延后出画帧数（≥0），导出到 OTIO / FCPXML 音轨偏移 |
| `clips[].cut_motive` | 否 | 切点动机：`emotion`、`story`、`action_match`、`reaction`、`sound_bridge`、`parallel`、`contrast`、`opening` |
| `clips[].notes` | 否 | 导出为 EDL 注释、OTIO metadata 和 FCPXML `<marker>` |

## 三种导出产物边界

- **CMX 3600 `.edl`**：通用性最高，所有主流非编均支持；表达视频主轨精剪点、卷号、源文件名注释和切点备注。复杂多轨 J/L-cut 偏移以注释保留。
- **OpenTimelineIO `.otio`**：标准 JSON 结构，同时保留独立视频轨 `V1`、对白音频轨 `A1`（含真实 J/L-cut 偏移区间）与完整剪辑动机元数据，最适合自动化管线与 DaVinci Resolve 导入。
- **Final Cut Pro XML `.fcpxml`（v1.10）**：保留有理数时基（如 `100/2400s`）、`<resources>` 资产表、主故事线 `<spine>` 与 `<marker>` 导演剪辑批注。

## 锁画纪律

1. 导出工程通过语法校验只证明**时间线数学与格式完整**，不代表已在非编软件中验证过代理链接或画面审美。
2. 锁画后只要改动任何一帧入出点、速度或转场，必须递增版本号并重新导出全部交接文件，旧版声音/字幕/调色不自动继承有效状态。
