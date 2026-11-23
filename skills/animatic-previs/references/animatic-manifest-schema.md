# Animatic 清单结构规范（`animatic_manifest.json`）

本文件定义 `scripts/build_animatic.py` 读取的确定性清单格式。所有时长在校验与渲染时都会对齐到目标帧率的整数帧网格，避免小数秒累计漂移。

## 顶层字段

```json
{
  "project_id": "ep001_animatic_v1",
  "fps": 24,
  "width": 768,
  "height": 1344,
  "require_opening_hook_within_sec": 3.0,
  "shots": [
    {
      "shot_id": "S01",
      "image": "keyframes/S01.png",
      "duration_sec": 2.5,
      "dialogue_sec": 1.6,
      "audio": "audio/S01_vo.wav",
      "audio_offset_sec": 0.2,
      "motion": "push_in",
      "beat_type": "hook",
      "speaker": "林砚",
      "notes": "推门打断交易，首拍 2.5s 内立住冲突"
    }
  ],
  "music_tracks": [
    {
      "track_id": "M01",
      "audio": "audio/temp_tension.wav",
      "start_sec": 0.0,
      "gain_db": -22.0
    }
  ]
}
```

## 字段说明

| 层级 | 字段 | 必需 | 说明 |
|---|---|---|---|
| 顶层 | `project_id` | 是 | 当前动态故事板版本标识 |
| 顶层 | `fps` | 是 | 正数帧率，常用 `24`、`25`、`30` |
| 顶层 | `width` / `height` | 是 | 交付目标画布像素，必须为正偶数 |
| 顶层 | `require_opening_hook_within_sec` | 否 | 开场钩子检测窗口，默认 `3.0` 秒；若为刻意慢节奏作者片可设为 `0` 关闭该提示 |
| `shots[]` | `shot_id` | 是 | 唯一镜号 |
| `shots[]` | `image` | 渲染时必需 | 该镜对应分镜图或关键帧相对路径 |
| `shots[]` | `duration_sec` | 是 | 本镜总时长（秒），必须 `> 0` |
| `shots[]` | `dialogue_sec` | 否 | 本镜内台词实际（或估计）语音时长，默认 `0` |
| `shots[]` | `audio` | 否 | 本镜对应语音/声效文件路径 |
| `shots[]` | `audio_offset_sec` | 否 | 本镜音频相对画面入点的偏移（秒）；正值为延后入声，负值为 J-cut 提前入声，默认 `0.0` |
| `shots[]` | `motion` | 否 | `static`、`push_in`、`pull_out`、`pan_left`、`pan_right`，默认 `static` |
| `shots[]` | `beat_type` | 否 | `hook`、`setup`、`dialogue`、`reaction`、`turn`、`reveal`、`heavy_line`、`action`、`cliffhanger`、`transition` |
| `shots[]` | `notes` | 否 | 导演观察要点或 HUD 显示摘要 |

## 审计判定级别

- **`block`（阻断渲染或放行）**：`shots` 为空、镜号重复、非正时长或画布尺寸无效、台词时长超出镜头可用时长（`dialogue_sec + max(0, audio_offset_sec) > duration_sec`）、`--check-files` 或渲染模式下素材文件缺失、不支持的 `motion` 值。
- **`warning`（导演节奏提醒）**：带对白镜头的尾部呼吸余量不足 0.25 秒；`heavy_line` / `reveal` / `turn` 之后既没有 ≥0.6 秒尾部留白也没有紧跟 `reaction` 镜；未在开场钩子窗口内出现 `hook` / `action` / `reveal` / `dialogue`；连续 5 镜以上镜长极差 ≤0.35 秒（节拍器疲劳）。
